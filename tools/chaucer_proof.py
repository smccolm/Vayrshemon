"""Reopen the local book and test every printed row against the source and analyses."""

from tools.chaucer_source import *
from tools.translation_policy import display, validate_edition, check_name
from tools.compose_historical_book import texts
from tools.unta_language import quantity, semantic_key
from vayrshemon.file_api import FileSession
from vayrshemon import language, saved_preview
from PySide6.QtWidgets import QApplication
import os, shutil
from collections import Counter, defaultdict


def run():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    draft = "draft" in sys.argv
    target = (CACHE / "before") if draft else WORK
    target.mkdir(exist_ok=True)
    native = BOOK / (BOOK.name + ".vay")
    layout = read(WORK / "layout-validation.json")
    units = read(WORK / "ledger.json.gz")["units"]
    uid = {x["id"]: x for x in units}
    vocab = read(WORK / "used-vocabulary.json.gz")
    counts = validate_edition(units, vocab)
    for x, e in read(WORK / "name-register.json").items():
        check_name(vocab[e["key"]], [x, *e["aliases"]])
    nums = read(WORK / "number-register.json")
    for k, (n, typ, d, mode, form) in nums.items():
        assert k == semantic_key(n, typ, d, notation=mode)
        assert quantity(n, typ, d, notation=mode)["form"] == form == vocab[k]["form"]
    spreads = read(WORK / "page-index.json")["spreads"]
    metrics = read(WORK / "line-measurements.json.gz")
    assert [v["id"] for v in units] == [v for s in spreads for v in s["unitIds"]]
    assert len(uid) == len(units) == layout["units"] and uid.keys() == metrics.keys()
    assert hashlib.sha256(native.read_bytes()).hexdigest() == layout["sha256"]
    print("Opening", layout["pages"], "pages", flush=True)
    session = FileSession(ROOT, source_fonts=False, recovery=False)
    session.log.emit = lambda *a, **kw: None
    session.remember = lambda *a, **kw: None
    session.open(native, advance_revision=False)
    state = session.state
    assert (
        session.saved_hash == layout["sha256"]
        and session.saved_page_mode == "two"
        and state["title"] == TITLE
    )
    assert len(state["pages"]) == len(spreads) * 2 == layout["pages"]
    assert saved_preview.state_hash(state) == session.saved_preview["stateSha256"]
    lex = {e["id"]: e for e in language.dataset(state["language"])["lexicon"]}
    reg = pickle.load(open(CACHE / "lang.pkl", "rb"))
    for k, e in vocab.items():
        ent = lex["ct.lex." + k]
        assert ent["headword"] == e["form"] and ent["senses"][0]["definition"] == (
            e.get("meaning") or e["label"]
        )
        if not (draft and k in reg.lexicon and k not in reg.glosses and e["label"] == k.replace("_", " ")):
            reg.glosses[k] = e["label"]
        reg.lexicon[k] = e
    print("Embedded lexicon and saved state matched", flush=True)
    raw = SOURCE.read_text("utf8")
    cursor = 0
    seen = defaultdict(list)
    glyphs = defaultdict(set)
    error = 0
    page = {}
    heads = {}
    numbers = Counter()
    frags = []
    for s in spreads:
        left = s["leftPage"]
        rows = [uid[v] for v in s["unitIds"]]
        frames = [
            f
            for p in state["pages"][left - 1 : left + 1]
            for f in sorted(p["frames"], key=lambda f: int(f["x"]))
        ]
        assert [f["name"] for f in frames] == [
            "Vayrshemon",
            "Transliteration 7",
            "Construction gloss",
            "Supplied English",
        ]
        starts = [[] for _ in rows]
        for col, (f, field) in enumerate(zip(frames, ("text", "text", "gloss", "source"), strict=True)):
            assert texts(f) == [v[field] for v in rows], (left, col)
            c = f["content"]
            doc = c["document"]
            fonts = {x["styleId"]: x["fontId"] for x in doc["styles"]}
            offset = 0.0
            for j, (v, para, block) in enumerate(
                zip(rows, c["paragraphs"], doc["stories"][0]["blocks"], strict=True)
            ):
                asc, adv, bottom, excess, track = metrics[v["id"]][col]
                top = offset + para["before"]
                assert top >= 0 and top + bottom <= int(f["height"]) / 1e6 + 0.001 and excess <= 1.0001, (
                    left,
                    col,
                    v["id"],
                )
                starts[j].append(top + asc)
                offset = top + adv + para["after"]
                for q in block["runs"]:
                    glyphs[fonts[q["styleId"]]].update(q.get("sourceText", q.get("text", "")))
        error = max(error, max(max(x) - min(x) for x in starts))
        for v in rows:
            a, b = v["offsets"]
            assert cursor <= a < b and not raw[cursor:a].strip(), (cursor, a)
            assert v["source"] == display(raw[a:b].replace("\n", " ")), (a, b, v["id"])
            cursor = b
            page[v["id"]] = left
            heads.setdefault(v["chapter"], left)
            for i in range(v["sourceLine"], v.get("lastLine", v["sourceLine"]) + 1):
                assert LINES[i]
                seen[i].append(v["id"])
            test = reg.compile(v["analysis"], initial=v["initial"])
            assert (
                all(test[k] == v[k] for k in ("text", "keys", "gloss"))
                and reg.reading(v["text"]) == v["transliteration"]
            ), v["id"]
            digits = [int(m) for m in re.findall("[0-9]+", v["source"])]
            assert digits == [nums[k][0] for k in v["keys"] if k in nums and nums[k][3] == "digits"], v["id"]
            numbers.update(nums[k][1] for k in v["keys"] if k in nums)
            if v["kind"] == "prose" and v["analysis"].split()[-1] in (
                "in",
                "he:g",
                "to",
                "of",
                "my",
                "i:g",
                "and",
                "the",
                "she:g",
                "wepl:g",
                "they:g",
                "on",
                "our",
                "for",
            ):
                frags.append(v["id"])
    assert error < 0.04 and not raw[cursor:].strip()
    assert list(seen) == [i for i, x in enumerate(LINES) if display(x)]
    for font, chars in glyphs.items():
        bad = [c for c in chars if not c.isspace() and ord(c) not in session.fonts.faces[font].cmap]
        assert not bad, (font, bad)
    print("Full source and native comparison", len(seen), "lines", len(frags), "open prose lines", flush=True)
    report = dict(
        layout,
        sourceSha256=HASH,
        sourceLines=len(LINES) - 1,
        nonblankLines=len(seen),
        sourceWords=len(WORD.findall(raw)),
        categories=Counter(kind(i) for i in seen),
        checkedSavedUnits=len(uid),
        maxAlignmentErrorPt=error,
        openings=heads,
        verifiedNameUses=sum(counts.values()),
        quantityUses=numbers,
        matchedVocabulary=len(lex),
        nativeOpen=True,
        previewHashVerified=True,
        completeSourceOffsets=True,
        allFourColumnsCompared=True,
        recompiledEveryAnalysis=True,
        glyphCoverage=True,
        proseFragmentsForReview=frags,
    )
    save(target / "proof.json", report)
    save(target / "line-pages.json.gz", [[i, seen[i], [page[x] for x in seen[i]]] for i in seen])
    if draft:
        for x in (
            "ledger.json.gz",
            "used-vocabulary.json.gz",
            "token-review.json.gz",
            "dictionary-additions.json",
            "name-register.json",
            "number-register.json",
            "page-index.json",
            "layout-validation.json",
        ):
            shutil.copy2(WORK / x, target / x)
        shutil.copy2(native, target / "draft.vay")
    print(
        json.dumps(
            {
                k: v
                for k, v in report.items()
                if k in ("pages", "nonblankLines", "categories", "maxAlignmentErrorPt", "quantityUses")
            }
        )
    )


if __name__ == "__main__":
    run()
