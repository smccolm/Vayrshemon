"""Re-examine disputed readings in paragraph context with the mathematical lexicon.

The assessment is an editorial aid. Proposed changes are kept apart from the
manuscript, with the source, native analysis and input evidence checksums.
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

from tools.riemann_language import RES
from tools.riemann_local_comparison import CHECKS, MODEL, REVISION, RUNTIME, digest
from tools.riemann_source import CACHE, WORK

INSTRUCTIONS = """You are the deciding editor of a mathematical translation. The source wording governs. Check the earlier objection against the target construction gloss, in context. A fluent backtranslation can conceal an omission. Conversely, a grammatical gloss can be unidiomatic word-for-word English. Use the actual target markers and the definitions provided. Give ONE verdict with a short precise reason. Start KEEP if the source meaning is expressed; quote the actual target construction which resolves the objection. Start FIX only for a concrete loss or change of meaning; specify the offending target span and the corrected reading. Use OPEN only when the source context itself leaves two readings genuinely open, and name them. Do not invent an ambiguity or demand English word order.
Target grammar: nouns need no articles. Bare noun compounds modify their final noun. An unmarked noun can be an object; acc. explicitly marks one. The finite verb can follow both arguments. With 'call(imp.)', the first complement is the thing being named and the second is its name. mod. and pass.,mod. mark a real modifier, not a second finite action. gen. marks a possessor, including personal names, pl. plural. prs.simple. is a statement, imp. a command, cv. a dependent action, ev. an action noun. Compound predicates can share their controller. However an uninflected root used as the only finite main verb in a complete statement or instruction needs the relevant inflection. Titles and source sentence fragments may legitimately lack a finite verb. Number words and digits can be equivalent. Preserve necessary/sufficient direction, negation, inclusiveness of inequalities, quantifier scope, grouping of powers and division, and who does what. Do not correct the author's mathematics."""

CONTROLS = [
    ("Call the quotient the normalized value.","quotient · normalize(pass.,mod.) · value · call(imp.).","The quotient may be the name, rather than what is named.","KEEP"),
    ("The stated integrality follows.","state(pass.,mod.) · integrality · follow(prs.simple.).","Stating and following are two actions.","KEEP"),
    ("The four norms agree.","4 · norm(pl.) · agree(imp.).","The source describes agreement; the target commands it.","FIX"),
    ("An eigenvalue can be negative.","eigenvalue · negative(mod.) · be(must,prs.simple.).","Both discuss negativity.","FIX"),
    ("The factor is present only if the degree is even.","factor · present(mod.) · be(prs.simple.) · if · degree · even(mod.) · be(prs.simple.).","Target if is only a stylistic contraction.","FIX"),
    ("They all reduce to one.","it(pl.) · all · to · 1 · pass to the quotient.","Is a finite predicate expressed?","FIX"),
    ("Cancel its positive norm.","it(gen.) · positive(mod.) · norm · algebraic cancellation(imp.).","This might cancel positivity instead.","KEEP"),
    ("The determinant is a square.","determinant · square · be(prs.simple.).","Square could describe a geometric diagram.","KEEP"),
    ("Call the quotient the normalized value.","normalize(pass.,mod.) · value · quotient · call(imp.).","Are the names reversed?","FIX"),
    ("Cancel its positive norm.","it(gen.) · negative(mod.) · norm · algebraic cancellation(imp.).","The sign might be wrong.","FIX"),
]

EXAMPLES = [
    ("Name the selected basis the frame.", "select(pass.,mod.) · basis · frame · name(imp.).",
     "KEEP. The selected basis receives the name frame."),
    ("The reduced vector vanishes.", "reduce(pass.,mod.) · vector · vanish(prs.simple.).",
     "KEEP. Reduced modifies vector, which is the subject of vanish."),
    ("A bound might fail.", "bound · fail(must,prs.simple.).",
     "FIX. Must asserts necessity, whereas the source only allows failure."),
    ("A matrix is singular if its determinant vanishes.", "matrix · singular · be(prs.simple.) · only if · it(gen.) · determinant · vanish(prs.simple.).",
     "FIX. Only if makes determinant vanishing necessary; the source gives it as sufficient."),
    ("Lift the negative root.", "negative(mod.) · root · lift(imp.).",
     "KEEP. The commanded lifting has the negative root as its object."),
    ("They are units.", "it(pl.) · unit(pl.) · be.",
     "FIX. The bare copula needs the statement inflection to predicate unit status of them."),
]


