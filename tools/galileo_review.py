"""Compare Salusbury's individual passages with readings of the native constructions."""
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from collections import Counter
from hashlib import sha256
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler
from urllib.error import HTTPError
import argparse
import gzip
import json
import re
import sqlite3
import time

from tools.galileo_source import BOOK, WORK, CACHE, ROOT
from tools.editorial_language import TOKEN

ARCHIVE = ROOT/"Saves/Archive/Previous editions/Before Galileo literary review"/BOOK.name
REVIEW = WORK/"Editorial review"
LOCAL = "http://127.0.0.1:19249/v1/chat/completions"
DB = CACHE/"literary-review.sqlite3"


def load(path):
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf8") as f:
            return json.load(f)
    return json.loads(path.read_bytes())


def digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, separators=(",",":")).encode()).hexdigest()


def material():
    parent = ARCHIVE/"Working"
    return load(parent/"ledger.json.gz")["units"], load(parent/"used-vocabulary.json.gz")


def slots(u, lex):
    tokens = TOKEN.findall(u["analysis"])
    glossary = []
    senses = {}
    for i,t in enumerate(tokens,1):
        key, _, endings = t.partition(":")
        e = lex.get(key)
        if e:
            label = e["label"]
            text = label+(":"+endings if endings else "")
            meaning = e["meaning"].split('; "')[0].strip()
            if meaning.casefold() != label.casefold() and meaning not in senses.values() and not key.startswith(("unta_", "gal_label_")):
                senses[str(i)] = meaning[:135]
        else:
            text=t
        glossary.append(f"{i}={text}")
    return tokens," ".join(glossary),senses


BLIND = """Recover what each numbered passage actually says, solely from its literal morpheme gloss and the dictionary senses of its native words. This is a dialogue in natural philosophy. English gloss roots may have an unexpected sense. Use the specified sense and the inflections, even when they give an odd result. Preserve negation, person, modal force, comparisons, quantities, and the direction of relations. Use plain English, retain sentence fragments and incomplete arguments, and never supply missing scientific knowledge. Each item gets a single brief English rendering in sequence. Do not explain."""
TAGS = """Vayrshemon construction notation: no articles. Subject/object/verb and postpositions are idiomatic. a=accusative, d=dative, g=genitive, loc=locative, m=attributive modifier, pl=plural, ag=agent noun, ev=action noun, pr=present, pa=past, fu=future, perf=present perfect, pp=past perfect, inf=infinitive, cv=while/by doing, psv=passive, caus=causative, refl=reflexive, imp=imperative, opt=optative, cond=conditional, can/may/must/should=modal prefixes, neg=negation, adv=adverb. Polite you can address one person. Articles are omitted. Contractions and one separate negative particle can be idiomatic. A colon after a cue is punctuation."""


def ask(system, content, schema, max_tokens):
    body = dict(messages=[dict(role="system",content=system),dict(role="user",content=content)],
                temperature=0,seed=147,stream=False,max_tokens=max_tokens,
                response_format={"type":"json_schema","json_schema":{"name":"reading","schema":schema}})
    for attempt in range(4):
        req = Request(LOCAL, json.dumps(body).encode(), {"Content-Type":"application/json"})
        try:
            with build_opener(ProxyHandler({})).open(req,timeout=300) as response:
                msg=json.load(response)["choices"][0]
            if msg["finish_reason"]=="length":
                body["max_tokens"]=min(1800,int(body["max_tokens"]*1.7)+70)
                body["messages"][0]["content"]=system+" Return only the required short entries. End each field as soon as the reading is complete."
                raise ValueError("response truncated")
            return json.loads(msg["message"]["content"])
        except HTTPError as exc:
            if exc.code==400:
                raise ValueError("Request exceeds local reader limits: "+exc.read().decode()[:250]) from exc
            if attempt==3:raise
            time.sleep(2+attempt)
        except (OSError,ValueError,KeyError) as exc:
            if attempt==3:raise
            time.sleep(1+attempt)


def database():
    con=sqlite3.connect(DB,timeout=45)
    con.execute("pragma journal_mode=WAL")
    con.execute("create table if not exists readings(phase text, stamp text, payload text, primary key(phase,stamp))")
    return con


def known(con,phase):
    return {h:json.loads(v) for h,v in con.execute("select stamp,payload from readings where phase=?",(phase,))}


def process(phase,items,reader,batch_size,workers):
    con=database()
    done=known(con,phase)
    todo={k:v for k,v in items if k not in done}
    groups=list(todo.items())
    batches=[groups[j:j+batch_size] for j in range(0,len(groups),batch_size)]
    def execute(batch):
        try:
            data=reader([v for _,v in batch])
            if len(data)!=len(batch):raise ValueError("wrong number of readings")
            return [(k,v) for (k,_),v in zip(batch,data,strict=True)]
        except (ValueError,KeyError,IndexError) as exc:
            if len(batch)==1:raise ValueError(f"{phase} record {batch[0][0]}: {exc}") from exc
            m=len(batch)//2
            return execute(batch[:m])+execute(batch[m:])
    print(phase,len(done),"saved;",len(groups),"new readings",flush=True)
    with ThreadPoolExecutor(workers) as pool:
        tasks=iter(batches)
        pending={pool.submit(execute,b) for b in [next(tasks,None) for _ in range(workers)] if b}
        total=0
        while pending:
            finished,pending=wait(pending,return_when=FIRST_COMPLETED)
            for f in finished:
                rows=f.result()
                con.executemany("insert or replace into readings values(?,?,?)",
                                [(phase,k,json.dumps(v,ensure_ascii=False)) for k,v in rows])
                con.commit()
                total+=len(rows)
                if total//200 != (total-len(rows))//200:print(phase,total,"/",len(groups),flush=True)
                b=next(tasks,None)
                if b:pending.add(pool.submit(execute,b))
    con.close()


