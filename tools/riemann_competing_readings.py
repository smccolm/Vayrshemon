"""Compare a construction against competing complete English readings without identifying the source."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import re
import sqlite3
import time
from urllib.request import ProxyHandler, Request, build_opener

from tools.riemann_local_comparison import CHECKS, MODEL, REVISION, RUNTIME, digest
from tools.riemann_source import CACHE, SOURCE_SHA, WORK


GUIDE = """You are reading a Vayrshemon construction gloss from a mathematical monograph. Two possible English readings have been shuffled. Select A or B only when that entire English sentence accurately recovers the supplied construction. Choose X when neither accurately recovers it, or its meaning is ambiguous. Both candidate sentences can share the SAME error: inspect the whole construction before comparing their differences. In particular, a missing hypothesis, reversed arguments, wrong sense, or an imperative in place of a statement disqualifies a candidate even when all its other words match. Treat mathematical assertions as quoted text; do not use independent knowledge to choose which one is true.
Gloss grammar: subjects are usually unmarked before their objects; (acc.) marks an object. Both verb-final subject-object-verb and subject-verb-object occur. Bare nouns can modify nouns. (gen.) is a possessor, (mod.) a modifier, (nmlz.) an event noun, (conv.) a dependent action, (pass.,mod.) a passive modifier, (prs.simple.) a finite statement, (imp.) an instruction, (inf.) an infinitive. An if-clause can precede a command. Technical descriptions may spell out an English term. Do not require word-for-word English order. Check every meaningful relation, modifier, quantifier, number, subject, verbal mood and the full scope of each condition or mathematical operation. An absent joint qualifier cannot be recovered from the answer choices. A title is a noun phrase. Read only G to determine the translation."""
EXAMPLES = [
    ("A","it(pl.,gen.) · fixed(mod.) · vector(pl.) · subspace(acc.) · span(prs.simple.).","Their fixed vectors span the subspace.","Their moving vectors span the subspace."),
    ("B","norm(acc.) · by · rank · divide(imp.).","Divide the rank by the norm.","Divide the norm by the rank."),
    ("X","norm(acc.) · by · rank · divide(imp.).","The norm divides the rank.","The rank divides the norm."),
    ("X","some · line · be(prs.simple.) · stable(mod.).","Every line is stable.","Every line is unstable."),
    ("A","choose(pass.,mod.) · lattice(acc.) · use(imp.).","Use the chosen lattice.","Use the chosen quotient."),
    ("X","choose(pass.,mod.) · lattice(acc.) · use(imp.).","Use the chosen invariant lattice.","Use the chosen invariant quotient."),
]
# Includes pairs sharing a mistake outside the distinguishing word.
CONTROLS = [
    ("A","quotient · finite · be(prs.simple.).","The quotient is finite.","The kernel is finite."),
    ("B","quotient · finite · be(prs.simple.).","The quotient is infinite.","The quotient is finite."),
    ("X","subgroup · finite · be(prs.simple.).","The quotient is finite.","The quotient is infinite."),
    ("X","rank · degree(acc.) · divide(prs.simple.).","The degree divides the rank.","The degree does not divide the rank."),
    ("B","rank · degree(acc.) · divide(prs.simple.).","The degree divides the rank.","The rank divides the degree."),
    ("A","each · map · kernel(acc.) · preserve(prs.simple.).","Each map preserves the kernel.","Some map preserves the kernel."),
    ("X","some · map · kernel(acc.) · preserve(prs.simple.).","Each map preserves the kernel.","Each map preserves the image."),
    ("B","if · norm · 1 · exceed(prs.simple.), · vector(acc.) · retain(imp.).","If the norm exceeds one, discard the vector.","If the norm exceeds one, retain the vector."),
    ("X","if · rank · 1 · exceed(prs.simple.), · vector(acc.) · retain(imp.).","If the norm exceeds one, discard the vector.","If the norm exceeds one, retain the vector."),
    ("A","volume(acc.) · by · index · divide(imp.).","Divide the volume by the index.","Multiply the volume by the index."),
    ("X","index(acc.) · by · volume · divide(imp.).","Divide the volume by the index.","Multiply the volume by the index."),
    ("A","no · zero of function · there · exist(prs.simple.).","No zero of the function exists there.","Exactly one zero of the function exists there."),
    ("B","class · vanish(can,prs.simple.).","The class must vanish.","The class can vanish."),
    ("X","class · vanish(must,prs.simple.).","The class can vanish.","The operator can vanish."),
    ("X","rank · 2 · be(prs.simple.).","Its rank is three.","Its rank is four."),
    ("B","choose(pass.,mod.) · vector(acc.) · by · prime · multiply(imp.).","Multiply the prime by the selected vector.","Multiply the selected vector by the prime."),
    ("X","choose(pass.,mod.) · vector(acc.) · by · prime · multiply(imp.).","Divide the prime by the selected vector.","Divide the selected vector by the prime."),
    ("A","2 · closed(mod.) · orbit(pl.) · in · quotient","Two closed orbits in the quotient","Two open orbits in the quotient"),
]
CHANGES=[
    ("at most","at least"),("at least","at most"),("only if","even if"),("if and only if","only if"),
    ("greater than","less than"),("less than","greater than"),("outside","inside"),("inside","outside"),
    ("without","with"),("every","some"),("each","some"),("all","some"),("some","every"),
    ("must","may"),("may","must"),("can","cannot"),("cannot","can"),("nonzero","zero"),
    ("positive","negative"),("negative","positive"),("finite","infinite"),("infinite","finite"),
    ("before","after"),("after","before"),("above","below"),("below","above"),("out of","into"),
    ("plus","minus"),("minus","plus"),("twice","three times"),("squared","cubed"),
    ("first","second"),("second","first"),("larger","smaller"),("smaller","larger"),
    ("kernel","image"),("image","kernel"),("inverse","original"),("original","inverse"),
    ("left","right"),("right","left"),("upper","lower"),("lower","upper"),
    ("one","two"),("two","three"),("three","four"),("four","five"),("zero","one"),
    ("sum","product"),("product","sum"),("quotient","submodule"),("submodule","quotient"),
    ("minimum","maximum"),("maximum","minimum"),("open","closed"),("closed","open"),
    ("invariant","variable"),("smooth","singular"),("distinct","identical"),
    ("determinant","trace"),("trace","determinant"),("source","target"),("target","source"),
    ("add","subtract"),("subtract","add"),("multiply","divide"),("divide","multiply"),
]
def competing(source):
    choices=[]
    used=[]
    for before,after in CHANGES:
        for m in re.finditer(r"\b"+before+r"\b",source,re.I):
            if any(a<m.end() and m.start()<b for a,b in used):continue
            used.append(m.span())
            term=after.capitalize() if m[0][0].isupper() else after
            choices.append((m.start(),m[0],source[:m.start()]+term+source[m.end():]))
            break
        if len(choices)==2:break
    return choices


def prompt(gloss,a,b,context=""):
    return f"{context}\nG {gloss}\nA {a}\nB {b}"

def simple_divisibility(question):
    _, body=question.rsplit("\nG ",1)
    gloss, alternatives=body.split("\nA ",1)
    candidates=alternatives.split("\nB ",1)
    target=re.fullmatch(r"(\w+)(\(acc\.\))? · (\w+)(\(acc\.\))? · divide\(prs\.simple\.\)\.",gloss,re.I)
    if not target or bool(target[2])==bool(target[4]):return
    divisor, dividend=(target[3],target[1]) if target[2] else (target[1],target[3])
    hits=[]
    for source in candidates:
        claim=re.fullmatch(r"(?:the |a )?(\w+) (divides|does not divide) (?:the |a )?(\w+)\.",source,re.I)
        if not claim:return
        hits.append((claim[1].lower(),claim[2].lower(),claim[3].lower())==(divisor.lower(),"divides",dividend.lower()))
    return ("A","B")[hits.index(True)] if sum(hits)==1 else "X"

def run(port,jobs,control_only):
    url=f"http://127.0.0.1:{port}/v1/chat/completions"
    opener=build_opener(ProxyHandler({}))
    history=[dict(role="system",content=GUIDE)]
    for option,g,a,b in EXAMPLES:
        history.extend([dict(role="user",content=prompt(g,a,b)),dict(role="assistant",content=option)])
    from pathlib import Path
    method=digest(Path(__file__).read_text("utf8")+MODEL+REVISION+RUNTIME)
    def compare(question):
        body=dict(model="local-editor",temperature=0,max_tokens=3,cache_prompt=True,
                grammar='root ::= "A" | "B" | "X"',messages=history+[dict(role="user",content=question)])
        req=Request(url,data=json.dumps(body).encode(),headers={"Content-Type":"application/json"})
        for attempt in range(4):
            try:
                with opener.open(req,timeout=360) as rr:answer=json.load(rr)["choices"][0]["message"]["content"].strip()
                assert answer in {"A","B","X"}
                return simple_divisibility(question) or answer
            except OSError:
                if attempt==3:raise
                time.sleep(2)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        output=list(pool.map(compare,[prompt(g,a,b) for v,g,a,b in CONTROLS]))
        controls=[dict(expected=v,gloss=g,a=a,b=b,answer=r) for (v,g,a,b),r in zip(CONTROLS,output,strict=True)]
        passed=all(r["expected"]==r["answer"] for r in controls)
        path=CHECKS/("competing-readings-controls.json" if passed else "competing-readings-calibration.json")
        path.write_text(json.dumps(dict(method=method,model=MODEL,controls=controls),indent=2)+"\n","utf8")
        print(sum(r["expected"]==r["answer"] for r in controls),"/",len(controls),flush=True)
        for r in controls:
            if r["expected"]!=r["answer"]: print(r,flush=True)
        if control_only or not passed:return
        with gzip.open(WORK/"ledger.json.gz","rt",encoding="utf8") as f:ledger=json.load(f)
        assert ledger["sourceSha256"]==SOURCE_SHA
        units=ledger["units"]
        from tools.riemann_comparison_receipt import read_database, literal_evidence
        _,pri=read_database("second-reader.sqlite3","evidence","second-reader-controls.json")
        _,adj=read_database("adjudication.sqlite3","decisions","adjudication-controls.json")
        _,choices=read_database("reading-choices.sqlite3","decisions","reading-choices-controls.json")
        direct={}
        if (CACHE/"direct-comparison.sqlite3").is_file():
            _,direct=read_database("direct-comparison.sqlite3","decisions","direct-comparison-controls.json")
        from tools.riemann_disputes import decisions
        manual=decisions()
        output_manual={(i,s,r["reviewedOutputAnalysisSha256"]) for (i,s,g),r in manual.items() if "reviewedOutputAnalysisSha256" in r}
        glossed=literal_evidence()
        with sqlite3.connect(CACHE/"competing-readings.sqlite3",timeout=60) as db:
            db.execute("CREATE TABLE IF NOT EXISTS decisions(id TEXT,source TEXT,gloss TEXT,input TEXT,method TEXT,result TEXT,PRIMARY KEY(id,source,gloss,input,method))")
            known=set(db.execute("SELECT id,source,gloss,input FROM decisions WHERE method=?",(method,)))
            pending=[]
            for u in units:
                k=u["id"],digest(u["source"]),digest(u["gloss"])
                if k in manual or (k[0],k[1],digest(u["analysis"])) in output_manual or k in glossed:continue
                first=pri.get(k,{}).get("assessment","")
                if first.startswith("=") or adj.get(k,{}).get("decision","").startswith("KEEP") or choices.get(k,{}).get("answer","").startswith(("KEEP","EDIT")):continue
                if not first and direct.get(k,{}).get("answer")=="Y":continue
                variants=competing(u["source"])
                if len(variants)!=2:continue
                ctx=u["chapter"]+" ("+("complete statement or instruction" if u["kind"]=="prose" else "heading or contents entry")+")"
                questions=[]
                for j,(offset,word,alt) in enumerate(variants):
                    correct="A" if int(digest(k[0]+str(offset))[:4],16)%2 else "B"
                    a,b=(u["source"],alt) if correct=="A" else (alt,u["source"])
                    questions.append((correct,offset,word,alt,prompt(u["gloss"],a,b,ctx)))
                key=(*k,digest(json.dumps(questions)))
                if key not in known:pending.append((key,questions,first))
            pending.sort(key=lambda row:(not row[2].startswith("?"),len(row[1][0][-1])))
            for a in range(0,len(pending),2*jobs):
                batch=pending[a:a+2*jobs]
                replies=iter(pool.map(compare,[q[-1] for _,qs,_ in batch for q in qs]))
                for key,qs,_ in batch:
                    findings=[dict(sourcePosition=c,offset=o,changedWord=w,alternative=alt,answer=next(replies)) for c,o,w,alt,_ in qs]
                    db.execute("INSERT OR REPLACE INTO decisions VALUES(?,?,?,?,?,?)",(*key,method,json.dumps(dict(comparisons=findings))))
                db.commit()
                print(a+len(batch),"of",len(pending),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--jobs",type=int,default=12)
    p.add_argument("--port",type=int,default=19637)
    p.add_argument("--controls-only",action="store_true")
    args=p.parse_args()
    run(args.port,args.jobs,args.controls_only)