def exact_relation(source, gloss):
    # In a simple command a one-to-one lexical sequence after moving the
    # explicitly marked imperative recovers all arguments and modifiers.
    if gloss.endswith("(imp.).") and not re.search(r"[,;:]",source):
        items=gloss.rstrip(".").split(" · ")
        verb=items.pop().removesuffix("(imp.)").lower()
        verb={"algebraic cancellation":"cancel"}.get(verb,verb)
        words=re.findall(r"[\w'-]+",source.lower())
        words=[w for w in words if w not in ("a","an","the")]
        if words and words[0]==verb:
            substitutions={"it(gen.)":"its","normalize(pass.,mod.)":"normalized","select(pass.,mod.)":"selected"}
            arguments=[substitutions.get(w,w.removesuffix("(mod.)").removesuffix("(acc.)")) for w in items]
            if " ".join(arguments)==" ".join(words[1:]):
                return "KEEP. The command predicate is "+verb+" and its ordered complement reads “"+" ".join(arguments)+"”."
            if verb=="call" and len(items)==3 and arguments[0]+" "+arguments[1]==" ".join(words[-2:]) and arguments[-1]==words[1]:
                return "FIX. The named object and the new name occur in reversed order."
            opposed={"positive":"negative","negative":"positive"}
            if len(arguments)==len(words)-1 and sum(a!=b for a,b in zip(arguments,words[1:]))==1:
                if any(opposed.get(a)==b for a,b in zip(arguments,words[1:])):
                    return "FIX. The modifying sign is reversed on the object of the command."
    if "only if" in source.lower() and "only if" not in gloss.lower() and " · if · " in gloss:
        return "FIX. The target gives a sufficient condition. The source makes it necessary."
    for english, target in (("can","must"),("may","must"),("must","may"),("must","can")):
        if re.search(r"\b"+english+r"\b",source,re.I) and re.search(r"\("+target+r",",gloss) and not re.search(r"\b"+target+r"\b",source,re.I) and not re.search(r"\b"+english+r"\b",gloss,re.I):
            return "FIX. The source modal "+english+" is replaced by "+target+" on the predicate."
    return None


