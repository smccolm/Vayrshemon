"""Verify source anchors and reopen the two books in the native reader."""

from collections import Counter, defaultdict
from itertools import groupby
from hashlib import sha256
import gzip
import json
import os

from tools.bacon_source import BOOK, WORK, ROOT, CACHE, SOURCE, HASH, TITLE, LINES, table, quotes
from tools.compose_historical_book import texts
from tools.translation_policy import display, validate_edition
from tools.unta_language import quantity, semantic_key


def read(name):
    path = WORK / name
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf8") as f:
            return json.load(f)
    return json.loads(path.read_bytes())


def source_check(units):
    families = groupby(units, key=lambda x: x["sourceLine"])
    for (n, line), (ln, records) in zip(
        ((n, t) for n, t in LINES.items() if display(t)), families, strict=True
    ):
        assert ln == n
        prev = 0
        for j, rec in enumerate(records, 1):
            a, b = rec["sourceOffsets"]
            assert prev <= a < b <= len(line) and not line[prev:a].strip()
            assert rec["id"] == f"bac.{n:04d}.{j:03d}" and rec["source"] == display(line[a:b])
            assert rec["text"].strip() and rec["gloss"].strip() and rec["keys"]
            prev = b
        assert not line[prev:].strip()
    full = " ".join(display(t) for t in SOURCE.read_text("utf-8-sig").splitlines())
    assert full.split() == " ".join(x["source"] for x in units).split()
    return len(full.split())


def start_worker(native, digest):
    """Load exactly the pages checked by FileSession in the main process."""
    from tools.bacon_layout import setup, layout
    from tools.dampier_completion_audit import state_chunks

    global book
    setup()
    data = native.read_bytes()
    assert sha256(data).hexdigest() == digest
    state = json.loads("".join(state_chunks(json.loads(data)["stateEncoding"])))
    book = layout.session
    book._restore(state)
    book._state = state
    book.invalidate_composition()


def check_folio(n):
    from vayrshemon import page_numbering

    page = book.state["pages"][n - 1]
    comp = book.composition("mono", page_id=page["pageId"])
    for mode in ("one", "two"):
        with page_numbering.scope(book, mode):
            f = page_numbering.placement(book, page, "mono", composition=comp)
            assert f["status"] == "placed" and f["text"] == page_numbering.digits(n), (n, mode, f)
    return n


