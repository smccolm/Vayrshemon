"""Bind printed tokens to their lexical realizations before revising Bacon."""

from collections import defaultdict
from tools.bacon_working import Bacon, AUTHORED, LINES, clip, parse_records, save
from tools.bacon_literary import old, CACHE


def run():
    u, _ = old()
    byline = defaultdict(list)
    for x in u:
        byline[x["sourceLine"]].append(x)
    engine = Bacon()
    rows = defaultdict(list)
    for n, a, b, q, sents in parse_records():
        if n in AUTHORED:
            continue
        for sent in sents:
            keys = engine.translate(sent, n, q)
            for part in [sent] if q else clip(sent, LINES[n]):
                ids = engine.order(sent, keys, part, indices=True)
                for j in ids:
                    if not keys[j]:
                        continue
                    w, lemma, pos, tag, h, rel, left, right = sent[j]
                    for unit in byline[n]:
                        l, r = unit["sourceOffsets"]
                        if left >= l and left < r:
                            break
                    else:
                        if not w.isalpha():
                            continue
                        raise ValueError((n, w, left, right))
                    rec = dict(
                        word=w.lower(),
                        lemma=lemma.lower(),
                        pos=pos,
                        tag=tag,
                        rel=rel,
                        head=sent[h - 1][0].lower() if h else "",
                        index=j,
                        governor=h - 1,
                        section=a,
                        offset=left,
                        raw=LINES[n][left:right] if not q else w,
                        quote=q,
                    )
                    for token in keys[j].split():
                        rows[unit["id"][4:]].append(dict(rec, token=token))
    ok = {}
    for x in u:
        q = x["id"][4:]
        lst = rows[q]
        if lst and " ".join(v["token"] for v in lst) == x["analysis"]:
            ok[q] = lst
    save(CACHE / "token-alignment.json.gz", ok)
    print(len(ok), "matched", len(u) - len(ok) - sum(1 for x in u if x["sourceLine"] in AUTHORED), "other")


if __name__ == "__main__":
    run()