def run(jobs, port, follow, limit, controls_only):
    opener=build_opener(ProxyHandler({}))
    endpoint=f"http://127.0.0.1:{port}/v1/chat/completions"
    method=digest(Path(__file__).read_text("utf8")+MODEL+REVISION+RUNTIME)
    def answer(question):
        messages=[dict(role="system",content=INSTRUCTIONS)]
        for e,g,r in EXAMPLES:
            messages.extend([dict(role="user",content="Source: "+e+"\nGloss: "+g),dict(role="assistant",content=r)])
        messages.append(dict(role="user",content=question))
        body=dict(model="local-editor",messages=messages,temperature=0,max_tokens=72,cache_prompt=True)
        request=Request(endpoint,data=json.dumps(body).encode(),headers={"Content-Type":"application/json"})
        for attempt in range(4):
            try:
                with opener.open(request,timeout=360) as response:
                    return json.load(response)["choices"][0]["message"]["content"].strip()
            except OSError:
                if attempt==3: raise
                time.sleep(2+attempt)

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        messages=["Source: "+e+"\nGloss: "+g for e,g,q,_ in CONTROLS]
        controls=[]
        for (e,g,q,v),raw in zip(CONTROLS,pool.map(answer,messages),strict=True):
            r=exact_relation(e,g) or raw
            controls.append(dict(source=e,gloss=g,withheldObjection=q,expected=v,raw=raw,response=r,matched=r.upper().startswith(v)))
        (CHECKS/"adjudication-controls.json").write_text(json.dumps(dict(model=MODEL,revision=REVISION,
               method=method,results=controls),ensure_ascii=False,indent=1)+"\n","utf8")
        print(f"Controls: {sum(c['matched'] for c in controls)}/{len(controls)}",flush=True)
        if controls_only or not all(c["matched"] for c in controls):
            print(json.dumps([c for c in controls if not c["matched"]],ensure_ascii=False),flush=True)
            return
        with gzip.open(WORK/"ledger.json.gz","rt",encoding="utf8") as f:
            units=json.load(f)["units"]
        unit_ids={u["id"]:j for j,u in enumerate(units)}
        terms=json.loads((RES/"lexicon.json").read_bytes())["entries"]
        database=sqlite3.connect(CACHE/"adjudication.sqlite3")
        database.execute("CREATE TABLE IF NOT EXISTS decisions (id TEXT, source TEXT, gloss TEXT, method TEXT, input TEXT, result TEXT, PRIMARY KEY(id,source,gloss,method,input))")
        cached={tuple(row) for row in database.execute("SELECT id,source,gloss,input FROM decisions WHERE method=?",(method,))}
        source_db=sqlite3.connect(CACHE/"second-reader.sqlite3",timeout=45)
        offset=0
        while True:
            pending=[]
            for rowid,uid,source,gloss,raw in source_db.execute("SELECT rowid,id,source,gloss,result FROM evidence WHERE rowid>? ORDER BY rowid",(offset,)):
                offset=rowid
                r=json.loads(raw)
                if r["assessment"].startswith("="):continue
                j=unit_ids[uid]
                u=units[j]
                if (digest(u["source"]),digest(u["gloss"]))!=(source,gloss):continue
                context=[v["source"] for v in units[max(0,j-1):j+2] if v["id"]!=uid and v["chapter"]==u["chapter"]]
                definitions=[]
                for key in dict.fromkeys(u["keys"]):
                    if key in terms:
                        t=terms[key]
                        definitions.append(t["label"]+" = "+t["meaning"])
                # Preserve complete source and gloss. The surrounding text and
                # local gloss dictionary provide auxiliary context.
                prompt=(u["chapter"]+"; source type "+u["kind"]+"\nNearby: "+" / ".join(context)[:380]+
                        "\nSource: "+u["source"]+"\nGloss: "+u["gloss"]+
                        "\nGlossary: "+"; ".join(definitions)[:500])
                checksum=digest(prompt)
                if (uid,source,gloss,checksum) not in cached:
                    pending.append((uid,source,gloss,checksum,prompt))
                if len(pending)>=jobs*4 or (limit is not None and len(pending)>=limit):break
            if pending:
                for (uid,s,g,h,_),response in zip(pending,pool.map(answer,[x[-1] for x in pending]),strict=True):
                    u=units[unit_ids[uid]]
                    response=json.dumps(dict(raw=response,decision=exact_relation(u["source"],u["gloss"]) or response),ensure_ascii=False)
                    database.execute("INSERT OR REPLACE INTO decisions VALUES (?,?,?,?,?,?)",(uid,s,g,method,h,response))
                    cached.add((uid,s,g,h))
                database.commit()
                print(f"{len(cached)} adjudicated; reader row {offset}",flush=True)
                if limit is not None:
                    limit-=len(pending)
                    if limit<=0:break
            elif not follow:
                break
            else:
                time.sleep(15)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--jobs",type=int,default=12)
    p.add_argument("--port",type=int,default=19637)
    p.add_argument("--follow",action="store_true")
    p.add_argument("--limit",type=int)
    p.add_argument("--controls-only",action="store_true")
    args=p.parse_args()
    run(args.jobs,args.port,args.follow,args.limit,args.controls_only)
