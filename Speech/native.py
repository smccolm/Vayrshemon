"""Recover written units and scalar locations without a renderer or a translation compiler.

Study scope: trusted local books, one native track per page or facing spread.
The caller chooses the file. No directory search, writes, links or embedded code.
"""
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from vayrshemon.file_contracts import DOCUMENT
from vayrshemon.native_storage import MAX_FILE_BYTES, unpack
from vayrshemon.schema_validation import validate

ROOT = Path(__file__).resolve().parents[1]
FONTS = {f["role"]: f["sha256"] for f in json.loads(
    (ROOT / "data/runtime-fonts/manifest.json").read_bytes())["fonts"]}
NATIVE = "language.vayrshemon"
BREAK = "\u2028"


def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


@dataclass(frozen=True)
class Span:
    page: int                   # one-based native page, never a printed folio
    frame: str
    start: int                  # half-open scalar offsets, blocks joined by LF
    end: int


@dataclass(frozen=True)
class Unit:
    key: str
    text: str
    spans: tuple[Span, ...]
    gloss: str | None = None
    source: str | None = None


@dataclass
class Book:
    sha256: str
    layout: str
    pages: int
    units: dict[str, Unit]

    def at(self, page):
        require(type(page) is int and 1 <= page <= self.pages, "Page outside book")
        return [u for u in self.units.values() if any(s.page == page for s in u.spans)]


def _unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate JSON key")
    return obj


def _bad_constant(_):
    raise ValueError("Non-finite number")


def _blocks(frame, role, *, paired_script=False):
    stories = frame["content"]["document"]["stories"]
    require(len(stories) == 1, "Expected one story per frame")
    blocks = []
    for block in stories[0]["blocks"]:
        parts = []
        for r in block["runs"]:
            if role == "print":
                require(r["languageId"] == NATIVE and r["type"] == "unicode",
                        "Expected a native print run")
                parts.append(r["text"])
            elif role == "translation":
                require(r["type"] in ("unicode", "legacy"), "Unsupported translation run")
                parts.append(r["text"] if r["type"] == "unicode" else r["sourceText"])
            elif r["type"] == "legacy":
                # tools.layout_clitics assigns a line-break profile to just the
                # last letter of a host. It remains part of the same spoken word.
                boundary = (paired_script and r["languageId"] == NATIVE+".phrase-clitic-break"
                            and len(r["sourceText"]) == 1 and not r["sourceText"].isspace())
                require((r["languageId"] == NATIVE or boundary) and r["sourceFontSha256"] == FONTS[role],
                        "Language or font mismatch")
                if role == "script-master":
                    profile = r["mappingProfileRef"]
                    # Some edited runs have an explicit null profile. Only the
                    # paired reader can corroborate their text in the other font.
                    require(profile == {"profileId": "thimfora-79.chart-2", "revision": "0.1.0"}
                            or (profile is None and paired_script),
                            "Unknown native mapping")
                parts.append(r["sourceText"])
            else:
                # Preserve fallback characters for review. Never substitute their sound.
                require(r["type"] == "unicode", "Unsupported run")
                parts.append(r["text"])
        blocks.append("".join(parts))
    return blocks


def _print_units(pages, edition):
    require(edition["layoutVersion"] == "letter-collected.1", "Unsupported print layout")
    source = {}
    for n, page in enumerate(pages, 1):
        require(len(page["frames"]) == 1, f"Ambiguous print page {n}")
        frame = page["frames"][0]
        text = "\n".join(_blocks(frame, "print"))
        source[page["pageId"]] = (n, frame["frameId"], text)
    last_body = (0, 0)
    occupied = []
    for row in edition["verses"]:
        pieces, spans = [], []
        side_note = row["id"].startswith(("nav/", "aid/"))
        last = (0, 0) if side_note else last_body
        for fragment in row["fragments"]:
            require(fragment["pageId"] in source, "Missing print page")
            n, fid, text = source[fragment["pageId"]]
            a, b = fragment["start"], fragment["end"]
            require(0 <= a < b <= len(text), f"Invalid scalar range on page {n}")
            require((n, a) >= last, f"Overlapping or reordered fragments on page {n}")
            last = (n, b)
            occupied.append((n, a, b))
            pieces.append(text[a:b])
            spans.append(Span(n, fid, a, b))
        text = "".join(pieces)
        if not side_note:
            last_body = last
        require(spans and digest(text) == row["sha256"], f"Print unit mismatch at page {last[0]}")
        yield Unit(row["id"], text, tuple(spans))
    # Headers and reading aids can be indexed after a body unit spanning them.
    occupied.sort()
    for previous, current in zip(occupied, occupied[1:]):
        require((previous[0], previous[2]) <= current[:2], "Overlapping print fragments")


