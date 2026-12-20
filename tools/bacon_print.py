"""Set Bacon's revised Vayrshemon text in the Galileo Letter format."""

from functools import lru_cache
from itertools import groupby
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import re
import shutil

from PySide6.QtWidgets import QApplication
from tools import engraved_title, shakespeare_collected as sc
from tools.bacon_proof import read
from tools.bacon_source import BOOK, ROOT, TITLE, WORK
from tools.bacon_working import language as bacon_language
from tools.compose_historical_book import texts
from tools.editorial_language import TOKEN
from tools.galileo_print import GalileoVolume, DEST as GALILEO, NATIVE as GALILEO_NATIVE
from tools.paradise_lost_print import embed_title_plate, title_art_metadata
from tools.shakespeare_collected_pdf import render_duplex
from tools.translation_policy import validate_edition

DEST = ROOT / "Saves" / (TITLE + " - Letter Print Edition")
STAGE = ROOT / ".local/bacon-illustrated-print"
ARCHIVE = ROOT / "Saves/Archive/Previous editions/Before Bacon illustrated title page" / DEST.name
TITLE_ART = ROOT / "Inputs/Print artwork" / (TITLE + " Title Page - Approved.png")
APPROVED_SHA = "1a592ebf60a781042fee0d7bec6a361ee0a5cf891a5507d90a75bc68901517dd"
NATIVE = TITLE + ".vay"
PDF = TITLE + " - Duplex Print.pdf"
SOURCE = BOOK / (BOOK.name + ".vay")
REFERENCE = GALILEO / GALILEO_NATIVE
SHORT_TITLE = "bac_learning:g bac_advancement"


def manuscript():
    report = read("completion-report.json")
    review = read("Editorial review/passage-comparison-summary.json")
    assert sc.digest(SOURCE) == report["sha256"] == review["nativeSha256"]
    assert sc.digest(WORK / "ledger.json.gz") == report["ledgerSha256"] == review["ledgerSha256"]
    units = read("ledger.json.gz")["units"]
    state = sc.unpack(sc.read(SOURCE))["state"]
    rows = iter(units)
    for left, right in zip(state["pages"][::2], state["pages"][1::2], strict=True):
        columns = [texts(f) for p in (left, right) for f in sorted(p["frames"], key=lambda f: int(f["x"]))]
        for passage in zip(*columns, strict=True):
            row = next(rows)
            assert passage == (row["text"], row["text"], row["gloss"], row["source"]), row["id"]
    assert next(rows, None) is None and len(units) == report["alignedPassages"]
    used = read("used-vocabulary.json.gz")
    validate_edition(units, used)
    lang = bacon_language()
    lang.lexicon.update(used)
    lang.glosses.update({k: v["label"] for k, v in used.items()})
    # The imprint supplies the long title. Use the same nouns and genitive on the engraved leaf.
    short = dict(
        id="bac.title", chapter="Title", source=TITLE, analysis=SHORT_TITLE, **lang.compile(SHORT_TITLE)
    )
    assert short["keys"] == ["bac_learning", "bac_advancement"]
    assert all(key in units[1]["keys"] for key in short["keys"])
    return [short, *units], state["language"], review, lang


def numerals(units, lang):
    numbers = read("unta-readings.json")
    forms = lru_cache(None)(lambda t: lang.compile(t, initial=False)["text"])
    minima = str.maketrans({v: k for k, v in lang.pairs.items()})
    result = {}
    for r in units:
        if not any(k in numbers for k in r["keys"]):
            continue
        text = r["text"].translate(minima)
        position = 0
        spans = []
        for token in TOKEN.findall(r["analysis"]):
            key = token.split(":", 1)[0]
            if key not in numbers:
                continue
            value = forms(token).translate(minima)
            match = re.search(r"(?<!\w)" + re.escape(value) + r"(?!\w)", text[position:])
            assert match, (r["id"], token, value)
            start, end = position + match.start(), position + match.end()
            spans.append((start, end, key))
            position = end
        assert [k for _, _, k in spans] == [k for k in r["keys"] if k in numbers], r["id"]
        result[r["id"]] = spans
    return result


