"""Check and issue reference pairs in progressive, then print order."""

import json
import re
import sys
import shutil
from collections import Counter
from pathlib import Path
from tools.reference_case import (
    R,
    D,
    PL,
    LT,
    SV,
    REVIEW,
    TMP,
    BOOKS,
    LEX,
    base,
    sha,
    staged,
    output,
    dump,
    load,
    cache,
    ledger,
    publish,
    pathkey,
    check_case,
)
from tools.reference_case_single import book_paths


def js(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def save_js(p, s):
    a = base(p).read_text("utf8")
    if a == s:
        return []
    check_case(a, s)
    staged(p).parent.mkdir(exist_ok=True, parents=True)
    staged(p).write_text(s, encoding="utf8", newline="")
    return [p]


def indices(k, root):
    files = []
    folder = root / "Index data"
    nodes = load(staged(LEX))["nodes"]
    if k == "reciprocal":
        for j in range(0, len(nodes), 200):
            p = folder / f"range-{j // 200}.js"
            files += save_js(p, "window.setRange(" + str(j // 200) + "," + js(nodes[j : j + 200]) + ");")
        p = folder / "words.js"
        a = base(p).read_text("utf8")
        prefix, x = a.split("window.words=", 1)
        words, cut = json.JSONDecoder().raw_decode(x)
        for w, n in zip(words, nodes, strict=True):
            assert w[0] == n["roman"] and w[2] == n["form"]
            if n.get("old"):
                w[8] = " ".join(r["gloss"] for r in n["reads"])
                if n["reads"][0]["gloss"].lower() == w[1].lower():
                    w[1] = n["reads"][0]["gloss"]
        files += save_js(p, prefix + "window.words=" + js(words) + x[cut:])
        return files
    p = folder / "locations.js"
    a = base(p).read_text("utf8")
    start = "window.referenceWords="
    assert a.startswith(start)
    words, cut = json.JSONDecoder().raw_decode(a[len(start) :])
    for entry in words:
        i = entry[0]
        if i >= len(nodes):
            continue
        n = nodes[i]
        assert entry[1] == n["form"] and entry[2] == n["roman"]
        labels = entry[3].split(" · ")
        new = {s["gloss"].lower(): s["gloss"] for s in n["reads"] if s.get("construction")}
        entry[3] = " · ".join(new.get(x.lower(), x) for x in labels)
    files += save_js(p, start + js(words) + a[len(start) + cut :])
    for m in load(root / "Working/volumes.json"):
        n = m["number"]
        p = folder / f"articles-{n:02}.js"
        prefix = f"window.referenceArticles[{n}]="
        a = base(p).read_text("utf8")
        assert a.startswith(prefix)
        articles = json.loads(a[len(prefix) : -1])
        expected = 0
        for r, s in zip(load(cache(k, n, True))["print"], load(cache(k, n))["print"], strict=True):
            if r == s:
                continue
            expected += 1
            assert r["kind"] == "example"
            key = r["id"]
            if k == "dictionary":
                i, j = re.fullmatch(r"w(\d+)\.(\d+)(?:gal|x)", key).groups()
                row = articles[i][int(j)]
                pos = 1
            else:
                group, mid = re.fullmatch(r"g(\d+)m(\d+)x", key).groups()
                (row,) = [v for v in articles[group] if v[0] == int(mid)]
                pos = 2
            assert row[pos].count(r["text"]) == 1
            row[pos] = row[pos].replace(r["text"], s["text"])
        if expected:
            text = prefix + js(articles) + ";"
            check_case(a, text, True)
            staged(p).parent.mkdir(exist_ok=True, parents=True)
            staged(p).write_text(text, encoding="utf8")
            files.append(p)
    return files


def aliases():
    f = R / "Working/library-links.json"
    mapping = load(base(f))
    revised = []
    for name, original in mapping.items():
        p = Path(name)
        if p.suffix != ".vay" or "Progressive" not in name:
            continue
        assert p.resolve().is_relative_to(SV) and sha(base(p)) == original
        if "Expanded Four-Column" in p.name:
            target = next((R / PL).glob("Volume 00*"))
        else:
            target = R / PL / p.name
        assert sha(base(target)) == original, (p, target)
        staged(p).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(staged(target), staged(p))
        revised.append(p)
        mapping[name] = sha(staged(p))
    assert len(revised) == 76
    for name, digest in mapping.items():
        assert sha(output(Path(name))) == digest
    dump(staged(f), mapping)
    return [*revised, f]


def prepare(k):
    progressive = []
    letter = []
    counts = Counter()
    books = []
    volumes = []
    links = []
    deltas = []
    if k in BOOKS:
        root = BOOKS[k]
        work = root / "Working"
        idx = work / ("verification.json" if k == "reciprocal" else "publication.json")
        pub = load(base(idx))
        quantity = len(load(work / "volumes.json"))
        for n in range(quantity + 1):
            review = load(TMP / "proofs" / f"{k}-{n:02}.json.gz")
            assert review["sha"] == sha(staged(SV / review["paths"][0]))
            counts.update(review["counts"])
            deltas.append(dict(volume=n, changes=review["changes"], adjustments=review["adjustments"]))
            progressive.extend(SV / p for p in review["paths"])
            if n:
                assert sha(cache(k, n)) == review["key"]
                receipt = load(TMP / "proofs" / f"{k}-letter-{n:02}.json")
                assert receipt["key"] == review["key"]
                book = root / LT / f"Volume {n:02}.vay"
                pdf = book.with_name(book.stem + " - Duplex Print.pdf")
                assert sha(output(book)) == receipt["sha"] and sha(output(pdf)) == receipt["pdf"]
                letter.extend(SV / p for p in receipt["paths"])
                volumes.append(receipt)
                counts["letterRows"] += receipt["records"]
            books.append(review["paths"][0])
        if k == "reciprocal":
            master = load(work / "complete-print-native.json")
            bound = load(work / "complete-pdf.json")
            pdf = root / LT / bound["file"]
            book = root / LT / master["file"]
            assert sha(pdf) == bound["sha256"] and sha(book) == master["sha256"]
            result = dict(
                sha=sha(book), pdf=sha(pdf), pages=master["pages"], changed=[], paths=[], edits={}
            )
            progressive.append(LEX)
            for name in ("verification.json", "lexical-verification.json"):
                f = work / name
                d = load(base(f))
                assert d["lexicalLedgerSha256"] == sha(base(LEX))
                d["lexicalLedgerSha256"] = sha(staged(LEX))
                if name == "verification.json":
                    for v in d["volumeHashes"]:
                        number = v["volume"]
                        rec = load(output(work / f"Publication/{v['format']}-{number:02}.json"))
                        for field in ("sha256", "ledger", "ledgerSha256"):
                            if field in v:
                                v[field] = rec[field]
                dump(staged(f), d)
                progressive.append(f)
            progressive.extend(aliases())
        else:
            result = load(TMP / "proofs" / f"{k}-master.json")
            pdf = root / LT / (root.name + " - Duplex Print.pdf")
            book = root / LT / (root.name + ".vay")
            if k == "dictionary":
                progressive.extend(
                    D / "Working" / name for name in ("galileo-senses.json.gz", "riemann-senses.json.gz")
                )
            pub.update(printedSha256=result["sha"], pdfSha256=result["pdf"])
            for v in pub["volumeHashes"]:
                v[2] = load(output(work / f"Publication/{v[0]}-{v[1]:02}.json"))["sha256"]
            dump(staged(idx), pub)
            letter.append(idx)
        print("Checking lookup data", k, flush=True)
        links = indices(k, root)
        progressive.extend(links)
        main = next(root.glob("Open*.html"))
    else:
        root, q = book_paths(k)
        proof = load(TMP / "proofs" / (k + ".json.gz"))
        counts.update(proof["counts"])
        progressive.extend(SV / p for p in proof["paths"])
        main = progressive[0]
        deltas.append(dict(volume=1, changes=proof["changes"], adjustments=proof["adjustments"]))
        books = [pathkey(main)]
        result = load(TMP / "proofs" / (k + "-master.json"))
        counts["letterRows"] = result["records"]
        pdf = next(p for p in q.glob("*.pdf") if "Expanded" not in p.name)
        book = next(p for p in q.glob("*.vay") if "Expanded" not in p.name)
    assert sha(output(pdf)) == result["pdf"] and sha(output(book)) == result["sha"]
    counts.update(
        pdfPagesUpdated=len(result["changed"]), printPages=result["pages"], indexFiles=len(links)
    )
    letter.extend(SV / p for p in result["paths"])
    print(k, dict(counts), flush=True)
    log = dict(
        key=k,
        main=pathkey(main),
        printBook=pathkey(book),
        pdf=pathkey(pdf),
        counts=counts,
        master=result,
        volumes=volumes,
        books=books,
        progressive=list(map(pathkey, progressive)),
        print=list(map(pathkey, letter)),
    )
    dump(TMP / "releases" / (k + ".json"), log)
    dump(TMP / "releases" / (k + "-changes.json.gz"), deltas)


def release(k):
    plan = load(TMP / "releases" / (k + ".json"))
    for part in ["progressive", "print"]:
        plan[part] = publish([SV / p for p in plan[part]])
        print(k, part, len(plan[part]), flush=True)
    for n, _ in enumerate(plan["volumes"], 1):
        p = ledger(k, n)
        assert sha(p) in {sha(cache(k, n, True)), sha(cache(k, n))}
        tmp = p.with_suffix(".new")
        shutil.copyfile(cache(k, n), tmp)
        tmp.replace(p)
    dump(REVIEW / (k + ".json"), plan)
    shutil.copyfile(TMP / "releases" / (k + "-changes.json.gz"), REVIEW / (k + "-changes.json.gz"))


if __name__ == "__main__":
    for key in sys.argv[2:]:
        (release if sys.argv[1] == "release" else prepare)(key)
