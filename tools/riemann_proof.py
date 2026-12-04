"""Reopen the four-column monograph and check source coverage and chapter folios."""

from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
import os
from uuid import uuid4

from tools.compose_historical_book import texts
from tools.editorial_language import EditorialLanguage
from tools.mathematical_register import PACKAGE, load_into
from tools.riemann_source import BOOK, CACHE, ROOT, SOURCE_SHA, TITLE, WORK, inventory
from tools.riemann_working import cardinal
from tools.riemann_review_report import audit
from tools.unta_language import quantity, semantic_key


def read(path):
    return json.loads(path.read_bytes())


def read_gzip(name):
    with gzip.open(WORK / name, "rt", encoding="utf8") as stream:
        return json.load(stream)


def verify_sources():
    rows = inventory()
    ledger = read_gzip("ledger.json.gz")
    units = ledger["units"]
    assert ledger["sourceSha256"] == SOURCE_SHA
    by_paragraph = defaultdict(list)
    by_id = {unit["id"]: unit for unit in units}
    assert len(by_id) == len(units)
    for unit in units:
        by_paragraph[unit["sourceParagraph"]].append(unit)
        assert all(unit[k].strip() for k in ("text", "gloss", "source", "analysis"))
    assert list(by_paragraph) == list(range(len(rows)))
    headings = {}
    for row in rows:
        source = row["source"]
        offset = 0
        for unit in by_paragraph[row["p"]]:
            start, end = unit["sourceOffsets"]
            assert start >= offset and not source[offset:start].strip()
            assert source[start:end] == unit["source"]
            offset = end
        assert not source[offset:].strip()
        if row["kind"] == "Contentsentry":
            spelled, tail = row["original"].split(". ", 1)
            assert cardinal(spelled.lower()) == row["number"]
            assert source == str(row["number"]) + ". " + tail
        else:
            assert row["original"] == source
        if row["kind"] == "Heading1":
            headings[row["number"]] = by_paragraph[row["p"]][0]
    assert len(headings) == 299
    folios = read(WORK / "contents-folios.json")
    spreads = read(WORK / "page-index.json")["spreads"]
    assert [uid for spread in spreads for uid in spread["unitIds"]] == list(by_id)
    assigned = {uid: spread["leftPage"] for spread in spreads for uid in spread["unitIds"]}
    assert [entry["chapter"] for entry in folios["entries"]] == list(headings)
    expected = {}
    source_label, edition_label = folios["nativeLabels"]
    for entry in folios["entries"]:
        unit = by_id[entry["entry"]]
        row = rows[unit["sourceParagraph"]]
        n = entry["chapter"]
        old_page, new_page = entry["sourcePage"], entry["nativePage"]
        assert row["number"] == n and row["sourceFolio"] == old_page
        assert assigned[headings[n]["id"]] == new_page
        assert spreads[(new_page - 1) // 2]["unitIds"][0] == headings[n]["id"]
        title = headings[n]["analysis"].split(" . ", 1)[1]
        label, rest = unit["analysis"].split(" . ", 1)
        assert label == semantic_key(n, notation="digits")
        assert rest == title + " , " + semantic_key(old_page, notation="digits")
        old_target = quantity(old_page, notation="digits")["form"]
        new_target = quantity(new_page, notation="digits")["form"]
        assert unit["text"].startswith(quantity(n, notation="digits")["form"])
        assert unit["text"].endswith(", " + old_target)
        target = (
            unit["text"][: -len(", " + old_target)]
            + "\u2028"
            + source_label
            + " "
            + old_target
            + "   ·   "
            + edition_label
            + " "
            + new_target
        )
        gloss = unit["gloss"].rsplit(", · ", 1)[0] + f"\u2028source {old_page}   ·   this book {new_page}"
        english = unit["source"].rsplit("\t", 1)[0] + f"\u2028Source {old_page}   ·   Edition {new_page}"
        expected[unit["id"]] = (target, target, gloss, english)
    assert semantic_key(9, "fraction", 4000) in by_id["rh.0542.02"]["keys"]
    for uid in ("rh.1168.04", "rh.1202.07"):
        assert semantic_key(0) in by_id[uid]["keys"] and "math_zero_of_function" not in by_id[uid]["keys"]
    assert "math_entail:gn" in by_id["rh.1202.07"]["analysis"].split()
    return rows, units, by_id, spreads, expected


def verify_language(by_id):
    entries = read(PACKAGE / "lexicon.json")["entries"]
    assert entries == read(WORK / "dictionary-additions.json")["entries"]
    language = EditorialLanguage(ROOT / "Saves/Archive/Shakespeare Project 0.13/Language")
    rules = load_into(language)
    size = len(language.lexicon)
    assert rules == load_into(language) and len(language.lexicon) == size
    examples = 0
    for key, entry in entries.items():
        assert entry["form"] and entry["roman"] and entry["meaning"]
        for uid in entry.get("sourceUnits", []):
            assert key in by_id[uid]["keys"]
        if "example" in entry:
            example = entry["example"]
            assert all(value == by_id[example["id"]][k] for k, value in example.items())
            examples += 1
    keys = (
        "math_character",
        "math_trace_character",
        "math_zero_of_function",
        "math_critical_line",
        "math_integral",
        "math_integral_number",
    )
    assert len({language.compile(key)["text"] for key in keys}) == len(keys)
    return dict(
        entries=len(entries),
        statuses=dict(Counter(v["status"] for v in entries.values())),
        entriesWithExamples=examples,
        grammarRules=len(rules),
        reimportChecked=True,
    )


def verify_quantities(units):
    numbers = read_gzip("unta-readings.json.gz")
    words = read_gzip("compiled-language.json.gz")
    forms = numbers["forms"]

    def large(value):
        if value < 12**8:
            return quantity(value)["form"]
        place = 12**4
        coefficient, remainder = divmod(value, place)
        factors = [large(coefficient), words["math_times"]["form"], quantity(place)["form"]]
        if remainder:
            factors.extend((words["math_plus"]["form"], quantity(remainder)["form"]))
        return " ".join(factors)

    for key, (value, kind, denominator, notation, native) in forms.items():
        assert key == semantic_key(value, kind, denominator, notation=notation)
        expected = (
            large(value)
            if value >= 12**8
            else quantity(value, kind, denominator, notation=notation)["form"]
        )
        assert native == expected
    pairs = {(u["id"], key) for u in units for key in u["keys"] if key in forms}
    assert pairs == {tuple(pair) for pair in numbers["occurrences"]}
    return dict(keyedForms=len(forms), alignedUnitAndFormPairs=len(pairs))


def main():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    from PIL import Image
    from vayrshemon.file_api import FileSession
    from vayrshemon import language, page_numbering, pages, saved_preview

    _app = QApplication.instance() or QApplication([])
    native = BOOK / (BOOK.name + ".vay")
    layout = read(WORK / "layout-validation.json")
    assert sha256(native.read_bytes()).hexdigest() == layout["sha256"]
    rows, units, by_id, spreads, contents = verify_sources()
    lang = verify_language(by_id)
    editorial = audit(units)
    numerals = verify_quantities(units)
    print("Verified source spans, chapter references and language extension", flush=True)
    session = FileSession(ROOT, source_fonts=False, recovery=False)
    session.remember = lambda *args, **kwargs: None
    session.log.emit = lambda *args, **kwargs: None
    session.open(native, advance_revision=False)
    saved = session.state
    assert saved["title"] == TITLE and session.saved_page_mode == "two"
    assert len(saved["pages"]) == len(spreads) * 2 == layout["pages"]
    assert session.saved_hash == layout["sha256"]
    assert saved_preview.state_hash(saved) == session.saved_preview["stateSha256"]
    embedded = {e["id"]: e for e in language.dataset(saved["language"])["lexicon"]}
    for key, entry in read(PACKAGE / "lexicon.json")["entries"].items():
        record = embedded["riemann.lex." + key]
        assert record["headword"] == entry["form"]
        assert record["senses"][0]["definition"] == entry["meaning"]
    lang["embeddedDefinitionsVerified"] = lang["entries"]
    print("Workbench reopened native and confirmed state identity", flush=True)
    frame_names = ["Vayrshemon", "Transliteration 7", "Construction gloss", "Supplied English"]
    measurements = read_gzip("line-measurements.json.gz")
    assert set(measurements) == set(by_id)
    glyphs = defaultdict(set)
    max_baseline_error = 0.0
    max_right_excess = 0.0
    for i, spread in enumerate(spreads):
        assert spread["leftPage"] == i * 2 + 1 and spread["rightPage"] == i * 2 + 2
        expected = []
        for uid in spread["unitIds"]:
            u = by_id[uid]
            expected.append(contents.get(uid, (u["text"], u["text"], u["gloss"], u["source"])))
        actual = [
            frame
            for p in saved["pages"][i * 2 : i * 2 + 2]
            for frame in sorted(p["frames"], key=lambda f: int(f["x"]))
        ]
        assert [f["name"] for f in actual] == frame_names
        baselines = [[] for uid in spread["unitIds"]]
        for col, frame in enumerate(actual):
            assert texts(frame) == [r[col] for r in expected], (spread["leftPage"], col)
            offset = 0.0
            content = frame["content"]
            document = content["document"]
            styles = {s["styleId"]: s["fontId"] for s in document["styles"]}
            for j, (uid, paragraph, block) in enumerate(
                zip(spread["unitIds"], content["paragraphs"], document["stories"][0]["blocks"], strict=True)
            ):
                ascent, advance, bottom, right, tracking = measurements[uid][col]
                top = offset + paragraph["before"]
                assert top >= 0 and top + bottom <= int(frame["height"]) / 1e6 + 0.001
                assert right <= 1.00001
                max_right_excess = max(max_right_excess, right)
                baselines[j].append(top + ascent)
                offset = top + advance + paragraph["after"]
                for run in block["runs"]:
                    glyphs[styles[run["styleId"]]].update(run.get("sourceText", run.get("text", "")))
        for line in baselines:
            max_baseline_error = max(max_baseline_error, max(line) - min(line))
    assert max_baseline_error < 0.04
    for font_id, characters in glyphs.items():
        cmap = session.fonts.faces[font_id].cmap
        assert all(ord(ch) in cmap for ch in characters if not ch.isspace()), font_id
    print("All reopened columns match", flush=True)
    folio_checks = 0
    folder = WORK / "Proofs"
    color_pages = [3, layout["samplePages"][4], layout["samplePages"][-2]]
    technical_passages = {"rh.2816.07", "rh.3334.04"}
    technical_spreads = {uid: spread["leftPage"] for spread in spreads for uid in spread["unitIds"]
                         if uid in technical_passages}
    assert set(technical_spreads) == technical_passages
    sample_pages = sorted(set(layout["samplePages"]) | {n+i for n in technical_spreads.values() for i in (0, 1)})
    for n in sample_pages:
        page = saved["pages"][n - 1]
        for mode in ("one", "two"):
            with page_numbering.scope(session, mode):
                folio = page_numbering.placement(session, page, "mono")
            assert folio["status"] == "placed" and folio["text"] == page_numbering.digits(n)
            folio_checks += 1
        stage = CACHE / ("verified-" + uuid4().hex + ".png")
        pages.render(session, page_id=page["pageId"], path=stage, mode="mono", page_mode="two", dpi=75)
        stage.replace(folder / f"page-{n:05}.png")
        if n in color_pages:
            pages.render(session, page_id=page["pageId"], path=stage, mode="color", page_mode="two", dpi=75)
            stage.replace(folder / f"color-page-{n:05}.png")
        print("Rendered reopened native page", n, flush=True)
    with Image.open(folder / "page-00003.png") as left, Image.open(folder / "page-00004.png") as right:
        spread_image = Image.new(
            "RGB", (left.width + right.width + 3, max(left.height, right.height)), "#c7c3bd"
        )
        spread_image.paste(left.convert("RGB"), (0, 0))
        spread_image.paste(right.convert("RGB"), (left.width + 3, 0))
        spread_image.save(folder / "Contents spread.png")
    report = dict(
        title=TITLE,
        native=native.name,
        sha256=layout["sha256"],
        ledgerSha256=sha256((WORK/"ledger.json.gz").read_bytes()).hexdigest(),
        lexiconSha256=sha256((PACKAGE/"lexicon.json").read_bytes()).hexdigest(),
        grammarSha256=sha256((PACKAGE/"grammar.json").read_bytes()).hexdigest(),
        sourceSha256=SOURCE_SHA,
        suppliedWords=sum(len(r["original"].split()) for r in rows),
        suppliedParagraphs=len(rows),
        suppliedKinds=dict(Counter(r["kind"] for r in rows)),
        alignedUnits=len(units),
        nativePages=layout["pages"],
        facingSpreads=len(spreads),
        chapterNumeralsAndDestinations=len(contents),
        sourceOffsetsVerified=True,
        reopenedFourColumnsMatch=True,
        reopenedStateMatchesEmbeddedPreview=True,
        glyphsAvailableInAllSavedFonts=True,
        allAlignedRowsMeasured=len(measurements),
        maximumBaselineDifferencePt=max_baseline_error,
        maximumRightExcessPx=max_right_excess,
        samplePages=sample_pages,
        technicalProofSpreads=technical_spreads,
        colorProofPages=color_pages,
        sampledFolioPlacements=folio_checks,
        language=lang,
        untaReadings=numerals,
        editorial=editorial,
        preparation="The ledger aligns the supplied English with each native construction. The editorial record distinguishes individual decisions, comparisons of complete passages, and source-linked checks of recurring mathematical terms and inflections.",
    )
    (WORK / "completion-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    print("Verified", report["nativePages"], "native pages", flush=True)


if __name__ == "__main__":
    main()
