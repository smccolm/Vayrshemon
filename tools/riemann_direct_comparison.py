"""Check source propositions directly against the construction on passages still pending.

This is a direct comparison. A result does not constitute a blind reconstruction
and is recorded independently of the backtranslation and its later adjudication.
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
from tools.riemann_source import CACHE, SOURCE_SHA, WORK


GUIDE = """Compare the claim or instruction S to the actual interlinear translation G in a mathematical monograph. Answer one letter Y, N, or U. Y only if G expresses the complete meaning of S. N if a concrete difference survives the grammar below. U if a necessary relation is ambiguous. Never repair the author's mathematics. Check actor, patient, head noun, direction, operands and denominator, numeric value, exponents, scope, polarity, tense, modality, and which clauses are instructions. Nearby information can supply a referent, but cannot repair wrong inflection or substitute an absent proposition.
The target normally puts its verb LAST after subject and complements. Articles have no counterparts. Bare nouns can modify nouns. it(gen.)=its, it(pl.,gen.)=their, pass.,mod.=past participial adjective, acc.=object, conv.=dependent verbal clause, nmlz.=action noun. A statement needs a finite inflection (prs.simple., fut., pst., etc). imp. is an instruction. Subordinate clauses may carry their own final predicates. Titles and section names can be noun phrases. If S says 'Their ranks determine the polynomial' and G says 'it(pl.,gen.) · rank(pl.) · polynomial(acc.) · determine(prs.simple.)', Y. If G says determine(imp.), N. Do not judge English fluency. Reject a mathematical noun misread as an action, a conclusion misread as a command, or a term replaced by a different homonym. A construction gloss can spell out a technical sense more precisely than S. Explicitly check the two operands of a division or power, both signs and the case markers before deciding."""
CONTROLS = [
    ("Y","Their ranks determine the characteristic polynomials.","it(pl.,gen.) · rank(pl.) · characteristic(mod.) · polynomial(pl.) · determine(prs.simple.)."),
    ("Y","Now choose the integral lattice.","now · integral number(mod.) · lattice(acc.) · choose(imp.)."),
    ("Y","These two factors commute.","these · 2 · factor(pl.) · commute(prs.simple.)."),
    ("Y","The degree need not be finite.","degree · finite · be(inf.) · need not(prs.simple.)."),
    ("Y","The vanishing divisor has degree two.","zero divisor of a section · degree · 2 · have(prs.simple.)."),
    ("Y","Choose a vector killed by the prime.","vector(acc.) · by · prime · annihilate algebraically(pass.,conv.) · choose(imp.)."),
    ("Y","Divide the height by the length.","height(acc.) · by · length · divide(imp.)."),
    ("Y","Two norms on the quotient","2 · norm(pl.) · on · quotient"),
    ("N","The extension splits the torus.","torus · extension(acc.) · split(prs.simple.)."),
    ("N","The integral over the circle converges.","integral number(mod.) · over · circle · converge(prs.simple.)."),
    ("N","Divide the degree by the rank.","rank(acc.) · by · degree · divide(imp.)."),
    ("N","Their degrees add to one.","it(pl.,gen.) · degree(pl.) · to · 1 · add(imp.)."),
    ("N","Its rank need not be positive.","it(gen.) · rank · positive · be(must,prs.simple.)."),
    ("N","The dimension is strictly less than the rank.","dimension · at most · rank · be(prs.simple.)."),
    ("N","Its size equals the prime to the power two less than the rank.","it(gen.) · size · prime · raised to · rank · plus · 2 · equal(prs.simple.)."),
    ("N","Use all factors except the last one.","all · factor(pl.) · including · last · use(imp.)."),
    ("N","The section vanishes only if the character is trivial.","section · vanish(prs.simple.) · if · character · trivial · be(prs.simple.)."),
    ("N","The translated vector is fixed by the group.","translate(pass.,mod.) · vector · group(acc.) · fix(prs.simple.)."),
    ("N","Every zero has real part one half.","some · zero of function · real part · 1/2 · have(prs.simple.)."),
]

EXAMPLES = [
    ("Y","Three roots in a quadratic extension","3 · root(pl.) · in · quadratic(mod.) · extension"),
    ("Y","The map need not be injective.","map · injective · be(inf.) · need not(prs.simple.)."),
    ("Y","Take the section annihilated by the ideal.","section(acc.) · by · ideal · annihilate algebraically(pass.,conv.) · take(imp.)."),
    ("Y","The divisor of zeros is effective.","zero divisor of a section · effective · be(prs.simple.)."),
    ("N","Take the ideal annihilating the section.","ideal(acc.) · by · section · annihilate algebraically(pass.,conv.) · take(imp.)."),
    ("Y","Divide the volume by the index.","volume(acc.) · by · index · divide(imp.)."),
    ("N","Divide the volume by the index.","index(acc.) · by · volume · divide(imp.)."),
    ("N","The integral of the function vanishes.","integral number(mod.) · of · function · vanish(prs.simple.)."),
]


def division_operands(source, gloss):
    # Exact three-head imperative with two single-noun operands. Longer
    # expressions, synonyms and implicit arguments stay with the reader.
    english=re.fullmatch(r"Divide (?:the )?(\w+) by (?:the )?(\w+)\.",source,re.I)
    native=re.fullmatch(r"(\w+)\(acc\.\) · by · (\w+) · divide\(imp\.\)\.",gloss,re.I)
    if english and native:
        s=tuple(x.casefold() for x in english.groups())
        g=tuple(x.casefold() for x in native.groups())
        if g==s:return "Y"
        if g==s[::-1]:return "N"


def run(jobs, port, controls_only, limit):
    opener = build_opener(ProxyHandler({}))
    method = digest(Path(__file__).read_text("utf8") + MODEL + REVISION + RUNTIME)
    url = f"http://127.0.0.1:{port}/v1/chat/completions"
    history=[{"role":"system","content":GUIDE}]
    for answer,src,gloss in EXAMPLES:
        history.extend([{"role":"user","content":f"S: {src}\nG: {gloss}"},{"role":"assistant","content":answer}])
    def read(prompt):
        query = {"model":"local-editor","temperature":0,"cache_prompt":True,"max_tokens":3,
                 "grammar":'root ::= "Y" | "N" | "U"',
                 "messages":[*history,{"role":"user","content":prompt}]}
        request = Request(url, data=json.dumps(query).encode(), headers={"Content-Type":"application/json"})
        for k in range(4):
            try:
                with opener.open(request, timeout=360) as reply:
                    result = json.load(reply)["choices"][0]["message"]["content"].strip()
                if result not in {"Y","N","U"}: raise ValueError(result)
                source,gloss=prompt.rsplit("\nS: ",1)[1].split("\nG: ",1)
                from tools.riemann_adjudicate import exact_relation
                explicit=exact_relation(source,gloss)
                if explicit:
                    return "Y" if explicit.startswith("KEEP") else "N"
                return division_operands(source,gloss) or result
            except OSError:
                if k == 3: raise
                time.sleep(2)
    def question(source, gloss, before="", after="", terms=""):
        if "zero divisor of a section" in gloss and "zero divisor of a section" not in terms:
            terms += " A zero divisor of a section is its vanishing divisor, with the vanishing multiplicities."
        if "integral number" in gloss and "integral number" not in terms:
            terms += " The arithmetic term integral number means integral over the given base or belonging to its integral lattice. When modifying a lattice it gives integral lattice."
        return f"Before: {before}\nAfter: {after}\nTerm senses: {terms}\nS: {source}\nG: {gloss}"
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        checks = [dict(expected=e,source=s,gloss=g,observed=o) for (e,s,g),o in zip(
            CONTROLS, pool.map(read,[question(s,g) for _,s,g in CONTROLS]),strict=True)]
        passed = all(c["expected"]==c["observed"] for c in checks)
        target = CHECKS / ("direct-comparison-controls.json" if passed else "direct-comparison-calibration.json")
        target.write_text(json.dumps(dict(method=method,model=MODEL,runtime=RUNTIME,controls=checks),
                                     indent=2,ensure_ascii=False)+"\n","utf8")
        print("Controls",sum(c["expected"]==c["observed"] for c in checks),"/",len(checks),flush=True)
        if not passed: raise ValueError([c for c in checks if c["expected"]!=c["observed"]])
        if controls_only: return
        with gzip.open(WORK/"ledger.json.gz","rt",encoding="utf8") as f:ledger=json.load(f)
        assert ledger["sourceSha256"]==SOURCE_SHA
        units=ledger["units"]
        entries=json.loads((WORK/"dictionary-additions.json").read_bytes())["entries"]
        from tools.riemann_comparison_receipt import read_database, literal_evidence
        from tools.riemann_disputes import decisions
        _,blind=read_database("second-reader.sqlite3","evidence","second-reader-controls.json")
        _,context=read_database("adjudication.sqlite3","decisions","adjudication-controls.json")
        _,choice=read_database("reading-choices.sqlite3","decisions","reading-choices-controls.json")
        literal=literal_evidence()
        manual=decisions()
        with sqlite3.connect(CACHE/"direct-comparison.sqlite3", timeout=60) as db:
            db.execute("CREATE TABLE IF NOT EXISTS decisions(id TEXT,source TEXT,gloss TEXT,input TEXT,method TEXT,result TEXT, PRIMARY KEY(id,source,gloss,input,method))")
            known=set(db.execute("SELECT id,source,gloss,input FROM decisions WHERE method=?",(method,)))
            pending=[]
            for j,u in enumerate(units):
                k=(u["id"],digest(u["source"]),digest(u["gloss"]))
                if k in literal or k in manual:continue
                if blind.get(k,{}).get("assessment","").startswith("="):continue
                if context.get(k,{}).get("decision","").startswith("KEEP") or choice.get(k,{}).get("answer","").startswith("KEEP"):continue
                if choice.get(k,{}).get("answer","").startswith("EDIT"):continue
                # Supply technical definitions. Nearby clauses give anaphoric
                # context, and the tested construction is always shown in full.
                terms=[key for key in dict.fromkeys(u["keys"]) if key in entries]
                terms.sort(key=lambda key:(entries[key]["origin"]!="Passage-by-passage mathematical review",
                                           not key.startswith("math_integral"),-len(key)))
                definitions=" ".join(entries[key]["label"]+" = "+entries[key]["meaning"] for key in terms[:3])
                before=units[j-1]["source"] if j and units[j-1]["chapter"]==u["chapter"] else ""
                after=units[j+1]["source"] if j+1<len(units) and units[j+1]["chapter"]==u["chapter"] else ""
                prompt=question(u["source"],u["gloss"],before[-180:],after[:180],definitions[:450])
                key=(*k,digest(prompt))
                if key not in known:pending.append((key,prompt,k in blind))
            # Start with long passages without a backtranslation. The other
            # reader proceeds from short passages to long ones.
            pending.sort(key=lambda row:(row[2],-len(row[1])))
            if limit is not None:pending=pending[:limit]
            for a in range(0,len(pending),jobs*4):
                batch=pending[a:a+jobs*4]
                for (k,_,_),answer in zip(batch,pool.map(read,[p for _,p,_ in batch]),strict=True):
                    db.execute("INSERT OR REPLACE INTO decisions VALUES(?,?,?,?,?,?)",
                               (*k,method,json.dumps(dict(answer=answer,inputSha256=k[-1]))))
                db.commit()
                print(a+len(batch),"of",len(pending),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=19637)
    parser.add_argument("--jobs",type=int,default=12)
    parser.add_argument("--limit",type=int)
    parser.add_argument("--controls-only",action="store_true")
    opts=parser.parse_args()
    run(opts.jobs,opts.port,opts.controls_only,opts.limit)
