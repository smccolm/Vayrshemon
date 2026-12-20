"""Case review for the reference editions. Preserve lexical forms and field boundaries."""

import hashlib
import json
import re
import shutil
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

from tools import library_capitalization as lc
from tools.library_capitalization import (
    ROOT,
    SV,
    PAIRS,
    load,
    dump,
    sha,
    amendments,
    frames,
    texts,
    blocks,
    unpack,
    replace_block,
    store,
    opening_preview,
    uppercase,
)

REVIEW = SV / "Archive/Editorial reviews/Reference capitalization"
OLD = SV / "Archive/Previous editions/Before reference capitalization review"
FIRST_RUN = ROOT / ".local/reference-case"
TMP = FIRST_RUN / "final"
R = next(SV.glob("Vayrshemon *Reciprocal Vocabulary"))
D = SV / "Vayrshemon Dictionary"
T = SV / "Vayrshemon Thesaurus"
BOOKS = {"dictionary": D, "thesaurus": T, "reciprocal": R}
PL = "Four-Column Progressive Edition"
LT = "Letter Print Edition"
LEX = R / "Working/reciprocal-lexicon.json.gz"
MAXIMA = set(PAIRS.values())
SECONDS = re.compile(r"([.?!:]\s+(?:·\s+)?(?:[\[“(]\s*(?:·\s+)?)?)([a-z])")
FIRST = re.compile(r"^((?:[\[“(]\s*(?:·\s+)?)?)([a-z])")
# Positional tags use dots inside parentheses. Abbreviations, letter initials,
# lookup labels and repeated cross-reference forms are not sentence boundaries.
ABBR = re.compile(r"(?:^|[\s·])(?:[A-Z]|Dr|Mr|Mrs|Ms|St|Lt|Capt|Rev|etc|vol|pp|p|e\.g|i\.e)$")


def before(p):
    return OLD / p.relative_to(SV)


def base(p):
    return before(p) if before(p).is_file() else p


def staged(p):
    return TMP / "revised" / p.relative_to(SV)


def output(p):
    return staged(p) if staged(p).exists() else p


def pathkey(path):
    return path.relative_to(SV).as_posix()


def publish(paths):
    items = []
    for p in dict.fromkeys(paths):
        a = sha(base(p))
        b = sha(staged(p))
        if a == b:
            continue
        assert sha(p) in (a, b), ("unexpected modification", p)
        if not before(p).exists():
            before(p).parent.mkdir(exist_ok=True, parents=True)
            shutil.copy2(p, before(p))
        assert sha(before(p)) == a
        items.append(dict(path=pathkey(p), before=a, after=b))
    for item in items:
        p = SV / item["path"]
        if sha(p) != item["after"]:
            tmp = p.with_name(p.name + ".capitalization")
            shutil.copyfile(staged(p), tmp)
            assert sha(tmp) == item["after"] and sha(p) == item["before"]
            tmp.replace(p)
        assert sha(p) == item["after"]
    return items


def stamp(rows):
    return hashlib.sha256(json.dumps(rows, ensure_ascii=False).encode()).hexdigest()


def ledger(k, n):
    folder = "semantic-expansion" if k == "reciprocal" else "conventional-reference/" + k
    return ROOT / ".local" / folder / "volumes" / f"{n:02}.json.gz"


def cache(k, n, old=False):
    return TMP / ("issued" if old else "ledgers") / k / f"{n:02}.json.gz"


def check_case(a, b, native=False):
    assert len(a) == len(b) and (
        all(x == y or PAIRS.get(x) == y for x, y in zip(a, b)) if native else a.lower() == b.lower()
    ), (a, b)


def cap(s):
    return s[:1].upper() + s[1:]


def gloss(g, initial=True):
    """Capitalize running constructions only. Never title-case a keyword or parse its tags as sentences."""
    text = uppercase(g)

    def start(m):
        if m[1][0] == "." and ABBR.search(text[: m.start()]):
            return m[0]
        return m[1] + m[2].upper()

    out = SECONDS.sub(start, text)
    if initial:
        out = FIRST.sub(lambda m: m[1] + m[2].upper(), out)
    return out


@lru_cache(None)
def proper_terms():
    # In the witness dictionary, "day", "love" and many other plain
    # nouns also name personifications. Do not project those senses.
    directory = next(SV.glob("Vayrshemon Dictionary - Four*")) / "Working"
    forms = load(base(directory / "attestations.json.gz"))["senses"]
    names, common = (
        set(),
        {"jackfruit", "god", "heaven", "hell", "earth", "sun", "lord", "king", "spirit", "son", "father"},
    )
    for s in forms.values():
        word = s["label"].partition("{")[0].lower()
        (names if s["pos"] == "proper" else common).add(word)
    return names - common


