"""Read and record individual decisions against the archived first edition."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from functools import lru_cache
from tools.riemann_source import BOOK, ROOT, SOURCE_SHA
from tools.riemann_editorial import REVIEWS

FIRST = ROOT / "Saves/Archive/Previous editions/Before Riemann passage review" / BOOK.name / "Working"


@lru_cache(1)
def baseline():
    with gzip.open(FIRST / "ledger.json.gz","rt",encoding="utf8") as f:
        ledger = json.load(f)
    if ledger["sourceSha256"] != SOURCE_SHA:
        raise ValueError("Unexpected reference edition")
    return ledger["units"]


def record(chapter, instructions, *, reference=None):
    section = {0:"Title",-1:"Contents"}.get(chapter, f"Chapter {chapter}")
    units = {u["id"][3:]:u for u in baseline() if u["chapter"] == section}
    results = {}
    path = REVIEWS / (f"{chapter:03}.jsonl" if chapter > 0 else section.lower()+".jsonl")
    if path.exists():
        results = {r["id"][3:]:r for r in map(json.loads,path.read_text("utf8").splitlines())}
    for line in instructions.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        ident, edits = line.split("|",1)
        u = units[ident]
        before = u["analysis"]
        def expand(text):
            return re.sub(r"(?<![a-z_])m\.([a-z_]+)",r"math_\1",text)
        if edits == "=":
            after = reference[ident]["analysis"] if reference else before
        elif edits.startswith("="):
            after = expand(edits[1:].strip())
        else:
            after = reference[ident]["analysis"] if reference else before
            for pair in edits.split(" ;; "):
                old,new = map(expand,pair.split(" => "))
                if old not in after:
                    raise ValueError((ident,old,after))
                after = after.replace(old,new)
        r = dict(id=u["id"],sourceSha256=sha256(u["source"].encode()).hexdigest(),originalAnalysis=before,
                 analysis=after,decision="retain" if after==before else "revise")
        results[ident] = r
    REVIEWS.mkdir(parents=True,exist_ok=True)
    stage=path.with_suffix(".tmp")
    stage.write_text("".join(json.dumps(results[i],ensure_ascii=False,separators=(",",":"))+"\n" for i in units if i in results),"utf8")
    stage.replace(path)
    print(f"{section}: {len(results)}/{len(units)} individually recorded, {sum(r['decision']=='revise' for r in results.values())} revised.")


def record_across(instructions):
    from collections import defaultdict
    from tools.riemann_source import WORK
    with gzip.open(WORK/"ledger.json.gz","rt",encoding="utf8") as stream:
        units={u["id"][3:]:u for u in json.load(stream)["units"]}
    by_chapter=defaultdict(list)
    for line in instructions.splitlines():
        if line.strip():
            section=units[line.split("|")[0]]["chapter"]
            n=int(section.split()[1]) if section.startswith("Chapter ") else {"Title":0,"Contents":-1}[section]
            by_chapter[n].append(line)
    for n,lines in by_chapter.items():
        record(n,"\n".join(lines),reference=units)


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("chapter",type=int); p.add_argument("--record",action="store_true")
    p.add_argument("--current",action="store_true")
    p.add_argument("--start",type=int,default=0);p.add_argument("--count",type=int,default=40)
    args=p.parse_args()
    if args.current:
        from tools.riemann_source import WORK
        with gzip.open(WORK/"ledger.json.gz","rt",encoding="utf8") as stream:
            base=json.load(stream)["units"]
    else:
        base=baseline()
    if args.record and args.chapter==0:
        record_across(sys.stdin.read())
    elif args.record:
        record(args.chapter,sys.stdin.read(),reference={u["id"][3:]:u for u in base} if args.current else None)
    else:
        chapter=[u for u in base if u["chapter"]==f"Chapter {args.chapter}"]
        print(f"Chapter {args.chapter}, {len(chapter)} units")
        for u in chapter[args.start:args.start+args.count]:
            print(u["id"][3:],u["source"],"\n ",u["analysis"].replace("math_","m."))