class BaconVolume(GalileoVolume):
    """Use Galileo’s line breaking, justification, page furniture and reading measure."""

    def __init__(self, units, language, review, lang):
        assert sc.digest(REFERENCE) == sc.read(REFERENCE.parent / "edition-manifest.json")["nativeSha256"]
        self.state = sc.unpack(sc.read(REFERENCE))["state"]
        self.prototype = self.state["pages"][6]
        self.proof = sc.Typesetter(
            sc.book_fonts.production_punctuation(self.state)
        )
        self.edition = dict(
            version=1,
            layoutVersion=sc.pe.COLLECTED,
            typography=dict(sc.pe.COMPACT_TYPE),
            languageVersion="Reviewed Bacon prose",
            sourceSha256=review["nativeSha256"],
            ledgerSha256=review["ledgerSha256"],
            assets={},
            pages={},
            verses=[],
            sections=[],
        )
        self.state.update(
            title=TITLE,
            documentId="document.bacon.letter",
            revision=0,
            language=language,
            pages=[],
            printEdition=self.edition,
        )
        self.records, self.folios, self.bookmarks = {}, {}, {}
        self.page = self.work = None
        self.start_body = 5
        self.groups = {k: list(g) for k, g in groupby(units, key=lambda r: r["chapter"])}
        assert list(self.groups) == ["Title", "Title page", "Book I", "Book II"]
        self.lang = lang
        self.spans = numerals(units, lang)
        self.contents_heading = lang.compile("writing:pl/list")["text"]
        self.labels = {
            name: lang.compile(f"unta_ordinal_{n}_over_b:m book")["text"]
            for name, n in (("Book I", "b"), ("Book II", "c"))
        }

    def centered(self, row, lines, baseline, step, size):
        """Give each clause a centered line without changing the source passage."""
        assert " ".join(lines) == row["text"]
        if self.source:
            self.source += "\n"
        start = len(self.source)
        self.source += row["text"]
        self.fragment(row["id"], row["text"], start, len(self.source))
        for i, line in enumerate(lines):
            ink = self.proof.ink(line, size)
            x = self.left + (sc.MEASURE - ink.width()) / 2 - ink.left()
            y = max(baseline + i * step, self.last_bottom + 3 - ink.top())
            self.place(start, start + len(line), x, y, size, ink)
            start += len(line) + 1
        return self.last_bottom

    def front(self):
        (title,) = self.groups["Title"]
        self.new_page("title", "Title page")
        self.block(title["id"], title["text"], 42, 265)
        self.new_page("blank", "Blank")
        self.new_page("frontispiece", "Historical title and dedication")
        author, full, dedication, place, imprint = self.groups["Title page"]
        self.block(author["id"], author["text"], 36, 140)
        words = full["text"].split()
        self.centered(full, [" ".join(words[:4]), " ".join(words[4:])], 207, 28, 33)
        self.block(dedication["id"], dedication["text"], 32, 310)
        self.block(place["id"], place["text"], 28, 491)
        words = imprint["text"].split()
        lines = [" ".join(words[a:b]) for a, b in ((0, 4), (4, 11), (11, len(words) - 1), (-1, len(words)))]
        self.centered(imprint, lines, 529, 23, 25)
        self.new_page("contents", "Contents")

    def wrap(self, text, protected, width, size):
        """Use the Galileo line breaks, keeping at least two lines on either side of a page turn."""
        lines = list(super().wrap(text, protected, width, size))
        for i, line in enumerate(lines):
            # GalileoVolume.passage advances the baseline after consuming each line.
            # A three-line paragraph cannot be split without stranding one line.
            if (i == 0 or i == len(lines) - 2) and len(lines) > 1:
                needed = len(lines) if len(lines) <= 3 else 2
                baseline, bottom = self.y, self.last_bottom
                for a, end, _, point_size in lines[i : i + needed]:
                    ink = self.proof.ink(text[a:end], point_size)
                    baseline = max(baseline, bottom + 1 - ink.top())
                    bottom = baseline + ink.bottom()
                    baseline += sc.LEADING
                if bottom > 792 - sc.BOTTOM:
                    self.new_page("body", self.work["title"])
            yield line

    def chapter(self, name, rows):
        self.opening(name)
        groups = (list(items) for _, items in groupby(rows, key=lambda r: r["sourceLine"]))
        (heading,) = next(groups)
        words = heading["text"].split()
        assert words[3].endswith(";") and words[-2].endswith(".")
        lines = [" ".join(words[:4]), " ".join(words[4:8]), " ".join(words[8:-1]), words[-1]]
        self.y = self.centered(heading, lines, 94, 27, 32) + 34
        for group in groups:
            # Keep Book I's closing appeal whole and set the paired rhetorical examples together.
            source_line = group[0]["sourceLine"]
            reserve = {245: 13, 626: 6, 644: 7}.get(source_line)
            if reserve and self.y + reserve * sc.LEADING > 792 - sc.BOTTOM:
                self.new_page("body", name)
            keep = source_line in {626, 630, 644, 649}
            self.passage(group, keep_next=keep)
            # Set paragraph space to 3.8 pt throughout. At 4 pt the final two lines take an extra sheet.
            self.y -= 0.2

    def compose(self):
        self.front()
        for name, rows in list(self.groups.items())[2:]:
            self.chapter(name, rows)
            print(name, "through native page", len(self.state["pages"]) + 1, flush=True)
        self.finish_page()
        pages = self.state["pages"]
        self.state["pages"] = pages[:3]
        self.new_page("contents", "Contents")
        self.label("nav/contents", self.contents_heading, 48, 116)
        y = 191
        for name, folio in self.folios.items():
            y0 = y
            y = self.block("nav/toc/" + name, self.labels[name], 32, y, width=368, at=20, center=False) + 37
            self.label("nav/folio/" + name, sc.digits(folio), 29, y0, at=396, width=66, align="right")
        self.finish_page()
        self.state["pages"].extend(pages[4:])
        self.state["activeFrameId"] = pages[0]["frames"][0]["frameId"]
        self.edition["verses"].sort(key=lambda r: (r["fragments"][0]["pageId"], r["fragments"][0]["start"]))
        words = self.groups["Title"][0]["text"].split()
        self.title_type = engraved_title.place(self.state, words, size=60, center_y=301)
        place_art(self.state)
        return self.state