def run():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    from vayrshemon import language, saved_preview, page_numbering, pages
    from concurrent.futures import ProcessPoolExecutor
    from vayrshemon.file_api import FileSession

    _app = QApplication.instance() or QApplication([])
    ledger = read("ledger.json.gz")
    units = ledger["units"]
    assert ledger["sourceSha256"] == HASH
    words = source_check(units)
    lex = read("used-vocabulary.json.gz")
    validate_edition(units, lex)
    numbers = read("unta-readings.json")
    assert set(lex) == {k for u in units for k in u["keys"]}
    for k, (n, kind, den, mode, form) in numbers.items():
        assert k == semantic_key(n, kind, den, notation=mode)
        assert form == quantity(n, kind, den, notation=mode)["form"] == lex[k]["form"]
    assert 2500 in [
        numbers[k][0] for u in units if "25. hundred yeares" in u["source"] for k in u["keys"] if k in numbers
    ]
    import re

    for u in units:
        digits = [int(n) for n in re.findall(r"\d+", u["source"])]
        if u["id"] == "bac.0243.006":
            assert digits == [25]
            digits = [2500]
        recorded = [numbers[k][0] for k in u["keys"] if k in numbers and numbers[k][3] == "digits"]
        assert digits == recorded, (u["id"], digits, recorded)
    occurrences = sum(k in numbers for u in units for k in u["keys"])
    layout = read("layout-validation.json")
    spreads = read("page-index.json")["spreads"]
    measurements = read("line-measurements.json.gz")
    uids = {u["id"]: u for u in units}
    assert len(uids) == len(units) == layout["units"]
    assert list(uids) == [uid for s in spreads for uid in s["unitIds"]] and measurements.keys() == uids.keys()
    native = BOOK / (BOOK.name + ".vay")
    digest = sha256(native.read_bytes()).hexdigest()
    assert digest == layout["sha256"]
    print("Checked source spans, vocabulary and quantities", flush=True)
    session = FileSession(ROOT, source_fonts=False, recovery=False)
    session.remember = lambda *args, **kwargs: None
    session.log.emit = lambda *args, **kwargs: None
    session.open(native, advance_revision=False)
    state = session.state
    assert session.saved_hash == digest and session.saved_page_mode == "two" and state["title"] == TITLE
    assert saved_preview.state_hash(state) == session.saved_preview["stateSha256"]
    assert len(state["pages"]) == len(spreads) * 2 == layout["pages"]
    dataset = language.dataset(state["language"])
    embedded = {e["id"]: e for e in dataset["lexicon"]}
    for k, e in lex.items():
        record = embedded["bacon.lex." + k]
        assert (record["headword"], record["senses"][0]["definition"]) == (e["form"], e["meaning"])
    print("Verified native reopening, saved preview and embedded lexicon", flush=True)
    openings = {}
    locations = {}
    sample_lines = {
        1,
        13,
        43,
        67,
        73,
        151,
        171,
        243,
        247,
        286,
        514,
        608,
        679,
        729,
        757,
        842,
        895,
        951,
        1020,
        1022,
    }
    glyphs = defaultdict(set)
    max_diff = 0.0
    for i, spread in enumerate(spreads):
        left, right = spread["leftPage"], spread["rightPage"]
        assert (left, right) == (2 * i + 1, 2 * i + 2)
        records = [uids[k] for k in spread["unitIds"]]
        for u in records:
            openings.setdefault(u["chapter"], left)
            if u["sourceLine"] in sample_lines:
                locations.setdefault(u["sourceLine"], left)
        frames = [
            f
            for p in state["pages"][left - 1 : right]
            for f in sorted(p["frames"], key=lambda f: int(f["x"]))
        ]
        assert [f["name"] for f in frames] == [
            "Vayrshemon",
            "Transliteration 7",
            "Construction gloss",
            "Supplied English",
        ]
        starts = [[] for u in records]
        for col, (f, field) in enumerate(zip(frames, ("text", "text", "gloss", "source"), strict=True)):
            assert texts(f) == [u[field] for u in records], (left, col)
            content = f["content"]
            doc = content["document"]
            fonts = {s["styleId"]: s["fontId"] for s in doc["styles"]}
            offset = 0.0
            for j, (u, para, block) in enumerate(
                zip(records, content["paragraphs"], doc["stories"][0]["blocks"], strict=True)
            ):
                ascent, advance, bottom, excess, tracking = measurements[u["id"]][col]
                top = offset + para["before"]
                assert top >= 0 and top + bottom <= int(f["height"]) / 1e6 + 0.001 and excess <= 1.00001, (
                    left,
                    col,
                    u["id"],
                )
                starts[j].append(top + ascent)
                offset = top + advance + para["after"]
                for run in block["runs"]:
                    glyphs[fonts[run["styleId"]]].update(run.get("sourceText", run.get("text", "")))
        max_diff = max(max_diff, *(max(x) - min(x) for x in starts))
    assert max_diff < 0.04 and set(locations) == sample_lines
    for font, chars in glyphs.items():
        missing = [c for c in chars if not c.isspace() and ord(c) not in session.fonts.faces[font].cmap]
        assert not missing, (font, missing)
    focus = {"0073.015", "0288.002", "0385.001", "0602.006", "0608.008", "0679.010", "0951.004", "0951.005"}
    selected = {
        s["leftPage"] + n for s in spreads for uid in s["unitIds"] if uid[4:] in focus for n in (0, 1)
    }
    samples = sorted(
        set(layout["samplePages"])
        | selected
        | {p + i for p in locations.values() for i in (0, 1)}
        | {layout["pages"] - 1, layout["pages"]}
    )
    print("Checked all four columns, page measurements and glyph coverage", flush=True)
    with ProcessPoolExecutor(8, initializer=start_worker, initargs=(native, digest)) as pool:
        for n, checked in enumerate(
            pool.map(check_folio, range(1, len(state["pages"]) + 1), chunksize=12), 1
        ):
            assert n == checked
            if n % 240 == 0:
                print("Checked both folios through page", n, flush=True)
    assert digest == sha256(native.read_bytes()).hexdigest()
    for n in samples:
        p = state["pages"][n - 1]
        for mode in ("one", "two"):
            with page_numbering.scope(session, mode):
                folio = page_numbering.placement(session, p, "mono")
                assert folio["status"] == "placed" and folio["text"] == page_numbering.digits(n), (n, mode)
        stage = CACHE / f"verified-{n}.png"
        pages.render(session, page_id=p["pageId"], path=stage, mode="mono", page_mode="two", dpi=84)
        stage.replace(WORK / "Proofs" / f"page-{n:05}.png")
        print("Rendered native page", n, flush=True)
    report = dict(
        title=TITLE,
        date="2026-12-16",
        native=native.name,
        sha256=digest,
        source=SOURCE.relative_to(ROOT).as_posix(),
        sourceSha256=HASH,
        suppliedWords=len(SOURCE.read_text("utf-8-sig").split()),
        displayedWords=words,
        suppliedNonblankRows=len(LINES),
        nativePages=layout["pages"],
        facingSpreads=len(spreads),
        alignedPassages=len(units),
        sectionOpenings=openings,
        unitsBySection=dict(Counter(u["chapter"] for u in units)),
        verifiedSourceOffsets=True,
        fourReopenedColumnsMatch=True,
        savedPreviewStateMatch=True,
        savedFontsCoverAllCharacters=True,
        maximumBaselineDifferencePt=round(max_diff, 5),
        samplePages=samples,
        selectedLinePages=locations,
        folioPlacements=len(state["pages"]) * 2,
        embeddedLexicalEntries=len(lex),
        usedUntaForms=len(numbers),
        untaOccurrences=occurrences,
        workingQuotationSpans=sum(map(len, quotes().values())),
        individualReadings=sum(bool(l.strip()) for l in table("readings.txt")),
        bookVocabulary=len(read("dictionary-additions.json")["entries"]),
        ledgerSha256=sha256((WORK / "ledger.json.gz").read_bytes()).hexdigest(),
        editorialStatus="Computer-assisted literary revision with source comparisons, contextual corrections, native name and numeral checks. See the editorial review for readings and limitations.",
    )
    (WORK / "completion-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", "utf8"
    )
    print("Verified", report["nativePages"], "native pages", flush=True)


if __name__ == "__main__":
    run()
