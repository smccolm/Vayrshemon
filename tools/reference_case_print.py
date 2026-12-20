"""Update only dated source quotations in Letter volumes, retaining all page references."""

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import sys
from tools.reference_case import (
    PL,
    LT,
    TMP,
    BOOKS,
    base,
    sha,
    cache,
    pathkey,
    load,
    staged,
    output,
    store,
    dump,
    stamp,
    unpack,
    check_case,
)
from tools.library_case_print import page_edits, update_records, write_pdf, Typesetter, pe, QApplication


def proof_for(state):
    from vayrshemon.book_fonts import proof_source
    return Typesetter(proof_source(state))


def read_rows(data):
    return {r["id"]: " ".join(r["text"].split()) for r in data["print"]}


def unit(job):
    k, n = job
    _app = QApplication.instance() or QApplication([])
    root = BOOKS[k]
    src = root / PL / f"Volume {n:02}.vay"
    pg = load(output(root / f"Working/Publication/progressive-{n:02}.json"))
    data = load(cache(k, n))
    assert pg["ledger"] == stamp(data["rows"]) and pg["sha256"] == sha(output(src))
    before = load(cache(k, n, True))
    path = root / f"Working/Publication/print-{n:02}.json"
    info = load(base(path))
    book = root / LT / src.name
    pdf = book.with_name(book.stem + " - Duplex Print.pdf")
    assert info["sha256"] == sha(base(book)) and info["pdfSha256"] == sha(base(pdf))
    assert info["ledger"] == stamp(before["print"])
    log = TMP / "proofs" / f"{k}-letter-{n:02}.json"
    if log.exists():
        r = load(log)
        if r["key"] == sha(cache(k, n)) and r["sha"] == sha(output(book)) and r["pdf"] == sha(output(pdf)):
            return r
    st = (doc := unpack(load(base(book))))["state"]
    ed = st["printEdition"]
    prior = read_rows(before)
    revised = read_rows(data)
    updates, count = update_records("reference", st, prior, revised)
    assert count == len(revised) == len(data["print"])
    paths = []
    stats = Counter()
    changed = []
    if updates:
        proof = proof_for(st)
        changed = page_edits("reference", st, proof, updates, stats)
        new = stamp(data["print"])
        for field in ("sourceSha256", "ledgerSha256"):
            assert ed[field] == info["ledger"]
            ed[field] = new
        info["ledger"] = new
        pe.validate(st)
        store(doc, staged(book))
        write_pdf("reference", st, proof, changed, pdf, source=base(pdf), target=staged(pdf))
        info.update(sha256=sha(staged(book)), pdfSha256=sha(staged(pdf)))
        dump(staged(path), info)
        paths = [pathkey(p) for p in (book, pdf, path)]
    assert len(st["pages"]) == info["pages"] and info["physicalPages"] == info["pages"] + 1
    result = dict(
        key=sha(cache(k, n)),
        volume=n,
        records=count,
        pages=info["pages"],
        edits=stats,
        paths=paths,
        changed=[i for i, p, s in changed],
        sha=info["sha256"],
        pdf=info["pdfSha256"],
    )
    dump(log, result)
    return result


def body(page, spec):
    text = pe.text_of(page)
    return [(line, text[line["start"] : line["end"]]) for line in spec["lines"] if line["baseline"] > 77]


def bind(k):
    _app = QApplication.instance() or QApplication([])
    folder = BOOKS[k]
    f = folder / "Working"
    a = f / "complete-pdf.json"
    b = f / "complete-print-native.json"
    pdf_meta = load(base(a))
    native = load(base(b))
    pdf = folder / LT / pdf_meta["file"]
    book = folder / LT / native["file"]
    assert sha(base(book)) == native["sha256"] and sha(base(pdf)) == pdf_meta["sha256"]
    doc = unpack(load(base(book)))
    st = doc["state"]
    ed = st["printEdition"]
    updates = {}
    checked = 0
    paths = []
    for vol in pdf_meta["volumes"]:
        n = vol["volume"]
        log = load(TMP / "proofs" / f"{k}-letter-{n:02}.json")
        part = folder / LT / f"Volume {n:02}.vay"
        assert log["sha"] == sha(output(part))
        vol["sourceSha256"] = log["pdf"]
        sub = unpack(load(output(part)))["state"]
        pages = sub["pages"][2:]
        assert len(pages) == vol["lastPhysicalPage"] - vol["firstPhysicalPage"] + 1
        for num, p in enumerate(pages, vol["firstPhysicalPage"]):
            orig = st["pages"][num - 1]
            pid = orig["pageId"]
            lines = body(p, sub["printEdition"]["pages"][p["pageId"]])
            target = body(orig, ed["pages"][pid])
            text = list(pe.text_of(orig))
            for (_, new), (line, previous) in zip(lines, target, strict=True):
                if new != previous:
                    check_case(previous, new, True)
                    text[line["start"] : line["end"]] = new
            if "".join(text) != pe.text_of(orig):
                updates[pid] = "".join(text)
            checked += 1
        del pages, sub
    assert checked == len(st["pages"]) - 1
    for record in ed["verses"]:
        if record["id"] in updates:
            record["sha256"] = pe.hash_text(updates[record["id"]])
    proof = proof_for(st)
    counts = Counter()
    changed = page_edits("reference", st, proof, updates, counts)
    print("Master", k, checked, len(changed), counts, flush=True)
    assert len(changed) == sum(
        len(load(TMP / "proofs" / f"{k}-letter-{v['volume']:02}.json")["changed"])
        for v in pdf_meta["volumes"]
    )
    staged(book).parent.mkdir(exist_ok=True, parents=True)
    write_pdf("reference", st, proof, changed, pdf, source=base(pdf), target=staged(pdf))
    ed["sourceSha256"] = pdf_meta["sha256"] = sha(staged(pdf))
    ed["ledgerSha256"] = stamp(
        [
            load(output(f / f"Publication/print-{v['volume']:02}.json"))["ledger"]
            for v in pdf_meta["volumes"]
        ]
    )
    pe.validate(st)
    store(doc, staged(book))
    native["sha256"] = sha(staged(book))
    dump(staged(a), pdf_meta)
    dump(staged(b), native)
    paths.extend(map(pathkey, [a, b, book, pdf]))
    dump(
        TMP / "proofs" / f"{k}-master.json",
        dict(
            sha=native["sha256"],
            pdf=pdf_meta["sha256"],
            pages=len(st["pages"]),
            edits=counts,
            paths=paths,
            changed=[i for i, p, s in changed],
        ),
    )
    print("Master verified", k, flush=True)


if __name__ == "__main__":
    k = sys.argv[1]
    if sys.argv[2] == "bind":
        bind(k)
    else:
        import concurrent.futures as cf

        with ProcessPoolExecutor(int(sys.argv[2])) as pool:
            jobs = [pool.submit(unit, (k, m["number"])) for m in load(BOOKS[k] / "Working/volumes.json")]
            errors = []
            for done in cf.as_completed(jobs):
                try:
                    result = done.result()
                    print(k, result["volume"], result["records"], len(result["changed"]), flush=True)
                except Exception as e:
                    import traceback

                    traceback.print_exc()
                    errors.append(str(e)[:120])
            if errors:
                raise RuntimeError(errors[:3])
