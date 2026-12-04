"""Verify the completed Smith edition against its delivered English source and native proof receipts."""
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
from itertools import chain
from pathlib import Path
import json
import re
import unicodedata

from lxml import etree, html

from tools.wealth_source import BOOK, ROOT, SOURCE, TITLE, WORK


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    result = sha256()
    with path.open("rb") as stream:
        for piece in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(piece)
    return result.hexdigest()


def check_witnesses(review):
    witnesses = []
    for volume, original in enumerate(review["volumes"], 1):
        xml = WORK / "Witnesses" / f"vol{volume}.xml"
        assert digest(xml) == original["xmlSha256"], xml
        scan = ROOT / ".local/wealth-1776/witnesses" / f"bpl{volume}.pdf"
        if scan.is_file():
            assert digest(scan) == original["scanPdfSha256"], scan
        witnesses.append(dict(volume=volume, transcription=original["tcp"], scan=original["archive"],
                              originalScanSha256=original["scanPdfSha256"], verifiedLocalScan=scan.is_file(),
                              tableFolios=original["tableFolios"], footnoteFolios=original["footnoteFolios"]))
    return witnesses


def check_visual_review(native_hash, source_hash, openings):
    path = WORK / "Milestones" / ("Final-edition-" + native_hash[:8]) / "proofs.json"
    proof = read(path)
    assert (proof["nativeSha256"], proof["sourceSha256"]) == (native_hash, source_hash)
    pages = set()
    for spread in proof["spreads"]:
        left = openings[spread["unit"]]
        assert (spread["leftPage"], spread["rightPage"]) == (left, left + 1)
        pages.update((left, left + 1))
    assert pages == set(proof["visualReview"]["pages"]) and proof["visualReview"]["observations"]
    for page in pages:
        assert (path.parent / f"page-{page:04}.png").is_file()
    return dict(receipt=path.relative_to(WORK).as_posix(), pages=sorted(pages))


def folded(text):
    return " ".join(text.split())


def check_text(raw, units):
    cursor = 0
    for unit in units:
        start, end = unit["sourceOffsets"]
        assert cursor <= start < end <= len(raw), unit["id"]
        assert not raw[cursor:start].strip(), unit["id"]
        assert folded(unit["source"]) == folded(raw[start:end]), unit["id"]
        cursor = end
    assert units and not raw[cursor:].strip()


def check_source(source, structure, ledger, translated_tables):
    dom = html.fromstring(source.read_text(encoding="utf-8"))
    ids = dom.xpath("//*[@id]")
    elements = {e.get("id"): e for e in ids}
    assert len(elements) == len(ids)
    assert all(link[1:] in elements for link in dom.xpath("//@href"))
    units = defaultdict(list)
    for unit in ledger["units"]:
        units[unit["sourceId"]].append(unit)
    checked = set()

    def prose(key, raw):
        check_text(raw, units[key])
        checked.add(key)

    title, = dom.xpath("//header/h1")
    assert title.text_content() == structure["title"] == TITLE
    prose("title", TITLE)
    front = dom.xpath('//section[@class="front"]/*')
    assert len(front) == 3 and len(front[0].xpath("./br")) == 2
    for i, (node, raw) in enumerate(zip(front, structure["frontispiece"], strict=True), 1):
        assert folded(" ".join(node.itertext())) == folded(raw)
        prose(f"front{i}", raw)
    prose("contents", dom.xpath("//nav/h2")[0].text_content())
    links = dom.xpath("//nav//a")
    for i, (link, entry) in enumerate(zip(links, structure["contents"], strict=True), 1):
        assert link.get("href") == "#" + entry["target"]
        assert link.text_content() == entry["text"]
        prose(f"contents{i:02}", entry["text"])

    tables = {t["sourceId"]: t for t in translated_tables["tables"]}
    notes = [b for b in structure["blocks"] if b["kind"] == "note"]
    marks = {n["id"][5:]: n["mark"] for n in notes}
    for note in notes:
        key = note["id"]
        mark = note["mark"]
        assert elements[key].tag == "aside"
        anchor = elements["ref-" + key]
        assert anchor.text == mark and anchor.get("href") == "#" + key
        back, = elements[key].xpath("./a")
        assert back.text == mark and back.get("href") == "#ref-" + key
    rows = cells = 0
    for block in structure["blocks"]:
        for b in (block["blocks"] if block["kind"] == "note" else [block]):
            key = b["id"]
            node = elements[key]
            if b["kind"] != "table":
                raw = re.sub(r"⟦([0-9-]+)⟧", lambda m: marks[m[1]], b["text"])
                assert folded(node.text_content()) == folded(raw), key
                prose(key, raw)
                continue
            table = tables[key]
            for tr, original, translated in zip(node.xpath("./tr"), b["rows"], table["rows"], strict=True):
                row_key = translated["id"]
                unit, = units[row_key]
                checked.add(row_key)
                for field in ("text", "gloss", "source"):
                    assert unit[field] == translated[field], (row_key, field)
                originals = [c for c in translated["cells"] if not c["isCarry"]]
                for td, c, native in zip(tr.xpath("./td | ./th"), original, originals, strict=True):
                    assert td.text_content() == c["value"] == native["source"], row_key
                    assert (td.tag == "th") == bool(c["label"])
                    assert int(td.get("rowspan", 1)) == c["rows"] == native["rowSpan"]
                    assert int(td.get("colspan", 1)) == c["cols"] == native["colSpan"]
                    cells += 1
                rows += 1
    assert checked == units.keys()
    assert (len(links), len(notes), len(tables), rows, cells) == (83, 36, 19, 409, 2705)
    assert ledger["units"][-1]["source"] == dom.xpath("//main/*[last()]")[0].text_content() == "FINIS."
    assert [b["book"] for b in structure["blocks"] if b["kind"] == "heading"
            and b["text"].startswith("INTRODUCTION")] == [0, 2, 4]
    return dict(contentsEntries=len(links), footnotes=len(notes), tables=len(tables),
                tableRows=rows, originalTableCells=cells, reconstructedSourceBlocks=len(checked))


