"""Coordinate resumable local reading jobs and the final staged typesetting."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import os
from pathlib import Path
import subprocess
import sys
import time
from tools.galileo_review import CACHE,ROOT,database,digest,known,material,blind_input,comparison_input,literal
from tools.galileo_sense_review import evidence,lexical_input
from tools.galileo_distinctions import rows as distinctions
from tools.galileo_recast import for_editor


def call(module,*args,log=None):
    target=CACHE/(log or ("final-"+module.removeprefix("tools.galileo_")+".log"))
    print("Running",module,*args,flush=True)
    with target.open("a",encoding="utf8") as f:
        subprocess.run([sys.executable,"-X","utf8","-m",module,*args],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True)


def require(phase,expected,log,command):
    expected=set(expected)
    con=database()
    attempts=0
    last_missing=None
    last_progress=time.monotonic()
    while True:
        saved=known(con,phase)
        missing=len(expected-saved.keys())
        if not missing:break
        if missing!=last_missing:
            last_progress=time.monotonic()
            last_missing=missing
        f=CACHE/log
        tail=f.read_text("utf8",errors="replace").strip().splitlines()[-1] if f.exists() and f.stat().st_size else ""
        stalled=time.monotonic()-last_progress>(180 if not tail else 1800)
        if stalled or tail and any(x in tail for x in ("Error:","Exception:","Error(","exited with")):
            if attempts>=2:raise RuntimeError(f"{phase} failed twice; {missing} missing")
            attempts+=1
            call(*command,log=log)
            last_progress=time.monotonic()
        else:time.sleep(30)
    con.close()
    print("Completed",phase,len(expected),"distinct readings",flush=True)


def semantic():
    u,lex=material()
    bs=[digest(blind_input(v,lex)) for v in u]
    require("blind",bs,"blind-review.log",["tools.galileo_review","blind"])
    con=database()
    blind=known(con,"blind")
    comparisons={i:digest(comparison_input(u,i,lex,blind[bs[i]])) for i,v in enumerate(u) if not literal(v)}
    require("comparison",comparisons.values(),"passage-review.log",["tools.galileo_review","compare","--follow"])
    saved=known(con,"comparison")
    recasts=[digest(for_editor(u[i],lex,blind[bs[i]],saved[h]["reason"])) for i,h in comparisons.items() if saved[h]["action"]=="amend"]
    require("recast",recasts,"recast.log",["tools.galileo_recast","--follow"])
    con.close()


def senses():
    lex,by=evidence()
    entries={g:lexical_input(g,refs,lex) for g,refs in by.items()}
    require("senses",[digest(x) for x in entries.values()],"lexical-review.log",["tools.galileo_sense_review","groups"])
    con=database()
    offered=known(con,"senses")
    require("distinct_senses",(digest([v,a]) for v in entries.values() for a in offered[digest(v)]),
            "lexical-choices.log",["tools.galileo_sense_review","choices"])
    checked=known(con,"distinct_senses")
    expected=set()
    for g,v in entries.items():
        alts=[a for a in offered[digest(v)] if checked[digest([v,a])]]
        if alts:
            defs=[lex[g[0]]["meaning"]]+[a["definition"] for a in alts]
            expected.update(digest([ctxt,defs]) for _,_,ctxt in by[g])
    require("sense_choice",expected,"lexical-choices.log",["tools.galileo_sense_review","choices"])
    con.close()
    call("tools.galileo_register_choices")


def run():
    if not os.getenv("VAYRSHEMON_GALILEO_STAGE"):raise RuntimeError("A staging edition is required")
    with ThreadPoolExecutor(3) as jobs:
        tasks=[jobs.submit(semantic),jobs.submit(senses),
               jobs.submit(require,"authored_distinctions",[digest(d) for _,_,_,d in distinctions()],
                           "distinctions.log",["tools.galileo_distinctions"])]
        for job in tasks:job.result()
    call("tools.galileo_candidates")
    call("tools.galileo_adjudicate")
    call("tools.galileo_resolution")
    from tools.galileo_resolution import RESOLVED
    from tools.galileo_review import load
    remaining=[dict(id=k,**v) for k,v in load(RESOLVED)["readings"].items() if v["status"]!="accepted"]
    if remaining:
        from tools.galileo_working import save
        save(CACHE/"open-final-readings.json",remaining)
        raise RuntimeError(f"{len(remaining)} passages require further editorial decisions")
    from tools.galileo_source import WORK
    call("tools.galileo_release")
    call("tools.galileo_supplement",str(WORK/"Editorial review/Astronomical register"))
    call("tools.galileo_layout","--workers","12")
    call("tools.galileo_proof")
    call("tools.galileo_review_proof")
    call("tools.galileo_review_index")


if __name__=="__main__":run()