def recognized(g):
    return re.split(r"[({.,:;!?]", g, 1)[0].lower() in proper_terms()


def paired(native, g):
    # Where a word maps to one gloss slot, use the chart and the paired
    # occurrence to distinguish a name from its lowercase homonym.
    gs = g.split(" · ")
    words = native.split()
    if len(words) != len(gs):
        return g
    for i, (w, v) in enumerate(zip(words, gs)):
        if w[:1] in MAXIMA and re.match(r"[a-z]", v) and recognized(v):
            gs[i] = cap(v)
    return " · ".join(gs)


def complete(native, g):
    return paired(native, gloss(g, native[:1] in MAXIMA))


def construction(head, s):
    # The old dictionary stores three units in one gloss. Even when one
    # sense is a common noun another homograph may name a person.
    g = s["construction"]
    label, sep, rest = g.partition(". ")
    if not sep:
        return gloss(g, False)
    if head[:1] in MAXIMA and recognized(label):
        label = cap(label)
    label = uppercase(label)
    # One construction per definition sentence, followed by the example.
    count = len(re.findall(r"[.!?](?:\s|$)", s["definition"]))
    boundaries = [m for m in re.finditer(r"[.!?] (?:· )?", rest) if not ABBR.search(rest[: m.start()])]
    if count and len(boundaries) >= count:
        cut = boundaries[count - 1].end()
        first = complete(s["definition"], rest[:cut].rstrip())
        rest = first + rest[len(first) : cut] + complete(s["example"], rest[cut:])
    else:
        rest = complete(s["definition"], rest)
    return label + sep + rest


def lexical():
    lex = load(base(LEX))
    c = Counter()
    for n in lex["nodes"]:
        for s in n["reads"]:
            orig = s.copy()
            if s.get("construction"):
                s["construction"] = construction(n["form"], s)
                if s["gloss"] == orig["construction"].partition(". ")[0]:
                    s["gloss"] = s["construction"].partition(". ")[0]
            else:
                s["gloss"] = complete(s["definition"], s["gloss"])
                if s.get("exampleGloss"):
                    s["exampleGloss"] = complete(s["example"], s["exampleGloss"])
            for key in ["gloss", "construction", "exampleGloss"]:
                if s.get(key) != orig.get(key):
                    check_case(orig[key], s[key])
                    c[key] += 1
            c["senses"] += 1
    dump(staged(LEX), lex)
    print("Combined", c, flush=True)
    del lex
    for key in ("galileo", "riemann"):
        p = D / "Working" / (key + "-senses.json.gz")
        data = load(base(p))
        src = lc.ledgers(key)[0][1]
        assert data["ledgerSha256"] == sha(lc.baseline(src))
        updates = {u["id"]: u for u in load(src)["units"]}
        c = Counter()
        for s in data["entries"].values():
            s["gloss"] = complete(s["definition"], s["gloss"])
            if s["examplePassage"]:
                u = updates[s["examplePassage"]]
                assert u["source"] == s["exampleEnglish"]
                for column, attr in [("text", "example"), ("gloss", "exampleGloss")]:
                    check_case(s[attr], u[column], column == "text")
                    c[attr] += s[attr] != u[column]
                    s[attr] = u[column]
                c["matched"] += 1
            else:
                s["exampleGloss"] = complete(s["example"], s["exampleGloss"])
                c["composed"] += 1
        data["ledgerSha256"] = sha(src)
        if "manuscriptSha256" in data:
            data["manuscriptSha256"] = sha(next(lc.folders(key)[0].glob("*.vay")))
        dump(staged(p), data)
        print(key, c, flush=True)


def rows_for(k):
    from tools.riemann_dictionary import extend_nodes
    from tools.galileo_reference import extend_nodes as add_galileo

    nodes = load(staged(LEX))["nodes"]
    if k == "dictionary":
        extend_nodes(nodes, load(staged(D / "Working/riemann-senses.json.gz")))
    if k != "reciprocal":
        add_galileo(nodes, load(staged(D / "Working/galileo-senses.json.gz")), k)
    if k == "thesaurus":
        senses = {s["id"]: s for n in nodes for s in n["reads"]}
        groups = load(T / "Working/sense-groups.json")
        return {
            f"g{g['number']}m{m['word']}": senses.get(m["sense"]) for g in groups for m in g["members"]
        }
    return {f"w{n['id']}.{i}": s for n in nodes for i, s in enumerate(n["reads"])}