def place_art(state):
    page = state["pages"][0]
    ed = state["printEdition"]
    first = ed["pages"][page["pageId"]]
    assert first["kind"] == "title" and not first["lines"] and sc.pe.text_of(page)
    assert sc.digest(TITLE_ART) == APPROVED_SHA
    embed_title_plate(ed, first, TITLE_ART)


def verify(state, units, volume):
    sc.pe.validate(state)
    ed = state["printEdition"]
    title_id = state["pages"][0]["pageId"]
    title_ranges = []
    position = 0
    for line in volume.title_type["nativeLines"]:
        title_ranges.append((position, position + len(line)))
        position += len(line) + 1
    pages = {p["pageId"]: sc.pe.text_of(p) for p in state["pages"]}
    records = [r for r in ed["verses"] if r["id"].startswith("bac.")]
    quantities = 0
    for r, u in zip(records, units, strict=True):
        spans = r["fragments"]
        assert (
            r["id"] == u["id"]
            and "".join(pages[f["pageId"]][f["start"] : f["end"]] for f in spans) == u["text"]
        ), u["id"]
        for a, b, key in volume.spans.get(u["id"], ()):
            offset = 0
            for f in spans:
                length = f["end"] - f["start"]
                if offset <= a and b <= offset + length:
                    start = f["start"] - offset
                    ranges = [(line["start"], line["end"]) for line in ed["pages"][f["pageId"]]["lines"]]
                    if f["pageId"] == title_id:
                        ranges += title_ranges
                    assert any(lo <= start + a and start + b <= hi for lo, hi in ranges), (u["id"], key)
                    break
                offset += length
            else:
                raise ValueError(("Quantity broken across pages", u["id"], key))
            quantities += 1
    assert pages[title_id] == units[0]["text"]
    assert sc.pe.illustrated_title_text(ed["pages"][title_id], pages[title_id]) == units[0]["text"]
    assert title_art_metadata(state, artwork=TITLE_ART)["sha256"] == APPROVED_SHA
    (links,) = sc.pe.contents_links(state).values()
    assert [link["page"] for link in links] == [v + volume.start_body - 1 for v in volume.folios.values()]
    assert not ed["pages"][title_id]["lines"]
    assert all(not spec["images"] for pid, spec in ed["pages"].items() if pid != title_id)
    assert quantities == read("completion-report.json")["untaOccurrences"]
    validate_edition(units, read("used-vocabulary.json.gz"))
    return dict(
        sourceUnits=len(records) - 1,
        unbrokenUntaQuantities=quantities,
        contentsLinks=len(links),
        titleAnalysis=SHORT_TITLE,
        titleReading=volume.lang.reading(units[0]["text"]),
    )