def check_numerals(units, readings):
    """Check written decimal numerals and printed fractional signs outside table grids."""
    by_unit = defaultdict(list)
    for item in readings:
        by_unit[item["unit"]].append(item)
    number = re.compile(r"(?<![a-zA-Z0-9])(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?![0-9])")
    raised_fraction = re.compile(r"([⁰¹²³⁴⁵⁶⁷⁸⁹]+)⁄([₀₁₂₃₄₅₆₇₈₉]+)")
    numerals = vulgar = stacked = 0
    for u in units:
        if u.get("tableId"):
            continue
        key = u["id"]
        ns = by_unit[key]
        integers = {r["value"] for r in ns} | {r["denominator"] for r in ns if r["kind"] == "fraction"}
        fractions = {Fraction(r["value"], r["denominator"]) for r in ns}
        for token in number.findall(u["source"]):
            numerals += 1
            value = int(token.replace(",", ""))
            if key == "smith.v2-1979-933.001" and token == "210,211":
                assert {210, 211} <= integers  # Two consecutive page references.
            elif key == "smith.v2-2267-1000.007" and value in (308, 325):
                assert value * 1000000 in integers  # The unit in this sentence is millions of livres.
            else:
                assert value in integers, (key, token)
        for char in u["source"]:
            if "VULGAR FRACTION" in unicodedata.name(char, ""):
                vulgar += 1
                assert Fraction(unicodedata.numeric(char)).limit_denominator(1000) in fractions, (key, char)
        for numerator, denominator in raised_fraction.findall(u["source"]):
            stacked += 1
            n, d = (int(unicodedata.normalize("NFKC", x)) for x in (numerator, denominator))
            if (n, d) == (3, 12):  # Smith states the unreduced numerator and denominator.
                assert {3, 12} <= integers and "penny:g" in u["analysis"], key
            else:
                assert Fraction(n, d) in fractions, (key, n, d)
    return dict(decimalNumeralOccurrencesInProse=numerals, vulgarFractionSignsInProse=vulgar,
                stackedFractionSignsInProse=stacked)


