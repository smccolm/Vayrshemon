"""Verify the native Dialogue against Salusbury, the four columns, and the page plan."""
from collections import Counter, defaultdict
from hashlib import sha256
from html import escape
from itertools import groupby
import gzip
import json
import os
from urllib.parse import quote

from tools.compose_historical_book import texts
from tools.galileo_source import BOOK, WORK, ROOT, CACHE, SOURCE, SOURCE_SHA, TITLE, inventory, passage_readings
from tools.unta_language import digits, quantity, semantic_key
from tools.galileo_title_page import edition_units, EPIGRAPH, ROMAN, OMISSIONS


def read(name):
    path = WORK / name
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf8") as stream:
            return json.load(stream)
    return json.loads(path.read_bytes())


def verify_source(units):
    rows = list(inventory())
    original = SOURCE.read_text("utf-8-sig").splitlines()
    assert [r["source"] for r in rows if 0 < r["line"] < 9000] == [s for s in original if s.strip()]
    by_row = groupby(units, key=lambda u: u["sourceLine"])
    for row, (n, grouped) in zip(rows, by_row, strict=True):
        assert row["line"] == n
        cursor = 0
        for u in grouped:
            a, b = u["sourceOffsets"]
            assert cursor <= a < b and not row["source"][cursor:a].strip()
            assert u["source"] == row["source"][a:b] and u["chapter"] == row["chapter"]
            assert u["speaker"] == row["speaker"] and u["text"].strip() and u["gloss"].strip()
            cursor = b
        assert not row["source"][cursor:].strip()
    assert units[0]["source"] == TITLE and units[-1]["source"] == "THE END OF THE TABLE."
    return rows


def verify_figures():
    facsimiles = read("facsimile-register.json")
    assert sha256((ROOT / facsimiles["source"]).read_bytes()).hexdigest() == facsimiles["sha256"]
    figures = BOOK / "Source figures"
    for entry in facsimiles["leaves"]:
        assert sha256((figures / entry["file"]).read_bytes()).hexdigest() == entry["sha256"]
    plates = [e for e in facsimiles["leaves"] if e["role"].startswith("Dialogue ")]
    assert len(plates) == 4
    def links(items):
        return "<ul>" + "".join(
            f'<li><a href="{quote(e["file"])}">{escape(e["role"])} · scan leaf {e["scanLeaf"]}</a></li>'
            for e in items) + "</ul>"
    (figures / "Open the figures.html").write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8"><title>Galileo · Source figures</title>'
        '<style>body{font:1.12rem Georgia,serif;max-width:42rem;margin:3rem auto;padding:0 1rem}'
        'li{margin:.45rem 0}</style><h1>Dialogue Concerning the Two Chief World Systems</h1>'
        '<p>Figures and pages from Thomas Salusbury’s 1661 printing. Leaf numbers refer to the digitized volume.</p>'
        '<h2>Plates for the four dialogues</h2>' + links(plates) + '<h2>Other source leaves</h2>' +
        links([e for e in facsimiles["leaves"] if e not in plates]) + '</html>', "utf8")
    return len(facsimiles["leaves"])