def revise(k, data, lookup):
    rows = {r["id"]: r for r in data["rows"]}
    printrows = {r["id"]: r for r in data["print"]}
    rows["title"]["gloss"] = gloss(rows["title"]["gloss"])
    for key, r in rows.items():
        if key not in lookup:
            continue
        s = lookup[key]
        if s is None:
            assert k == "thesaurus"
            r["gloss"] = gloss(r["gloss"], r["text"].partition(": ")[2][:1] in MAXIMA)
            if key + "x" in rows:
                ex = rows[key + "x"]
                ex["gloss"] = complete(ex["text"], ex["gloss"])
            continue
        label = s.get("construction") or s["gloss"]
        cut = len(r["gloss"]) - len(label)
        assert cut >= 0 and r["gloss"][cut:].lower() == label.lower(), (key, r["gloss"], label)
        r["gloss"] = r["gloss"][:cut] + label
        if s.get("construction"):
            assert r["text"].endswith(s["example"])
        else:
            ex = rows[key + "x"]
            ex["text"] = s["example"]
            if s.get("exampleGloss"):
                ex["gloss"] = s["exampleGloss"]
        printrows[key + ("-ex" if k == "reciprocal" else "x")]["text"] = s["example"]
        if witness := s.get("galileoWitness"):
            ex = rows[key + "gal"]
            ex.update(text=witness["example"], gloss=witness["exampleGloss"])
            printrows[key + "gal"]["text"] = witness["example"]


def prepare(k):
    lookup = rows_for(k)
    book = BOOKS[k]
    total = Counter()
    for m in load(book / "Working/volumes.json"):
        n = m["number"]
        first = cache(k, n, True)
        if not first.exists():
            first.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(ledger(k, n), first)
        data = load(first)
        for mode, name in (("progressive", "rows"), ("print", "print")):
            receipt = load(base(book / f"Working/Publication/{mode}-{n:02}.json"))
            assert receipt["ledger"] == stamp(data[name])
        revise(k, data, lookup)
        original = load(first)
        for name in ("rows", "print"):
            for a, b in zip(original[name], data[name], strict=True):
                assert {**a, **{f: b[f] for f in ("text", "gloss") if f in a}} == b
                for f in ("text", "gloss"):
                    if a.get(f) != b.get(f):
                        check_case(a[f], b[f], f == "text")
                        total[name + f] += 1
        dump(cache(k, n), data)
    print(k, total, flush=True)


def guide_rows(pp):
    for n in range(0, len(pp), 2):
        fs = frames(pp[n : n + 2])
        a, b, g, s = map(texts, fs)
        assert a == b
        for i, (t, j, en) in enumerate(zip(a, g, s, strict=True)):
            yield dict(id=f"p{n + 1}.{i + 1}", text=t, gloss=j, source=en)


def guide_case(t, g):
    if re.match(r"Volume \d+\.", g):
        return g
    # A guide may join the explanation to an example with a space and
    # no punctuation after the final grammatical tag.
    j = gloss(g)
    if ": " in t and t.count(".") > g.count(". "):
        j = re.sub(r"(\.\)) ([a-z])", lambda m: m[1] + " " + m[2].upper(), j)
    return j


