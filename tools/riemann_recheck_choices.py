"""Revisit objections whose blind reconstruction arrived after the first reading."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import sqlite3
from threading import Event

from tools import riemann_reading_choices as reviewer
from tools.riemann_comparison_receipt import literal_evidence, read_database
from tools.riemann_disputes import decisions
from tools.riemann_local_comparison import CHECKS, digest
from tools.riemann_source import CACHE, SOURCE_SHA, WORK


def fill(directory,units):
    primary_method,first=read_database("second-reader.sqlite3","evidence","second-reader-controls.json")
    _,finished=read_database("reading-choices.sqlite3","decisions","reading-choices-controls.json")
    ctx=json.loads((CHECKS/"adjudication-controls.json").read_bytes())
    method=ctx["method"]
    assert all(c["matched"] for c in ctx["results"])
    literal=literal_evidence();manual=decisions()
    revised={(i,s,r["reviewedOutputAnalysisSha256"]) for (i,s,_),r in manual.items() if "reviewedOutputAnalysisSha256" in r}
    with sqlite3.connect(CACHE/"adjudication.sqlite3",timeout=60) as db:
        master={tuple(v[1:4]):(v[0],v[4]) for v in db.execute("SELECT rowid,id,source,gloss,result FROM decisions WHERE method=? ORDER BY rowid",(method,))}
    last=max((n for k,(n,_) in master.items() if k in finished),default=0)
    all_rows={k:v for k,(_,v) in master.items()}
    for name in ("context-first-comparison","context-from-direct"):
        folder=CACHE/name;controls=json.loads((folder/"adjudication-controls.json").read_bytes())
        assert controls["method"]==method and all(c["matched"] for c in controls["results"])
        with sqlite3.connect(folder/"adjudication.sqlite3",timeout=60) as db:
            all_rows.update({(i,s,g):value for i,s,g,value in db.execute("SELECT id,source,gloss,result FROM decisions WHERE method=?",(method,))})
    with sqlite3.connect(directory/"adjudication.sqlite3",timeout=60) as a,sqlite3.connect(directory/"second-reader.sqlite3",timeout=60) as b:
        a.execute("CREATE TABLE IF NOT EXISTS decisions(id TEXT,source TEXT,gloss TEXT,result TEXT,UNIQUE(id,source,gloss))")
        b.execute("CREATE TABLE IF NOT EXISTS evidence(id TEXT,source TEXT,gloss TEXT,result TEXT,UNIQUE(id,source,gloss))")
        existing=set(a.execute("SELECT id,source,gloss FROM decisions"))
        affected=[]
        for key,raw in all_rows.items():
            if key in existing or key in finished or key in manual or key in literal or key not in first:continue
            if key in master and master[key][0]>last-24:continue
            u=units.get(key)
            if not u or (key[0],key[1],digest(u["analysis"])) in revised:continue
            if not json.loads(raw)["decision"].startswith(("FIX","OPEN")):continue
            affected.append((key,raw,json.dumps(first[key],ensure_ascii=False)))
        # Only complete pairs enter the queue, so an earlier skipped record can
        # always be recovered on a later pass. The auditor checks the same S/G.
        b.executemany("INSERT OR IGNORE INTO evidence VALUES(?,?,?,?)",[(*k,r) for k,_,r in affected])
        b.commit()
        a.executemany("INSERT OR IGNORE INTO decisions VALUES(?,?,?,?)",[(*k,r) for k,r,_ in affected])
    print(len(affected),"new paired objections;",len(existing)+len(affected),"queued",flush=True)


def run(jobs,port):
    directory=CACHE/"recovered-reading-choices";directory.mkdir(exist_ok=True)
    with gzip.open(WORK/"ledger.json.gz","rt",encoding="utf8") as f:ledger=json.load(f)
    assert ledger["sourceSha256"]==SOURCE_SHA
    units={(u["id"],digest(u["source"]),digest(u["gloss"])):u for u in ledger["units"]}
    fill(directory,units)
    reviewer.CACHE=directory;reviewer.CHECKS=directory
    stopped=Event()
    with ThreadPoolExecutor(max_workers=1) as pool:
        job=pool.submit(reviewer.run,jobs,port,True,None,False)
        job.add_done_callback(lambda _:stopped.set())
        while not stopped.wait(75):fill(directory,units)
        job.result()


def read_tail(snapshot,jobs,port,limit):
    """Read the newest complete objections while the earlier ones are under review."""
    directory=CACHE/"current-reading-choices";directory.mkdir(exist_ok=True)
    with gzip.open(CACHE/(snapshot+".jsonl.gz"),"rt",encoding="utf8") as f:
        required={(r["id"],r["sourceSha256"],r["glossSha256"]) for r in map(json.loads,f)
                  if r["disposition"]=="awaiting independent reading check"}
    _,blind=read_database("second-reader.sqlite3","evidence","second-reader-controls.json")
    mode,finished=read_database("reading-choices.sqlite3","decisions","reading-choices-controls.json")
    context_mode,context=read_database("adjudication.sqlite3","decisions","adjudication-controls.json")
    for name in ("context-first-comparison","context-from-direct"):
        folder=CACHE/name
        if not (folder/"adjudication.sqlite3").is_file():continue
        calibration=json.loads((folder/"adjudication-controls.json").read_bytes())
        assert calibration["method"]==context_mode and all(c["matched"] for c in calibration["results"])
        with sqlite3.connect(folder/"adjudication.sqlite3",timeout=60) as db:
            for i,s,g,value in db.execute("SELECT id,source,gloss,result FROM decisions WHERE method=?",(context_mode,)):
                context[i,s,g]=json.loads(value)
    for name in ("recovered-reading-choices","current-reading-choices"):
        database=CACHE/name/"reading-choices.sqlite3"
        if not database.is_file():continue
        with sqlite3.connect(database,timeout=60) as peer:
            required.difference_update(peer.execute("SELECT id,source,gloss FROM decisions WHERE method=?",(mode,)))
    required.difference_update(finished)
    pairs=[(k,value) for k,value in reversed(context.items()) if k in required and k in blind
           and value["decision"].startswith(("FIX","OPEN"))][:limit]
    with sqlite3.connect(directory/"adjudication.sqlite3",timeout=60) as a,sqlite3.connect(directory/"second-reader.sqlite3",timeout=60) as b:
        a.execute("CREATE TABLE IF NOT EXISTS decisions(id TEXT,source TEXT,gloss TEXT,result TEXT,UNIQUE(id,source,gloss))")
        b.execute("CREATE TABLE IF NOT EXISTS evidence(id TEXT,source TEXT,gloss TEXT,result TEXT,UNIQUE(id,source,gloss))")
        b.executemany("INSERT OR IGNORE INTO evidence VALUES(?,?,?,?)",[(*k,json.dumps(blind[k],ensure_ascii=False)) for k,_ in pairs])
        b.commit()
        a.executemany("INSERT OR IGNORE INTO decisions VALUES(?,?,?,?)",[(*k,json.dumps(v,ensure_ascii=False)) for k,v in pairs])
    print(len(pairs),"current source, gloss, objection and blind-reconstruction pairs",flush=True)
    reviewer.CACHE=directory;reviewer.CHECKS=directory
    reviewer.run(jobs,port,False,None,False)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--jobs",type=int,default=10);p.add_argument("--port",type=int,default=19637)
    p.add_argument("--tail-snapshot");p.add_argument("--limit",type=int,default=1400)
    args=p.parse_args()
    if args.tail_snapshot:read_tail(args.tail_snapshot,args.jobs,args.port,args.limit)
    else:run(args.jobs,args.port)
