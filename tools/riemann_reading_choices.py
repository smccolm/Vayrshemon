"""Test disputed readings against a second, source-blind reconstruction.

The editor sees a fresh rendering reconstructed from the construction gloss,
the source and the actual inflections. It can propose corrections but cannot
edit a manuscript. Every proposal is keyed to the precise comparison inputs.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import re
import sqlite3
import time
from urllib.request import ProxyHandler, Request, build_opener

from tools.riemann_local_comparison import CHECKS, MODEL, REVISION, RUNTIME, digest
from tools.riemann_source import CACHE, WORK
from tools.riemann_adjudicate import exact_relation


INSTRUCTIONS = """Read an interlinear mathematical translation in context. State the single most important concrete change the target needs, or KEEP if the supplied wording is already expressed. You have two independent witnesses: the translation's construction G and its blind English reconstruction R. G governs. The backtranslator can get R wrong even if G is correct. S is the supplied wording. Never edit S or correct its mathematics. The mathematician's terms have the supplied definitions. A terse interlinear construction can faithfully express a fluent source. Use the source kind (title or sentence).
Grammar: The target has no articles. A noun can modify another noun. A verb can follow its object. The subject normally comes before the object, including with unmarked objects. (acc.) explicitly marks an object; (gen.) a possessor; (mod.) a modifier; (pass.,mod.) a passive modifier; (nmlz.) an action noun; (conv.) a dependent action; (prs.simple.) a finite statement, (imp.) a command. An unmarked noun compound can be the predicate of be. An identificational title or action heading needs no finite verb. An initial if, because, or to-phrase can precede a command. Check the content of the whole passage, the participant roles, voice, condition, logical scope and operator arguments.
If G really needs a change, give EDIT followed by a short exact word or phrase copied from G, then ->, then its necessary replacement, then the reason. Otherwise give KEEP followed by the mathematical proposition or instruction expressed by G. Do not request changes to English style. Use fewer than 36 words."""

DEMOS = [
    ("sentence","The extension splits the torus.","extension · torus(acc.) · split(prs.simple.).","The extension splits the torus.","KEEP The extension is the agent and the torus its object."),
    ("sentence","The extension splits the torus.","extension(acc.) · torus · split(prs.simple.).","The torus splits the extension.","EDIT extension(acc.) · torus -> extension · torus(acc.). The accusative reverses the participants."),
    ("heading","Computing the degree after reduction","compute(nmlz.) · degree(acc.) · after · reduction","Compute the degree after reduction.","KEEP The heading names the computation of the degree after reduction."),
    ("sentence","Apply the inverse to the vector.","inverse · to · vector · apply(prs.simple.).","It applies the inverse to the vector.","EDIT apply(prs.simple.) -> apply(imp.). The source directs the reader to apply it."),
    ("sentence","This gives the fixed line.","this · fix(pass.,mod.) · line · give(prs.simple.).","This gives the fixed line.","KEEP This supplies the line that is fixed."),
    ("sentence","This gives the fixed line.","this · fix(pst.) · line · give(prs.simple.).","This fixed the line and gives it.","EDIT fix(pst.) -> fix(pass.,mod.). The source describes the line being supplied."),
]
CONTROLS = [
    ("KEEP","heading","Bounding the norm","bound(nmlz.) · norm(acc.)","Bound the norm."),
    ("KEEP","sentence","Choose a shortest vector.","most · short(mod.) · vector · choose(imp.).","Choose a shortest vector."),
    ("EDIT","sentence","Choose a shortest vector.","most · long(mod.) · vector · choose(imp.).","Choose a longest vector."),
    ("KEEP","sentence","Two further factors remain.","2 · further(mod.) · factor(pl.) · remain(prs.simple.).","Two further factors remain."),
    ("EDIT","sentence","Two further factors remain.","3 · further(mod.) · factor(pl.) · remain(prs.simple.).","Three further factors remain."),
    ("KEEP","sentence","The class can vanish.","class · vanish(can,prs.simple.).","The class can vanish."),
    ("EDIT","sentence","The class can vanish.","class · vanish(must,prs.simple.).","The class must vanish."),
    ("KEEP","sentence","The ratios agree only if the indices coincide.","ratio(pl.) · agree(prs.simple.) · only if · index(pl.) · coincide(prs.simple.).","The ratios agree only if the indices coincide."),
    ("EDIT","sentence","The ratios agree only if the indices coincide.","ratio(pl.) · agree(prs.simple.) · if · index(pl.) · coincide(prs.simple.).","The ratios agree if the indices coincide."),
    ("EDIT","sentence","The rank divides the degree.","rank(acc.) · degree · divide(prs.simple.).","The degree divides the rank."),
    ("KEEP","sentence","The rank divides the degree.","rank · degree(acc.) · divide(prs.simple.).","The degree divides the rank."),
    ("EDIT","sentence","The upper bound is strict.","upper(mod.) · bound · weak(mod.) · be(prs.simple.).","The upper bound is weak."),
]


def message(kind, original, gloss, independent, context=""):
    return f"{kind}\nS {original}\nG {gloss}\nR {independent}" + ("\nContext " + context if context else "")


def checked_answer(source,gloss,answer):
    direct=exact_relation(source,gloss)
    if direct:
        return direct.replace("FIX.","EDIT",1) if direct.startswith("FIX.") else direct
    claim=re.fullmatch(r"(?:the |a )?(\w+) divides (?:the |a )?(\w+)\.",source.lower())
    frame=re.fullmatch(r"(\w+)(\(acc\.\))? · (\w+)(\(acc\.\))? · divide\(prs\.simple\.\)\.",gloss.lower())
    if claim and frame and bool(frame[2])!=bool(frame[4]) and frame[1]!=frame[3]:
        agent,patient=(frame[3],frame[1]) if frame[2] else (frame[1],frame[3])
        if (agent,patient)==claim.groups():
            return f"KEEP The unmarked {agent} divides the accusative {patient}."
        if (patient,agent)==claim.groups():
            return f"EDIT {patient}(acc.) -> {patient}. The source gives {patient} as divisor and {agent} as dividend. Put the accusative on {agent}."
    return answer


def run(jobs,port,follow,limit,controls_only):
    opener=build_opener(ProxyHandler({}))
    endpoint=f"http://127.0.0.1:{port}/v1/chat/completions"
    method=digest(Path(__file__).read_text("utf8")+MODEL+REVISION+RUNTIME)
    history=[{"role":"system","content":INSTRUCTIONS}]
    for kind,original,gloss,back,answer in DEMOS:
        history.extend([{"role":"user","content":message(kind,original,gloss,back)},
                        {"role":"assistant","content":answer}])
    def read(prompt):
        body=dict(model="local-editor",messages=history+[dict(role="user",content=prompt)],
                  temperature=0,max_tokens=90,cache_prompt=True)
        request=Request(endpoint,data=json.dumps(body).encode(),headers={"Content-Type":"application/json"})
        for attempt in range(4):
            try:
                with opener.open(request,timeout=300) as reply:result=json.load(reply)
                return " ".join(result["choices"][0]["message"]["content"].split())
            except OSError:
                if attempt==3:raise
                time.sleep(2)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        controls=[]
        for (v,kind,e,g,b),answer in zip(CONTROLS,pool.map(read,[message(*x[1:]) for x in CONTROLS]),strict=True):
            verdict=checked_answer(e,g,answer)
            controls.append(dict(expected=v,source=e,gloss=g,independent=b,raw=answer,answer=verdict,matched=verdict.startswith(v)))
        (CHECKS/"reading-choices-controls.json").write_text(json.dumps(dict(model=MODEL,method=method,controls=controls),ensure_ascii=False,indent=1)+"\n","utf8")
        print("Controls",sum(x["matched"] for x in controls),"/",len(controls),flush=True)
        for x in controls:
            if not x["matched"]:print(x,flush=True)
        if controls_only or not all(x["matched"] for x in controls):return
        with gzip.open(WORK/"ledger.json.gz","rt",encoding="utf8") as f:units=json.load(f)["units"]
        ids={u["id"]:i for i,u in enumerate(units)}
        with sqlite3.connect(CACHE/"adjudication.sqlite3",timeout=60) as adj, sqlite3.connect(CACHE/"second-reader.sqlite3",timeout=60) as first, sqlite3.connect(CACHE/"reading-choices.sqlite3",timeout=60) as output:
            output.execute("CREATE TABLE IF NOT EXISTS decisions (id TEXT,source TEXT,gloss TEXT,input TEXT,method TEXT,result TEXT,PRIMARY KEY(id,source,gloss,input,method))")
            known=set(output.execute("SELECT id,source,gloss,input FROM decisions WHERE method=?",(method,)))
            offset=0
            while True:
                batch=[]
                for row,uid,s,g,raw in adj.execute("SELECT rowid,id,source,gloss,result FROM decisions WHERE rowid>? ORDER BY rowid",(offset,)):
                    offset=row
                    if json.loads(raw)["decision"].startswith("KEEP"):continue
                    i=ids[uid];u=units[i]
                    if (digest(u["source"]),digest(u["gloss"]))!=(s,g):continue
                    item=first.execute("SELECT result FROM evidence WHERE id=? AND source=? AND gloss=? ORDER BY rowid DESC LIMIT 1",(uid,s,g)).fetchone()
                    if not item:continue
                    back=json.loads(item[0])["independentEnglish"]
                    around=[v["source"] for v in units[max(i-1,0):i+2] if v["id"]!=uid and v["chapter"]==u["chapter"]]
                    prompt=message("sentence" if u["kind"]=="prose" else "heading",u["source"],u["gloss"],back," / ".join(around)[:500])
                    key=(uid,s,g,digest(prompt))
                    if key not in known:batch.append((key,prompt))
                    if len(batch)>=min(jobs*3,limit if limit is not None else jobs*3):break
                if batch:
                    for (key,_),answer in zip(batch,pool.map(read,[b[1] for b in batch]),strict=True):
                        u=units[ids[key[0]]]
                        result=json.dumps(dict(raw=answer,answer=checked_answer(u["source"],u["gloss"],answer)),ensure_ascii=False)
                        output.execute("INSERT OR REPLACE INTO decisions VALUES(?,?,?,?,?,?)",(*key,method,result))
                        known.add(key)
                    output.commit()
                    print(len(known),"compared; secondary row",offset,flush=True)
                    if limit is not None:
                        limit-=len(batch)
                        if limit<=0:break
                elif follow:time.sleep(20)
                else:break


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--jobs",type=int,default=8)
    p.add_argument("--port",type=int,default=19637)
    p.add_argument("--follow",action="store_true")
    p.add_argument("--limit",type=int)
    p.add_argument("--controls-only",action="store_true")
    opts=p.parse_args()
    run(opts.jobs,opts.port,opts.follow,opts.limit,opts.controls_only)