def review_frames(doc, original, revised, tag):
    st = doc["state"]
    pp = st["pages"]
    tp = st["typesetting"]
    lc.setup(st["features"], tp["profiles"], st["fontSources"])
    from tools.reference_case_metrics import Metrics

    measure = Metrics()
    cachefile = TMP / "measurements" / (tag + ".jsonl")
    cachefile.parent.mkdir(exist_ok=True, parents=True)
    known = {}
    prior = FIRST_RUN / "measurements" / cachefile.name
    if not cachefile.exists() and prior.is_file():
        for line in prior.read_text().splitlines():
            if line.endswith("]"):
                key, edits = json.loads(line)
                known[key] = edits
    if cachefile.exists():
        for line in cachefile.read_text().splitlines():
            if line:
                key, edits = json.loads(line)
                known[key] = edits
    cursor = 0
    fixes = []
    deltas = []
    c = Counter()
    with cachefile.open("a") as fh:
        for n in range(0, len(pp), 2):
            fs = frames(pp[n : n + 2])
            assert len(fs) == 4
            count = len(blocks(fs[0]))
            rows = revised[cursor : cursor + count]
            earlier = original[cursor : cursor + count]
            cursor += count
            for i, (a, b) in enumerate(zip(earlier, rows, strict=True)):
                assert a["source"] == b["source"] and a["id"] == b["id"]
                native = amendments(a["text"], b["text"])
                g = amendments(a["gloss"], b["gloss"])
                if native or g:
                    deltas.append([a["id"], n + 1, i, native, g])
                    c.update(
                        native=len(native),
                        gloss=len(g),
                        nativeRows=int(bool(native)),
                        glossRows=int(bool(g)),
                    )
            for col, (f, field) in enumerate(zip(fs, lc.FIELDS, strict=True)):
                prev = [u[field] for u in earlier]
                want = [u[field] for u in rows]
                assert texts(f) == prev, (tag, n, col, texts(f)[0][:90], prev[0][:90])
                if prev == want:
                    continue
                assert col < 3
                job = (n, col, f, tp["frames"].get(f["frameId"]), want)
                key = stamp(job)
                if key in known:
                    edits = known[key]
                else:
                    initial_tracking = [v["attributes"]["tracking"] for v in f["content"]["characters"]]
                    _, _, edits, issue = lc.fit(job, measure)
                    if issue:
                        # A punctuation glyph moving onto the first line can
                        # change ascent. Re-space only the later words.
                        for i, t in enumerate(f["content"]["characters"]):
                            t["attributes"]["tracking"] = initial_tracking[i]
                        for block, txt in zip(blocks(f), prev, strict=True):
                            offset = 0
                            for run in block["runs"]:
                                name = "sourceText" if "sourceText" in run else "text"
                                size = len(run[name])
                                run[name] = txt[offset : offset + size]
                                offset += size
                        _, _, edits, issue = lc.fit(
                            job, measure, protected_prefixes={j: 54 for j, _, _ in issue}
                        )
                        assert not issue, (tag, n, col, issue[:2])
                    print(json.dumps([key, edits]), file=fh)
                for i, t in edits.items():
                    i = int(i)
                    if i < 0:
                        f["content"]["paragraphs"][-i - 1]["after"] = t
                    else:
                        f["content"]["characters"][i]["attributes"]["tracking"] = t
                if edits:
                    fixes.append([n + 1 + col // 2, col, len(edits)])
                for block, txt in zip(blocks(f), want, strict=True):
                    replace_block(block, txt, col)
                assert texts(f) == want
                c["remeasuredFrames"] += 1
    assert cursor == len(original) == len(revised)
    lc.session.finish()
    c.update(rows=cursor, pages=len(pp), adjusted=len(fixes))
    return dict(counts=c, adjustments=fixes, changes=deltas)


def run_volume(job):
    k, n = job
    tag = f"{k}-{n:02}"
    root = BOOKS[k]
    rec = root / "Working" / ("guide.json" if not n else f"Publication/progressive-{n:02}.json")
    meta = load(base(rec))
    book = root / PL / (meta["file"] if not n else f"Volume {n:02}.vay")
    assert sha(base(book)) == meta["sha256"], book
    receipt = TMP / "proofs" / (tag + ".json.gz")
    key = sha(cache(k, n)) if n else sha(base(book))
    if receipt.is_file():
        done = load(receipt)
        if key == done["key"] and done["sha"] == sha(staged(book)):
            return tag, "verified"
    doc = unpack(load(base(book)))
    if n:
        original = load(cache(k, n, True))["rows"]
        rows = load(cache(k, n))["rows"]
        assert stamp(original) == meta["ledger"]
        meta["ledger"] = stamp(rows)
        meta["ledgerSha256"] = meta["ledger"]
    else:
        original = list(guide_rows(doc["state"]["pages"]))
        rows = [dict(r, gloss=guide_case(r["text"], r["gloss"])) for r in original]
        meta["reviewedColumnsSha256"] = stamp(rows)
    result = review_frames(doc, original, rows, tag)
    opening_preview(doc)
    store(doc, staged(book))
    meta.update(sha256=sha(staged(book)), capitalization=result["counts"])
    dump(staged(rec), meta)
    result.update(key=key, sha=meta["sha256"], paths=[pathkey(book), pathkey(rec)])
    dump(receipt, result)
    return tag, dict(result["counts"])


def batch(k, workers):
    import concurrent.futures as cf

    with ProcessPoolExecutor(max_workers=workers) as pool:
        jobs = [
            pool.submit(run_volume, (k, m))
            for m in range(len(load(BOOKS[k] / "Working/volumes.json")) + 1)
        ]
        bad = []
        for job in cf.as_completed(jobs):
            try:
                print(*job.result(), flush=True)
            except Exception as e:
                import traceback

                traceback.print_exc()
                bad.append(str(e)[:160])
        if bad:
            raise RuntimeError(bad[:3])


if __name__ == "__main__":
    if sys.argv[1] == "prepare":
        lexical()
        for key in BOOKS:
            prepare(key)
    else:
        batch(sys.argv[1], int(sys.argv[2]))