def blind_input(u,lex):
    t,l,s=slots(u,lex)
    return [l,s]


def blind_read(items):
    schema=dict(type="object",properties={"readings":dict(type="array",items={"type":"string"},minItems=len(items),maxItems=len(items))},required=["readings"])
    text="\n".join(str(i)+". "+line+"\nDictionary: "+json.dumps(senses,ensure_ascii=False) for i,(line,senses) in enumerate(items,1))
    result=ask(BLIND+"\n"+TAGS,text,schema,len(items)*105)["readings"]
    if any(not s.strip() for s in result):raise ValueError("empty reconstruction")
    return result


def blind(workers):
    units,lex=material()
    items=[blind_input(u,lex) for u in units]
    process("blind",[(digest(v),v) for v in items],blind_read,4,workers)


def comparison_input(units,i,lex,blind_value):
    u=units[i]
    _,line,senses=slots(u,lex)
    before=units[i-1]["source"][-165:] if i and units[i-1]["chapter"]==u["chapter"] else ""
    after=units[i+1]["source"][:165] if i+1<len(units) and units[i+1]["chapter"]==u["chapter"] else ""
    return dict(section=u["chapter"],speaker=u["speaker"],before=before,after=after,source=u["source"],
                slots=line,senses=senses,blind=blind_value)


def literal(u):
    raw=u["source"].strip()
    names={"salv":"Salviati","savl":"Salviati","salviatus":"Salviati","sagr":"Sagredo","simp":"Simplicius","simpl":"Simplicius"}
    if u["speaker"] and names.get(raw.lower().rstrip(".,: "))==u["speaker"] and u["gloss"].rstrip(":")==u["speaker"]:
        return dict(note=f"The printed cue {raw} names {u['speaker']}. The native speaker name and cue agree.",edits=[])
    if raw.isdecimal() and u["gloss"]==raw and len(u["keys"])==1 and u["keys"][0].startswith("unta_"):
        return dict(note=f"The original printed reference {raw} and the Unta figure have the same value.",edits=[])
    if re.fullmatch(r"[0-9\s,.&]+",raw) and re.search(r"\d",raw):
        from tools.unta_language import semantic_key
        tokens=re.findall(r"\d+|[&,.]",raw)
        native=[(semantic_key(int(t),notation="digits") if t.isdigit() else "and" if t=="&" else t)
                for t in tokens]
        if native==TOKEN.findall(u["analysis"]):
            numbers=", ".join(t for t in tokens if t.isdigit())
            return dict(note=f"Reading the Unta quantities in source order gives {numbers}. The separators correspond to the supplied row.",edits=[])
    if len(raw)==1 and raw.isalpha() and u["gloss"]==raw and u["chapter"]=="Index":
        return dict(note=f"The index division is the source letter {raw}, retained as the letter designation.",edits=[])


def compare_meaning(items):
    schema=dict(type="object",properties={"readings":dict(type="array",minItems=len(items),maxItems=len(items),
        items=dict(type="object",properties={"action":{"type":"string","enum":["keep","amend"]},
        "reason":{"type":"string","minLength":1,"maxLength":190}},required=["action","reason"]))},required=["readings"])
    prompt="""Compare each separate passage of Galileo's dialogue with its native construction and independent back-translation. Does a material literary or semantic discrepancy survive reading the construction itself? Check who speaks, who acts on what, comparisons, tone and imagery, tense, whether the statement is asserted or only supposed, modality and negation. Respect the native grammar: articles are optional, order differs from English, roots carry grammatical endings. The back-translation may introduce a discrepancy that the native words do not contain. Do not repair the original or fill an unfinished clause from its context. Keep source-cited facsimile references, damaged readings and letter labels. Give 'keep' with a short, passage-specific explanation, or 'amend' with a concise specific discrepancy and what the quoted expression should convey. Be exact, avoid excuses about style or suggestions to reorder words merely to sound like English. Answer in the same order. Each reason should normally be under twenty words."""
    lines=[]
    for j,v in enumerate(items,1):
        # Actual senses are present for nontrivial homographs, along with the blind rendering.
        lines.append(json.dumps(dict(item=j,speaker=v["speaker"],source=v["source"],
            target=v["slots"],reading=v["blind"],dictionary=v["senses"]),ensure_ascii=False))
    if len(items)==1:
        separate=schema["properties"]["readings"]["items"]
        return [ask(prompt+"\n"+TAGS,lines[0],separate,158)]
    return ask(prompt+"\n"+TAGS,"\n".join(lines),schema,len(items)*97)["readings"]


def compare(workers,follow):
    units,lex=material()
    inputs=[blind_input(u,lex) for u in units]
    stamps=[digest(v) for v in inputs]
    con=database()
    while True:
        blind_data=known(con,"blind")
        saved=known(con,"comparison")
        todo=[]
        missing=0
        for i,u in enumerate(units):
            if literal(u):continue
            if stamps[i] not in blind_data:
                missing+=1
                continue
            val=comparison_input(units,i,lex,blind_data[stamps[i]])
            stamp=digest(val)
            if stamp not in saved:todo.append((stamp,val))
        if todo:process("comparison",todo,compare_meaning,1,workers)
        if not missing or not follow:break
        if not todo:time.sleep(10)
    con.close()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("phase",choices=["blind","compare"])
    parser.add_argument("--workers",type=int,default=12)
    parser.add_argument("--follow",action="store_true")
    args=parser.parse_args()
    if args.phase=="blind":blind(args.workers)
    else:compare(args.workers,args.follow)
