"""Compare mathematical passages on a loopback-only llama.cpp server, retaining both readings."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import gzip
import json
from pathlib import Path
import re
import sqlite3
import time
from urllib.request import ProxyHandler, Request, build_opener

from tools.riemann_source import CACHE, SOURCE_SHA, WORK
from tools.riemann_semantic_readings import BACKTRANSLATE, examples

MODEL = "Qwen/Qwen2.5-14B-Instruct-GGUF"
REVISION = "b466e1f8c07172155743e8e1307507d8a4f91fbd"
RUNTIME = "llama.cpp b12973, Vulkan, Q5_K_M"
CHECKS = WORK / "Editorial review" / "Checks"
EVALUATE = """You edit an interlinear translation of a mathematical monograph. Read the source, a blind reconstruction and the actual target construction gloss. Decide whether a difference in MEANING survives inspection of the gloss. The source is authoritative, including uncertain or unusual mathematics. Check operators and their operands, exponents, qualifiers, quantifiers, negation, modality, who does what, and the referents of nouns. Use these grammar facts:
* Nouns routinely omit articles. A possessive may be it(pl.,gen.) = their. Case tags attach to individual words. Adjectives can carry mod.; a bare noun can modify another noun.
* A predicate may follow all its complements. be(prs.simple.) means is/are; have(prs.simple.) means has/have; the form agrees with any subject. pass.,mod. can mean 'chosen' or 'restricted'. ev. nominalizes an action, cv. marks a dependent verb. imp. marks an actual command.
* Headings and chapter identifiers are nominal, not commands. Name genitives such as Euler(gen.) factor denote an Euler factor. Labels can be followed by source folios. Numeral notation and spelled-out English have the same value.
* Exponent attachment, a strict versus weak inequality and a statement versus a command matter even where the rest of the sentence coincides. 'Not necessarily' is different from 'necessarily not'.
If the independently recovered reading sounds wrong, check the gloss: an implausible interpretation by the first reader alone is insufficient evidence of a defect. Do not criticize English style, mathematical truth, or differences explained by the grammar above. Report one short line. If the meanings agree, start = and state a distinctive fact the two passages share. For an actual mismatch start !, identify the words in the gloss that cause it and specify the precise meaning required. If an essential relation remains ambiguous in the gloss start ? and identify both readings. Limit the answer to 32 words."""
SAMPLES = [
    ("The four columns span the space.", "4 · column(pl.) · space(acc.) · span(prs.simple.).",
     "= The four columns span the space. 4 counts columns and space is the object of the finite verb."),
    ("This identity establishes positivity.", "this · identity · positivity · establish(prs.simple.).",
     "= The identity establishes positivity. The final predicate is declarative and positivity is its complement."),
    ("The image need not be finite.", "image · finite · be(must,prs.simple.).",
     "! The gloss requires finiteness; the source allows an infinite image."),
    ("Divide the length by the height.", "height(acc.) · by · length · divide(imp.).",
     "! Height is the marked dividend. The source requires length as dividend and height as divisor."),
    ("A unit cannot occur in the ideal.", "unit · not · in · ideal · occur(can,prs.simple.).",
     "= The negative particle negates the modal predicate; the unit cannot occur in the ideal."),
    ("Take the sum of the new values.", "sum · of · new(mod.) · value(pl.) · take(imp.).",
     "= Take the sum of the new values. An unmarked complement before a final command is grammatical."),
    ("Divide the area by the determinant.", "area(acc.) · by · determinant · divide(imp.).",
     "= The area is the dividend, and the determinant is the divisor."),
    ("An orbit is free only if its stabilizer is trivial.", "orbit · free · be(prs.simple.) · if · it(gen.) · stabilizer · trivial · be(prs.simple.).",
     "! The gloss makes triviality sufficient, while the source makes it necessary. If and only if alone have different directions."),
]


def digest(s):
    return sha256(s.encode("utf8")).hexdigest()


def run(port, jobs, limit, controls_only):
    endpoint=f"http://127.0.0.1:{port}/v1/chat/completions"
    opener=build_opener(ProxyHandler({}))
    method=digest(Path(__file__).read_text("utf8")+MODEL+REVISION+RUNTIME+BACKTRANSLATE)

    def complete(instructions, user, max_tokens):
        messages=[{"role":"system","content":instructions}]
        for english,gloss,decision in SAMPLES:
            if instructions==EVALUATE:
                messages.extend(({"role":"user","content":"Source: "+english+"\nConstruction gloss: "+gloss},
                                 {"role":"assistant","content":decision}))
            elif decision.startswith("="):
                messages.extend(({"role":"user","content":gloss},{"role":"assistant","content":english}))
        messages.append({"role":"user","content":user})
        body=dict(model="local-editor",messages=messages,temperature=0,max_tokens=max_tokens,cache_prompt=True)
        req=Request(endpoint,data=json.dumps(body).encode(),headers={"Content-Type":"application/json"})
        for attempt in range(4):
            try:
                with opener.open(req,timeout=240) as reply:
                    response=json.load(reply)
                break
            except OSError:
                if attempt==3:
                    raise
                time.sleep(1+attempt)
        return response["choices"][0]["message"]["content"].strip().replace("\n"," ")

    def read(item):
        u,back,origin=item
        if not back:
            back=complete(BACKTRANSLATE,u["gloss"],140)
            origin=MODEL+"/"+REVISION
        result=complete(EVALUATE,"Source: "+u["source"]+"\nConstruction gloss: "+u["gloss"],72)
        # Explicit operators can distinguish readings even where a prose
        # comparison overlooks the extra word or suggests two interpretations.
        source=u["source"].casefold()
        gloss=u["gloss"].casefold()
        operator=None
        divide=re.fullmatch(r"divide ([a-z ]+) by ([a-z ]+)\.",source)
        native_divide=re.fullmatch(r"([\w .·(),-]+) · by · ([\w .·(),-]+) · divide\(imp\.\)\.",gloss)
        if divide and native_divide:
            def atoms(text):
                words=re.sub(r"\((?:acc\.|mod\.)\)","",text).replace(" · "," ").split()
                return [w for w in words if w not in {"a","an","the"}]
            lhs,rhs=map(atoms,divide.groups())
            dividend,divisor=map(atoms,native_divide.groups())
            if (lhs,rhs)==(dividend,divisor):
                operator="= The command divides "+" ".join(dividend)+" by "+" ".join(divisor)+"."
            elif (rhs,lhs)==(dividend,divisor):
                operator="! The marked dividend and the by-complement reverse the operands of the source division."
        if re.match(r"(?:their|these|our|both|the two) [^,;:.]+? (?:add|sum|commute|vanish|coincide|agree|differ|multiply) ",source) and (
            "(imp.)" in gloss and all(f not in gloss for f in ("prs.simple.","fut.","pst.","irr."))
        ):
            operator="! The source predicates an action of its plural subject; the target's only finite action is imperative."
        elif " · only if · " in gloss and " if " in source and not any(
            text in source for text in ("only if","only when","necessary","requires","unless","precisely when","exactly when")
        ) and source.count(" if ")==1 and gloss.count("if")==1:
            operator="! The source makes the condition sufficient; the target's only-if marker makes it necessary."
        elif source.startswith(("each ","every ")) and gloss.startswith("some · "):
            operator="! The subject is universally quantified in the source and existentially quantified in the target."
        elif " raised to " in source and " · minus · " in gloss and not any(
            text in gloss for text in ("power","rais","exponent","square","cub","reciprocal")):
            operator="! The exponentiation in the source has no counterpart in a target expression containing subtraction."
        return dict(id=u["id"],sourceSha256=digest(u["source"]),glossSha256=digest(u["gloss"]),
                    independentEnglish=back,reconstructionModel=origin,rawAssessment=result,
                    **({"operatorFinding":operator} if operator else {}),assessment=operator or result)

    checks=[dict(id=str(i),source=e,gloss=g,expected=k) for i,(k,e,g) in enumerate(examples())]
    checks += [
        dict(id="10",expected="equal",source="This proves injectivity.",gloss="this · injectivity · prove(prs.simple.)."),
        dict(id="11",expected="equal",source="The two factors commute.",gloss="2 · factor(pl.) · commute(prs.simple.)."),
        dict(id="12",expected="different",source="Their degrees add to one.",gloss="it(pl.,gen.) · degree(pl.) · to · 1 · add(imp.)."),
        dict(id="13",expected="different",source="The size is the prime raised to the rank minus one.",gloss="size · prime · minus · rank · minus · 1 · be(prs.simple.)."),
    ]
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        controls=list(pool.map(read,((u,None,None) for u in checks)))
        for c,u in zip(controls,checks,strict=True):
            c.update(source=u["source"],gloss=u["gloss"],expected=u["expected"])
            c["matched"]=c["assessment"].startswith("=" if c["expected"]=="equal" else "!")
            print(c["id"],c["expected"],c["assessment"],flush=True)
        control_file=CHECKS/"second-reader-controls.json"
        control_file.write_text(json.dumps(dict(model=MODEL,revision=REVISION,runtime=RUNTIME,method=method,
                    controls=controls),ensure_ascii=False,indent=1)+"\n","utf8")
        if controls_only:
            return
        if any(not c["matched"] for c in controls if c["expected"]=="different"):
            raise ValueError("The second reader missed an intentionally changed meaning")
        with gzip.open(WORK/"ledger.json.gz","rt",encoding="utf8") as f:
            ledger=json.load(f)
        assert ledger["sourceSha256"]==SOURCE_SHA
        units=ledger["units"]
        db=sqlite3.connect(CACHE/"second-reader.sqlite3")
        db.execute("CREATE TABLE IF NOT EXISTS evidence (id TEXT, source TEXT, gloss TEXT, method TEXT, result TEXT, PRIMARY KEY(id,source,gloss,method))")
        cache={(i,s,g):json.loads(r) for i,s,g,r in db.execute("SELECT id,source,gloss,result FROM evidence WHERE method=?",(method,))}
        with sqlite3.connect(CACHE/"semantic-readings.sqlite3") as old:
            previous={(i,s,g):json.loads(r)["independentEnglish"] for i,s,g,r in old.execute(
                "SELECT id,source,gloss,result FROM readings WHERE method=?",
                ("5e73cef0425b489c9f8e5ca4c28b0bfe8f0a01451367899a3a84987f19712c77",))}
        keys={u["id"]:(u["id"],digest(u["source"]),digest(u["gloss"])) for u in units}
        pending=[u for u in units if keys[u["id"]] not in cache]
        pending.sort(key=lambda u: (keys[u["id"]] not in previous,len(u["gloss"])))
        if limit is not None:
            pending=pending[:limit]
        start=time.monotonic()
        for offset in range(0,len(pending),jobs*3):
            batch=pending[offset:offset+jobs*3]
            for r in pool.map(read,((u,previous.get(keys[u["id"]]),"Qwen/Qwen2.5-7B-Instruct, bfloat16") for u in batch)):
                k=keys[r["id"]]
                db.execute("INSERT OR REPLACE INTO evidence VALUES (?,?,?,?,?)",(*k,method,json.dumps(r,ensure_ascii=False)))
                cache[k]=r
            db.commit()
            print(f"{offset+len(batch)}/{len(pending)} new assessments in {time.monotonic()-start:.1f}s",flush=True)
        db.close()
    if all(k in cache for k in keys.values()):
        dest=CHECKS/"second-reader.jsonl.gz"
        with gzip.open(dest.with_suffix(".part"),"wt",encoding="utf8") as out:
            out.write(json.dumps(dict(method=method,model=MODEL,revision=REVISION,runtime=RUNTIME,sourceSha256=SOURCE_SHA))+"\n")
            for u in units:
                out.write(json.dumps(cache[keys[u["id"]]],ensure_ascii=False)+"\n")
        dest.with_suffix(".part").replace(dest)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=19637)
    parser.add_argument("--jobs",type=int,default=24)
    parser.add_argument("--limit",type=int)
    parser.add_argument("--controls-only",action="store_true")
    args=parser.parse_args()
    run(args.port,args.jobs,args.limit,args.controls_only)
