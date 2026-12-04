"""Send direct comparison objections to the existing calibrated contextual reader.

The contextual reader requires the source, construction gloss, neighbouring
passages and glossary. A blind English reconstruction is optional at this
stage. Preserve the direct reader's exact N/U answer as the trigger and
retain the contextual reader's own, independently computed prompt digest.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import re
import sqlite3
from threading import Event

from tools import riemann_adjudicate as reader
from tools.riemann_comparison_receipt import literal_evidence, read_database
from tools.riemann_disputes import decisions
from tools.riemann_local_comparison import CHECKS, digest
from tools.riemann_source import CACHE, SOURCE_SHA, WORK


def fill(directory, first_comparison):
    with gzip.open(WORK/"ledger.json.gz","rt",encoding="utf8") as stream:
        ledger=json.load(stream)
    assert ledger["sourceSha256"]==SOURCE_SHA
    _,direct=read_database("direct-comparison.sqlite3","decisions","direct-comparison-controls.json")
    _,context=read_database("adjudication.sqlite3","decisions","adjudication-controls.json")
    _,blind=read_database("second-reader.sqlite3","evidence","second-reader-controls.json")
    literal=literal_evidence()
    manual=decisions()
    examined={(i,s,r["reviewedOutputAnalysisSha256"]) for (i,s,g),r in manual.items()
              if "reviewedOutputAnalysisSha256" in r}
    pending=[]
    for u in ledger["units"]:
        key=u["id"],digest(u["source"]),digest(u["gloss"])
        answer=direct.get(key,{}).get("answer")
        if key in context or key in literal or key in manual:continue
        if (key[0],key[1],digest(u["analysis"])) in examined or key in blind:continue
        if first_comparison:
            if key in direct:continue
            record=dict(assessment="Requested initial source comparison",trigger="current revision")
        else:
            if answer not in ("N","U"):continue
            record=dict(assessment=answer,trigger="direct comparison",directInputSha256=direct[key]["inputSha256"])
        pending.append((len(u["source"]),*key,json.dumps(record)))
    with sqlite3.connect(directory/"second-reader.sqlite3") as db:
        db.execute("CREATE TABLE IF NOT EXISTS evidence(id TEXT,source TEXT,gloss TEXT,result TEXT,UNIQUE(id,source,gloss))")
        db.executemany("INSERT OR IGNORE INTO evidence VALUES(?,?,?,?)",
                       [item[1:] for item in sorted(pending,reverse=True)])
    print(len(pending),"passages eligible for contextual review",flush=True)


def copy_decisions(directory,method,after):
    control=directory/"adjudication-controls.json"
    result=directory/"adjudication.sqlite3"
    if not control.is_file() or not result.is_file():return after
    checked=json.loads(control.read_bytes())
    assert checked["method"]==method and all(c["matched"] for c in checked["results"])
    with sqlite3.connect(result,timeout=45) as staged:
        rows=staged.execute("SELECT rowid,id,source,gloss,method,input,result FROM decisions WHERE rowid>? AND method=? ORDER BY rowid",
                            (after,method)).fetchall()
    if rows:
        with sqlite3.connect(CACHE/"adjudication.sqlite3",timeout=60) as master:
            master.executemany("INSERT OR IGNORE INTO decisions(id,source,gloss,method,input,result) VALUES(?,?,?,?,?,?)",
                               [r[1:] for r in rows])
        after=rows[-1][0]
    return after


def recover_missed(directory,snapshot,include_new=False):
    """Rejoin complete primary judgments bypassed while the edition was revised."""
    log=(CACHE/"adjudication-current.log").read_text("utf8")
    committed=int(re.findall(r"reader row (\d+)",log)[-1])-96
    method=json.loads((CHECKS/"second-reader-controls.json").read_bytes())["method"]
    with gzip.open(CACHE/(snapshot+".jsonl.gz"),"rt",encoding="utf8") as f:
        unresolved={(r["id"],r["sourceSha256"],r["glossSha256"]) for r in map(json.loads,f)
                    if r["disposition"]=="awaiting contextual reading"}
    with sqlite3.connect(CACHE/"second-reader.sqlite3",timeout=60) as db:
        row_limit=db.execute("SELECT max(rowid) FROM evidence").fetchone()[0] if include_new else committed
        rows=[(i,s,g,result) for i,s,g,result in db.execute(
            "SELECT id,source,gloss,result FROM evidence WHERE rowid<=? AND method=?",(row_limit,method))
            if (i,s,g) in unresolved and not json.loads(result)["assessment"].startswith("=")]
    with sqlite3.connect(directory/"second-reader.sqlite3",timeout=60) as dst:
        dst.executemany("INSERT OR IGNORE INTO evidence VALUES(?,?,?,?)",rows)
    print(len(rows),"pending source comparisons recovered through primary row",row_limit,flush=True)


def run(jobs,port,limit,first_comparison,recover=None,include_new=False):
    directory=CACHE/("context-first-comparison" if first_comparison else "context-from-direct")
    directory.mkdir(exist_ok=True)
    fill(directory,first_comparison)
    if recover:recover_missed(directory,recover,include_new)
    method=json.loads((CHECKS/"adjudication-controls.json").read_bytes())["method"]
    reader.CACHE=directory
    reader.CHECKS=directory
    finished=Event()
    with ThreadPoolExecutor(max_workers=1) as pool:
        work=pool.submit(reader.run,jobs,port,False,limit,False)
        work.add_done_callback(lambda _:finished.set())
        after=0
        while not finished.wait(20):
            try:
                after=copy_decisions(directory,method,after)
            except sqlite3.OperationalError as exc:
                if "locked" not in str(exc).lower():raise
        work.result()
        # The edition verifier can consume the calibrated staging database
        # directly while another reader holds the shared writer lock.
        try:
            after=copy_decisions(directory,method,after)
        except sqlite3.OperationalError as exc:
            if "locked" not in str(exc).lower():raise
    print("Published contextual decisions through row",after,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--jobs",type=int,default=8)
    parser.add_argument("--port",type=int,default=19637)
    parser.add_argument("--limit",type=int)
    parser.add_argument("--first-comparison",action="store_true")
    parser.add_argument("--recover-missed",metavar="COMPARISON_SNAPSHOT")
    parser.add_argument("--include-new",action="store_true")
    options=parser.parse_args()
    run(options.jobs,options.port,options.limit,options.first_comparison,options.recover_missed,options.include_new)