def build(*, update_title=False):
    STAGE.mkdir(parents=True, exist_ok=True)
    units, language, review, lang = manuscript()
    volume = BaconVolume(units, language, review, lang)
    prior = {}
    if update_title:
        old = sc.read(DEST / "edition-manifest.json")
        assert sc.digest(DEST / NATIVE) == old["nativeSha256"]
        assert sc.digest(DEST / PDF) == old["pdfSha256"]
        assert old["sourceProgressiveSha256"] == review["nativeSha256"]
        assert old["ledgerSha256"] == review["ledgerSha256"]
        state = sc.unpack(sc.read(DEST / NATIVE))["state"]
        volume.folios = old["chapterFolios"]
        volume.title_type = old["titleTypography"]
        assert engraved_title.verify(state, units[0]["text"]) == volume.title_type["assetSha256"]
        place_art(state)
        prior = dict(previousNativeSha256=old["nativeSha256"], previousPdfSha256=old["pdfSha256"])
    else:
        state = volume.compose()
    checks = verify(state, units, volume)
    book = sc.FileSession(ROOT, recovery=False)
    book.remember = lambda *args: None
    book.log.emit = lambda *args, **kwargs: None
    try:
        for f in state["fontSources"]:
            book.fonts.register(book.fonts.document_path(f["path"], f["sha256"]), f["sha256"])
        book._restore(state, take_ownership=True)
        book._state = book.capture()
        with TemporaryDirectory(dir=STAGE) as tmp:
            native = Path(tmp) / NATIVE
            book.save(native, preview_mode="two")
            before = book.capture()
            book.open(native, advance_revision=False)
            state = book.capture()
            assert before == state and state["language"] == language and book.saved_page_mode == "two"
            native.replace(STAGE / NATIVE)
    finally:
        book.finish()
    assert verify(state, units, volume) == checks
    print("Reopened native manuscript", len(state["pages"]), flush=True)
    physical = render_duplex(state, STAGE / PDF, TITLE, use_printed_folios=True, unta_page_labels=True)
    if update_title:
        from tools.wealth_print import replace_pdf_title
        replace_pdf_title(DEST / PDF, STAGE / PDF, artwork=TITLE_ART)
    sc.write(
        STAGE / "edition-manifest.json",
        dict(
            title=TITLE,
            author="Francis Bacon",
            **checks,
            bookFonts=sc.book_fonts.receipt(state,preserve_issued=update_title),
            nativeSha256=sc.digest(STAGE / NATIVE),
            pdfSha256=sc.digest(STAGE / PDF),
            sourceProgressiveSha256=review["nativeSha256"],
            ledgerSha256=review["ledgerSha256"],
            nativePages=len(state["pages"]),
            pdfPages=physical,
            duplexSheets=(physical + 1) // 2,
            chapterFolios=volume.folios,
            paragraphSpacePt=3.8,
            titleTypography=volume.title_type,
            titleArtwork=title_art_metadata(state, artwork=TITLE_ART),
            **prior,
            saveReopenIdentical=True,
            galileoTemplateSha256=sc.digest(REFERENCE),
        ),
    )
    print("Verified PDF", physical, flush=True)


def install():
    m = sc.read(STAGE / "edition-manifest.json")
    proof = sc.read(STAGE / "proof-validation.json")
    assert sc.digest(SOURCE) == m["sourceProgressiveSha256"]
    for name, key in ((NATIVE, "nativeSha256"), (PDF, "pdfSha256")):
        assert sc.digest(STAGE / name) == m[key] == proof[key]
    assert proof["visuallyReviewedPages"] == proof["renderedNativePages"] and proof["renderedNativePages"]
    assert proof["approvedTitleSha256"] == m["titleArtwork"]["sha256"] == sc.digest(TITLE_ART) == APPROVED_SHA
    assert proof["engravedTitlePixelsMatch"] and proof["titlePixelsCompared"] == m["titleArtwork"]["pixels"]
    assert proof["readerContentsClicks"] == proof["workbenchContentsClicks"] == 2 * m["contentsLinks"]
    assert proof["pdfContentsLinks"] == m["contentsLinks"]
    assert sc.digest(WORK / "ledger.json.gz") == m["ledgerSha256"]
    replace = DEST.exists()
    if replace:
        if ARCHIVE.exists():
            raise FileExistsError(ARCHIVE)
        assert m["previousNativeSha256"] == sc.digest(DEST / NATIVE)
        assert m["previousPdfSha256"] == sc.digest(DEST / PDF)
        assert proof["identicalSubsequentNativePages"] == m["nativePages"] - 1
        assert proof["identicalOtherPdfDrawingStreams"] == m["pdfPages"] - 1
    notes = (
        f"{TITLE} — Francis Bacon\n\nUS Letter, {m['pdfPages']} physical pages, {m['duplexSheets']} sheets. "
        "Print at Actual Size (100%), on both sides, flipping on the long edge. Keep the leading binding blank.\n\n"
        "The illustrated title is on physical PDF page 2. The historical frontispiece is on page 4. "
        "Printed folio 1 begins on physical PDF page 6. The contents give this edition’s Unta folios. "
        f"Book II begins on physical PDF page {m['chapterFolios']['Book II'] + 5}.\n"
    )
    with TemporaryDirectory(dir=DEST.parent) as tmp:
        directory = Path(tmp) / DEST.name
        directory.mkdir()
        for name in (NATIVE, PDF, "edition-manifest.json", "proof-validation.json"):
            shutil.copy2(STAGE / name, directory / name)
        (directory / "Printing notes.txt").write_text(notes, "utf8")
        for name in (NATIVE, PDF):
            assert sc.digest(directory / name) == sc.digest(STAGE / name)
        if replace:
            ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
            DEST.rename(ARCHIVE)
        try:
            directory.rename(DEST)
        except OSError:
            if replace:
                ARCHIVE.rename(DEST)
            raise


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=["build", "update-title", "install"])
    args = cli.parse_args()
    app = QApplication([]) if args.operation != "install" else None
    if app:
        build(update_title=args.operation == "update-title")
    else:
        install()