def check_publication():
    native = BOOK / (TITLE + " - Four-Column Progressive Edition.vay")
    source_hash, native_hash = digest(SOURCE), digest(native)
    layout = read(WORK / "layout-validation.json")
    ledger = read(WORK / "ledger.json")
    coverage = read(WORK / "coverage.json")
    source_review = read(WORK / "source-review.json")
    structure = read(WORK / "english-structure.json")
    toc = read(WORK / "contents-folios.json")
    assert native_hash == layout["sha256"] == toc["nativeSha256"]
    assert source_hash == source_review["sourceSha256"] == ledger["sourceSha256"] == toc["sourceSha256"]
    assert ledger["status"] == coverage["status"] == "complete"
    assert ledger["sourceWords"] == ledger["translatedSourceWords"]
    assert coverage["sourceBlocks"] == coverage["finishedSourceBlocks"] and not coverage["partialSourceBlocks"]
    assert layout["allFourColumnsMatchLedger"] and layout["saveReopenIdentical"]
    assert layout["geometryAndPaintPreserved"] and layout["templateUnchanged"]
    assert layout["missingGlyphs"] == layout["verticalOverset"] == 0
    units = ledger["units"]
    assert len(units) == layout["units"] == len({u["id"] for u in units})
    tables = read(WORK / "table-translations.json")
    source_result = check_source(SOURCE, structure, ledger, tables)
    assert source_result["reconstructedSourceBlocks"] == coverage["sourceBlocks"]
    navigation_path = WORK / "Milestones/English navigation.json"
    navigation = read(navigation_path)
    assert navigation["sourceSha256"] == source_hash
    assert navigation["contents"] == [e["target"] for e in structure["contents"]]
    notes = [b["id"] for b in structure["blocks"] if b["kind"] == "note"]
    assert navigation["notes"] == [dict(note=key, returnedTo="ref-" + key) for key in notes]
    for kind in ("footnote", "table"):
        specialist = read(WORK / (kind + "-layout-review.json"))
        assert specialist["identicalMaterialInSourceSha256"] == source_hash
        assert specialist["allFourColumnsMatchLedger"] and specialist["saveReopenIdentical"]
    errata = [r for r in source_review["repairs"] if r["reason"] == "Printed erratum"]
    assert [(r["volume"], r["page"]) for r in errata] == [(2, 467), (2, 488)]
    volume_two = etree.parse(str(WORK / "Witnesses/vol2.xml"))
    leaf, = volume_two.xpath("//FRONT//DIV1[@TYPE='errata']")
    directions = folded(" ".join(leaf.itertext()))
    unit_by_id = {u["id"]: u for u in units}
    for correction, uid, replacement in zip(errata, ("smith.v2-1878-874.003", "smith.v2-1970-929.004"),
                                            ("read moveable.", "read three shillings and four-pence a bushel."),
                                            strict=True):
        assert f"Page {correction['page']}," in directions and replacement in directions
        assert correction["after"] in unit_by_id[uid]["source"] and correction["before"] not in unit_by_id[uid]["source"]

    spreads = read(WORK / "page-index.json")["spreads"]
    assert len(spreads) * 2 == layout["pages"]
    assert list(chain.from_iterable(s["unitIds"] for s in spreads)) == [u["id"] for u in units]
    openings = {key: s["leftPage"] for s in spreads for key in s["unitIds"]}
    positions = read(WORK / "numbering-validation.json")
    n_pages = layout["pages"]
    assert len(positions) == n_pages * 2 and all(x["status"] == "placed" for x in positions)
    assert Counter((x["pageNumber"], x["pageMode"]) for x in positions) == {
        (p, mode): 1 for p in range(1, n_pages + 1) for mode in ("one", "two")}
    digits = {x["pageNumber"]: x["text"] for x in positions if x["pageMode"] == "two"}
    by_source = {u["sourceId"]: u for u in units}
    for i, entry in enumerate(structure["contents"], 1):
        target = entry["target"]
        page = openings[f"smith.{target}.001"]
        assert toc["openings"][target] == page
        assert by_source[f"contents{i:02}"]["contentsFolioText"] == dict(
            text=" · " + digits[page], gloss=" · " + str(page), source=" · " + str(page))
    readings = read(WORK / "unta-readings.json")
    numerical_result = check_numerals(units, readings)
    witnesses = check_witnesses(source_review)
    visual_review = check_visual_review(native_hash, source_hash, openings)
    return dict(title=TITLE, status="complete", native=native.name, nativeSha256=native_hash,
                english=SOURCE.name, englishSha256=source_hash, sourceWords=ledger["sourceWords"],
                alignedPassages=len(units), nativePages=n_pages, spreads=len(spreads),
                foliosInBothModes=len(positions), contentsOpeningTargets=len(toc["openings"]),
                allFourColumnsMatchReopenedNative=True, exactSaveReopen=True,
                missingGlyphs=0, verticalOverset=0, keyedNumeralOccurrences=len(readings),
                tableNumeralOccurrences=sum("column" in r for r in readings),
                printedCorrections=errata, witnesses=witnesses, visualReview=visual_review,
                verifiedEnglishLinkActivations=len(navigation["contents"]) + 2 * len(notes),
                englishNavigationReceipt=navigation_path.relative_to(WORK).as_posix(),
                **source_result, **numerical_result)


if __name__ == "__main__":
    report = check_publication()
    path = WORK / "completion-report.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{report['nativePages']} native pages, {report['alignedPassages']} aligned passages.")
