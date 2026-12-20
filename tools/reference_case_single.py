"""Review the single-volume dictionary, thesaurus and idioms against their saved spreads."""

import sys
from tools.reference_case import (
    TMP,
    SV,
    PL,
    LT,
    LEX,
    MAXIMA,
    base,
    staged,
    load,
    dump,
    sha,
    complete,
    unpack,
    guide_rows,
    review_frames,
    pathkey,
    opening_preview,
    store,
    stamp,
    check_case,
)


def book_paths(k):
    prefix = (
        "Vayrshemon "
        + {
            "original-dictionary": "Dictionary",
            "original-thesaurus": "Thesaurus",
            "idioms": "Idiom Inventory",
        }[k]
    )
    return SV / (prefix + " - " + PL), SV / (prefix + " - " + LT)


def progressive(k):
    p, q = book_paths(k)
    work = p / "Working"
    book = next(f for f in p.glob("*.vay") if "Expanded" not in f.name)
    meta = work / "publication.json"
    m = load(base(meta))
    assert m["sha256"] == sha(base(book))
    files = [book, meta]
    doc = unpack(load(base(book)))
    rows = list(guide_rows(doc["state"]["pages"]))
    assert len(rows) == m["rows"]
    if k == "original-dictionary":
        path = work / "dictionary-rows.json.gz"
        d = load(base(path))
        lookup = {
            s["id"]: s["construction"]
            for n in load(staged(LEX))["nodes"]
            for s in n["reads"]
            if s.get("construction")
        }
        assert len(lookup) == 21916
        for r, s in zip(rows, d["rows"], strict=True):
            assert all(r[t] == s[t] for t in ("text", "gloss", "source"))
            r["id"] = s["id"]
            if "article" in s:
                s["gloss"] = lookup.pop(s["id"])
            elif s["section"] == "opening":
                s["gloss"] = complete(s["text"], s["gloss"])
            check_case(r["gloss"], s["gloss"])
        assert not lookup
        dump(staged(path), d)
        files.append(path)
        revised = d["rows"]
        m["ledgerSha256"] = sha(staged(path))
    elif k == "idioms":
        path = work / "entries.json"
        entries = load(base(path))
        index = {v["native"] + ": " + v["definition"]["native"]: v for v in entries}
        assert len(index) == 844
        ex = {x["native"]: x for v in entries for x in v["examples"]}
        assert len(ex) == 847
        citations = {
            v["example"]: v
            for v in load(staged(SV / "Vayrshemon Dictionary/Working/galileo-senses.json.gz"))[
                "entries"
            ].values()
        }
        revised = []
        for r in rows:
            t = r["text"]
            g = r["gloss"]
            if t in index:
                e = index.pop(t)
                definition = e["definition"]
                old = definition["gloss"]
                assert g.endswith(": " + old)
                definition["gloss"] = complete(definition["native"], old)
                g = g[: -len(old)] + definition["gloss"]
            elif t in ex:
                ex.pop(t)
                if t in citations:
                    g = citations[t]["exampleGloss"]
                else:
                    g = complete(t, g)
            else:
                g = complete(t, g)
            check_case(r["gloss"], g)
            revised.append(dict(r, gloss=g))
        assert not ex and not index
        dump(staged(path), entries)
        files.append(path)
    else:
        path = work / "ledger.json"
        ledger = load(base(path))
        for unit in ledger["units"]:
            unit["gloss"] = complete(unit["text"], unit["gloss"])
        dump(staged(path), ledger)
        files.append(path)
        revised = []
        for r in rows:
            t = r["text"]
            g = r["gloss"]
            if ": " in t:
                a, sep, b = g.partition(": ")
                if sep:
                    g = a + sep + complete(t.partition(": ")[2], b)
            elif t[:1] in MAXIMA:
                g = complete(t, g)
            check_case(r["gloss"], g)
            revised.append(dict(r, gloss=g))
    result = review_frames(doc, rows, revised, k)
    opening_preview(doc)
    store(doc, staged(book))
    m.update(
        sha256=sha(staged(book)),
        capitalization=result["counts"],
        reviewedColumnsSha256=stamp([[r[n] for n in ("text", "gloss", "source")] for r in revised]),
    )
    dump(staged(meta), m)
    result["paths"] = list(map(pathkey, files))
    dump(TMP / "proofs" / (k + ".json.gz"), result)
    print(k, result["counts"], flush=True)


def print_book(k):
    from tools.library_case_print import pe, record, PdfReader

    p, q = book_paths(k)
    work = p / "Working"
    prog = load(staged(work / "publication.json"))
    path = next(f for f in q.glob("*.vay") if "Expanded" not in f.name)
    pdf = next(f for f in q.glob("*.pdf") if "Expanded" not in f.name)
    manifest = q / "edition-manifest.json"
    m = load(base(manifest))
    assert sha(base(path)) == m["nativeSha256"] and sha(pdf) == m["pdfSha256"]
    doc = unpack(load(base(path)))
    st = doc["state"]
    ed = st["printEdition"]
    pe.validate(st)
    pp = {p["pageId"]: pe.text_of(p) for p in st["pages"]}
    entries = {r["id"]: record(r, pp) for r in ed["verses"] if not r["id"].startswith("nav/")}
    paths = [manifest]
    if k == "original-dictionary":
        d = load(staged(work / "dictionary-rows.json.gz"))
        count = 0
        for r in d["rows"]:
            if "article" in r:
                a = r["article"]
                assert entries[r["id"]].endswith(a["definition"] + " " + a["example"]), r["id"]
                count += 1
        assert count == 21916
        m.update(sourceProgressiveSha256=prog["sha256"], sourceLedgerSha256=prog["ledgerSha256"])
    else:
        if k == "idioms":
            count = 0
            for e in load(staged(work / "entries.json")):
                assert entries[e["id"]] == e["native"] + ": " + e["definition"]["native"]
                for n, x in enumerate(e["examples"], 1):
                    assert entries[e["id"] + "-ex" + str(n)] == x["native"]
                    count += 1
            assert count == 847
            ed["ledgerSha256"] = sha(staged(work / "entries.json"))
        else:
            count = 0
            for key, v in load(work / "sense-register.json").items():
                assert entries["term-" + key + "-ex1"] == v["example"]
                count += 1
        assert ed["sourceSha256"] == m["sourceSha256"]
        ed["sourceSha256"] = m["sourceSha256"] = prog["sha256"]
        pe.validate(st)
        store(doc, staged(path))
        m["nativeSha256"] = sha(staged(path))
        paths.append(path)
    dump(staged(manifest), m)
    result = dict(
        pages=len(st["pages"]),
        pdf=sha(pdf),
        physical=len(PdfReader(pdf).pages),
        records=count,
        paths=list(map(pathkey, paths)),
        changed=[],
        edits={},
        sha=m["nativeSha256"],
    )
    dump(TMP / "proofs" / (k + "-master.json"), result)
    print(k, count, flush=True)


if __name__ == "__main__":
    for key in sys.argv[1:]:
        progressive(key)
        print_book(key)
