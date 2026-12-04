"""Record source-editor decisions on disputed glosses with exact reading provenance."""
from collections import Counter
import gzip
import json
import re
import sqlite3
from hashlib import sha256

from tools.riemann_source import CACHE, WORK

FOLDER=WORK/"Editorial review"/"Disputed readings"
def digest(value):
    return sha256(value.encode("utf8")).hexdigest()


def units():
    with gzip.open(WORK/"ledger.json.gz","rt",encoding="utf8") as f:
        return {u["id"]:u for u in json.load(f)["units"]}


def decisions():
    out={}
    for p in FOLDER.glob("*.jsonl"):
        for r in map(json.loads,p.read_text("utf8").splitlines()):
            out[r["id"],r["sourceSha256"],r["initialGlossSha256"]]=r
    return out


def pending(snapshot,limit=120):
    ledger=units()
    previous=decisions()
    literal_path=WORK/"Editorial review"/"Checks"/"literal-comparisons.jsonl.gz"
    with gzip.open(literal_path,"rt",encoding="utf8") as f:
        literal={(r["id"],r["sourceSha256"],r["glossSha256"]) for r in map(json.loads,f)}
    chosen=[]
    with sqlite3.connect(CACHE/"adjudication.sqlite3") as db:
        for uid,s,g,raw in db.execute("SELECT id,source,gloss,result FROM decisions ORDER BY rowid"):
            u=ledger[uid]
            if (uid,s,g) in previous or (uid,s,g) in literal or digest(u["source"])!=s or digest(u["gloss"])!=g:continue
            obj=json.loads(raw)
            if obj["decision"].startswith("KEEP"):continue
            chosen.append(dict(id=uid,sourceSha256=s,initialGlossSha256=g,source=u["source"],analysis=u["analysis"],
                               assessment=obj["decision"]))
            if len(chosen)>=limit:break
    (CACHE/(snapshot+".json")).write_text(json.dumps(chosen,ensure_ascii=False),"utf8")
    return chosen


def store(snapshot,assignments,*,reviewed_outputs=None):
    queued=json.loads((CACHE/(snapshot+".json")).read_bytes())
    seen=decisions()
    groups={}
    for line in assignments.splitlines():
        if not line.strip():continue
        selection,decision,note=line.split("|",2)
        if decision not in ("retain","revise"):raise ValueError(decision)
        for index in map(int,re.split(r"[, ]+",selection.strip())):
            row=queued[index]
            uid=row["id"]
            key=(uid,row["sourceSha256"],row["initialGlossSha256"])
            result=dict(id=uid,sourceSha256=key[1],initialGlossSha256=key[2],
                        source=row["source"],examinedAnalysis=row["analysis"],
                        objection=row["assessment"],decision=decision,reason=note)
            if reviewed_outputs is not None:
                result["reviewedOutputAnalysisSha256"]=digest(reviewed_outputs[uid])
            if key in seen and result!=seen[key]:raise ValueError(key)
            filename=uid.split(".")[1][:2]+".jsonl"
            if filename not in groups:groups[filename]={}
            groups[filename][key]=result
    FOLDER.mkdir(parents=True,exist_ok=True)
    for name,rows in groups.items():
        path=FOLDER/name
        existing={k:r for k,r in seen.items() if k[0].split(".")[1][:2]+".jsonl"==name}
        existing.update(rows)
        stage=path.with_suffix(".tmp")
        stage.write_text("".join(json.dumps(existing[k],ensure_ascii=False,separators=(",",":"))+"\n"
                                for k in sorted(existing)),"utf8")
        stage.replace(path)
    print(Counter(r["decision"] for r in decisions().values()))