def _parallel_units(pages):
    require(len(pages) % 2 == 0, "Incomplete spread")
    for n in range(1, len(pages) + 1, 2):
        left, right = pages[n-1]["frames"], pages[n]["frames"]
        # The KJV has a separate, unpaired title above the first spread of
        # each book. Check that frame before reading the aligned verse rows.
        kjv = [f["name"] for f in right] == ["Construction gloss", "KJV source"]
        if kjv and len(left) == 3 and left[2]["name"] == "Book title":
            title = _blocks(left[2], "script-master")
            require(len(title) == 1 and title[0].strip(), f"Invalid book title on page {n}")
            left = left[:2]
        require([f["name"] for f in left] == ["Vayrshemon", "Transliteration 7"]
                and len(right) == 2 and right[0]["name"] == "Construction gloss"
                and right[1]["name"] in ("Source text", "KJV source", "English", "Supplied English", "English source",
                                        "Milton · supplied English", "W. K. Marriott · English source",
                                        "John Locke · English source", "Hobbes · English", "Shakespeare source",
                                        "Adam Smith · English · 1776", "Boyle · corrected 1661 text",
                                        "English definition and source",
                                        "Dampier · English (bracketed editorial summaries where marked)"),
                f"Unrecognized spread on page {n}")
        transliteration = _blocks(left[1], "transliteration", paired_script=True)
        native = _blocks(left[0], "script-master", paired_script=True)
        # An edited frame can end with an empty paragraph (The Prince, p. 837).
        # Every written scalar and all interior block boundaries must still agree.
        require(transliteration == native or transliteration == native+[""],
                f"Parallel texts disagree on page {n}")
        gloss, source = (_blocks(frame, "translation") for frame in right)
        require(len(native) == len(gloss) == len(source),
                f"Unaligned progressive columns on page {n}")
        start = 0
        for index, text in enumerate(native, 1):
            span = Span(n, left[0]["frameId"], start, start + len(text))
            yield Unit(f"p{n}.{index}", text, (span,), gloss[index-1], source[index-1])
            start += len(text) + 1


def open_book(path):
    """Inspect a trusted local manuscript. Returns an immutable text snapshot per unit."""
    path = Path(path)
    require(path.suffix.lower() == ".vay" and path.is_file(), "Choose a local .vay file")
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_size <= MAX_FILE_BYTES, "File limit")
        raw = stream.read(before.st_size + 1)
        require(len(raw) == before.st_size and os.fstat(stream.fileno()).st_mtime_ns ==
                before.st_mtime_ns, "File changed while reading")
    fingerprint = sha256(raw).hexdigest()
    wire = json.loads(raw, object_pairs_hook=_unique, parse_constant=_bad_constant)
    del raw
    require(isinstance(wire, dict) and wire.get("format") == "vayrshemon.document" and
            wire.get("formatVersion") in ("0.6.0", "0.7.0"), "Unsupported document")
    payload = unpack(wire)
    del wire
    validate(DOCUMENT, payload)
    state = payload["state"]
    pages = state["pages"]
    require(not state.get("typesetting", {}).get("flows"), "Linked text needs flow resolution")
    require(len({p["pageId"] for p in pages}) == len(pages), "Duplicate page")
    frame_ids = [f["frameId"] for p in pages for f in p["frames"]]
    require(len(set(frame_ids)) == len(frame_ids), "Duplicate frame")
    if "printEdition" in state:
        layout = "letter"
        rows = _print_units(pages, state["printEdition"])
    else:
        layout = "parallel"
        rows = _parallel_units(pages)
    units = {}
    for row in rows:
        require(row.key not in units, "Duplicate unit")
        units[row.key] = row
    require(units, "No text units")
    return Book(fingerprint, layout, len(pages), units)