def run():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    from vayrshemon import language, saved_preview, page_numbering, pages
    from vayrshemon.file_api import FileSession
    app = QApplication.instance() or QApplication([])
    ledger = read("ledger.json.gz")
    reviewed = ledger["units"]
    assert ledger["sourceSha256"] == SOURCE_SHA
    rows = verify_source(reviewed)
    units = edition_units(reviewed)
    assert len(units) == len(reviewed)-len(OMISSIONS)
    assert next(u["source"] for u in units if u["id"]==EPIGRAPH)==ROMAN
    nfig = verify_figures()
    uids = {u["id"]:u for u in units}
    assert len(uids) == len(units)
    lex = read("used-vocabulary.json.gz")
    numbers = read("unta-readings.json")
    for key, (n, kind, den, mode, form) in numbers.items():
        assert key == semantic_key(n, kind, den, notation=mode)
        expected = digits(n) if n >= 12**8 and mode == "digits" else quantity(n,kind,den,notation=mode)["form"]
        assert form == expected and (key not in lex or lex[key]["form"] == form)
    occurrences = sum(1 for u in units for k in u["keys"] if k in numbers)
    layout = read("layout-validation.json")
    spreads = read("page-index.json")["spreads"]
    measurements = read("line-measurements.json.gz")
    assert list(uids) == [uid for s in spreads for uid in s["unitIds"]] and measurements.keys() == uids.keys()
    native = BOOK / (BOOK.name + ".vay")
    digest = sha256(native.read_bytes()).hexdigest()
    assert digest == layout["sha256"]
    print("Verified source coverage, figures, vocabulary references and Unta quantities", flush=True)
    session = FileSession(ROOT, source_fonts=False, recovery=False)
    session.remember = lambda *args, **kwargs: None
    session.log.emit = lambda *args, **kwargs: None
    session.open(native, advance_revision=False)
    state = session.state
    assert session.saved_hash == digest and session.saved_page_mode == "two" and state["title"] == TITLE
    assert saved_preview.state_hash(state) == session.saved_preview["stateSha256"]
    assert len(state["pages"]) == len(spreads)*2 == layout["pages"]
    dataset=language.dataset(state["language"])
    embedded = {e["id"]:e for e in dataset["lexicon"]}
    for k, e in lex.items():
        record = embedded["galileo.lex."+k]
        assert (record["headword"],record["senses"][0]["definition"]) == (e["form"],e["meaning"])
    shared=WORK/"Editorial review/Astronomical register"
    embedded_examples=0
    if (shared/"dictionary-search.js").exists():
        from tools.galileo_working import Reading
        transcribe=Reading().lang.reading
        corpus={e["id"]:e for e in dataset["corpus"]}
        grammar={e["id"]:e for e in dataset["grammar"]}
        for source,field,records,prefix in [("lexicon.json","entries",embedded,"galileo.lex."),
                                           ("grammar.json","rules",grammar,"galileo.rule.")]:
            for k,v in json.loads((shared/source).read_bytes())[field].items():
                x=v["example"]
                [cid]=records[prefix+k]["exampleIds"]
                c=corpus[cid]
                assert c["citations"]==[dict(sourceId="galileo.salusbury",locator=x["passage"])]
                assert (c["text"],c["transliteration"],c["rawGloss"],c["translation"])==(
                    x["native"],transcribe(x["native"]),x["gloss"],x["english"])
                embedded_examples+=1
    print("Verified native reopening and saved preview identity", flush=True)
    openings = {}
    locations = {}
    specific = {}
    excerpts = ("Shut your self up with some friend", "for (so long as the motion is uniforme",
                "100 pounds Haverdupoise make", "Never first 〈…〉 of them",
                "that did not the Text of Aristotle assert the contrary", "I confesse that your conceit seemeth to me",
                "Globe for the fame like to a Planet", "citing Cleomedes, Vitellion", "stars of Charls's Waine",
                "the Magnetick Phylosophy William","The Italian m•le is","5113294/5•00•••",
                "God hath given all things an inviolable Law","Compressive Motion is proper to Gravity",
                "two hundred and eleven, four thousand ninety sevenths")
    cues = {r["line"] for r in rows if r["cue"]}
    sample_lines = {7, 1389, 1457, 2935, 3685, 4363, 4596, 4612, 4892, 4964, 5239, 6023, 6287, 10001, 10015}
    glyphs = defaultdict(set)
    max_diff = 0.0
    for i, spread in enumerate(spreads):
        left, right = spread["leftPage"], spread["rightPage"]
        assert (left,right) == (2*i+1,2*i+2)
        records = [uids[k] for k in spread["unitIds"]]
        assert records[-1]["sourceLine"] not in cues
        for u in records:
            openings.setdefault(u["chapter"],left)
            if u["sourceLine"] in sample_lines:
                locations.setdefault(u["sourceLine"],left)
            for excerpt in excerpts:
                if excerpt in u["source"]:
                    specific.setdefault(excerpt,left)
        frames = [f for p in state["pages"][left-1:right] for f in sorted(p["frames"],key=lambda f:int(f["x"]))]
        assert [f["name"] for f in frames] == ["Vayrshemon","Transliteration 7","Construction gloss","Supplied English"]
        starts = [[] for u in records]
        for col, (f, field) in enumerate(zip(frames,("text","text","gloss","source"),strict=True)):
            assert texts(f) == [u[field] for u in records], (left,col)
            content = f["content"]
            doc = content["document"]
            fonts = {s["styleId"]:s["fontId"] for s in doc["styles"]}
            offset = 0.0
            for j, (u, para, block) in enumerate(zip(records,content["paragraphs"],doc["stories"][0]["blocks"],strict=True)):
                ascent, advance, bottom, excess, tracking = measurements[u["id"]][col]
                top = offset + para["before"]
                assert top >= 0 and top + bottom <= int(f["height"])/1e6 + .001 and excess <= 1.00001, (left,col,u["id"])
                starts[j].append(top + ascent)
                offset = top + advance + para["after"]
                for run in block["runs"]:
                    glyphs[fonts[run["styleId"]]].update(run.get("sourceText",run.get("text","")))
        max_diff = max(max_diff,*(max(x)-min(x) for x in starts))
    assert max_diff < .04 and set(locations) == sample_lines
    for font, chars in glyphs.items():
        missing = [c for c in chars if not c.isspace() and ord(c) not in session.fonts.faces[font].cmap]
        assert not missing,(font,missing)
    assert specific.keys() == set(excerpts)
    samples = sorted(set(layout["samplePages"]) | {p+i for p in [*locations.values(),*specific.values()] for i in (0,1)})
    for n in samples:
        p = state["pages"][n-1]
        for mode in ("one","two"):
            with page_numbering.scope(session, mode):
                folio = page_numbering.placement(session,p,"mono")
            assert folio["status"] == "placed" and folio["text"] == page_numbering.digits(n)
        stage = CACHE / f"reopened-{n}.png"
        pages.render(session,page_id=p["pageId"],path=stage,mode="mono",page_mode="two",dpi=75)
        stage.replace(WORK/"Proofs"/f"page-{n:05}.png")
        print("Rendered native page", n, flush=True)
    counts = Counter(u["chapter"] for u in units)
    report = dict(title=TITLE, native=native.name, sha256=digest, source=SOURCE.relative_to(ROOT).as_posix(),
        sourceSha256=SOURCE_SHA, suppliedWords=len(SOURCE.read_text("utf-8-sig").split()),
        suppliedNonblankRows=sum(0<r["line"]<9000 for r in rows),
        restoredWords=sum(len(r["source"].split()) for r in rows if r.get("witness")),
        restoredFolios=[236,237], facsimileLeaves=nfig, nativePages=layout["pages"], facingSpreads=len(spreads),
        alignedPassages=len(units), sectionOpenings=openings, unitsBySection=dict(counts),
        verifiedSourceOffsets=True, fourReopenedColumnsMatch=True, savedPreviewStateMatch=True,
        savedFontsCoverAllCharacters=True, maximumBaselineDifferencePt=round(max_diff,5),
        samplePages=samples, selectedPassagePages=specific, sampledFolioPlacements=len(samples)*2, embeddedLexicalEntries=len(lex),
        usedUntaForms=len(set(numbers)&set(lex)), untaOccurrences=occurrences,
        editorialStatus="Computer-assisted working translation. Source coverage and saved layout verified. Selected passages received individual readings. Whole-book literary and semantic review remains open.",
        passageReadings=sum(map(len,passage_readings().values())))
    (WORK/"completion-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n","utf8")
    comparison=WORK/"Editorial review/passage-comparison-summary.json"
    if comparison.is_file():
        receipt=json.loads(comparison.read_bytes())
        assert receipt["ledgerSha256"]==sha256((WORK/"ledger.json.gz").read_bytes()).hexdigest()
        assert receipt["passages"]==sum(len(u.get("sourcePassages",[u["id"]])) for u in reviewed)
        assert receipt["open"]+receipt["accepted"]==receipt["passages"]
        report.update(editorialStatus=receipt["status"],passageReadings=receipt["accepted"],verifiedEmbeddedExampleLinks=embedded_examples,
                      nativePassagesChanged=receipt["nativePassagesChanged"],openReadings=receipt["open"],
                      passageComparisonSummary=comparison.relative_to(WORK).as_posix())
        receipt.update(releasedNativeSha256=digest,nativePages=layout["pages"],
                       alignedBlocks=len(units),reviewedAlignedBlocks=len(reviewed))
        comparison.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n","utf8")
        (WORK/"completion-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n","utf8")
    print("Verified",report["nativePages"],"native pages",flush=True)


if __name__ == "__main__":
    run()
