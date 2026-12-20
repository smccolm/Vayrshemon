"""Distinguish contextual source senses before compiling the literary revision."""
from collections import Counter, defaultdict
from functools import lru_cache
from tools.galileo_review import ARCHIVE, CACHE, ask, database, digest, known, load, material, process
from tools.galileo_source import inventory
import argparse
import json
import re


@lru_cache(None)
def evidence():
    units,lex=material()
    originals={r["line"]:r["source"] for r in inventory()}
    trace=load(CACHE/"source-slot-witnesses.json.gz")
    by=defaultdict(list)
    for u in units:
        for j,(t,a,b,lemma,pos,rel) in enumerate(trace.get(u["id"],[]),1):
            key=t.partition(":")[0]
            if key not in lex or key.startswith(("unta_","gal_label_")):continue
            if pos not in {"ADJ","ADV","NOUN","PROPN","VERB","NUM","X"}:continue
            raw=originals[u["sourceLine"]][a:b]
            if len(raw)<2 or not any(ch.isalpha() for ch in raw):continue
            if key.startswith("gal_name_") and raw.casefold().rstrip("s")==lex[key]["label"].casefold():continue
            # Different source lemmas can have been incorrectly collapsed to one native word.
            group=(key,lemma.casefold(),pos)
            line=originals[u["sourceLine"]]
            context=line[max(0,a-75):a]+"⟦"+raw+"⟧"+line[b:b+84]
            by[group].append((u["id"],j,context))
    return lex,by


def lexical_input(group,refs,lex):
    k,lemma,pos=group
    indices=sorted(set(round((len(refs)-1)*i/4) for i in range(5)))
    return [lemma,pos,lex[k]["label"],lex[k]["meaning"],[refs[i][2] for i in indices]]


SENSE_TASK="""You are a historical lexicographer comparing specific occurrences of Salusbury's 1661 Galileo with their assigned native dictionary sense. Each item lists parser lemma, possible part of speech, present English gloss, its actual dictionary definition, and source quotations with the intended original word in brackets ⟦ ⟧. Classify the highlighted word as used in the quotations. If the original meaning is adequately covered by the assigned definition, return an empty array for that item. A more specialized example in the inherited definition does not in itself require a new sense. If a different meaning, part of speech, referent or scientific concept actually occurs, return its plain, precise English label and short dictionary definition. Give one alternative for each DISTINCT necessary sense attested in these quotes. Don't list the already covered sense. Do not gloss the whole phrase unless the marked word is an idiom. For proper names distinguish the actual person, celestial body, or place. For a derived/plural/inflected occurrence give the underlying verb, noun or adjective, not an inflected paraphrase. A name incorrectly parsed as a common noun is a valid correction. If the assigned root is one component of a compound and expresses exactly its part, keep it. Return items in input order."""


def propose(items):
    sub=dict(type="object",properties={"label":{"type":"string"},"definition":{"type":"string"}},required=["label","definition"])
    schema=dict(type="object",properties={"items":dict(type="array",minItems=len(items),maxItems=len(items),items=dict(type="array",items=sub,maxItems=4))},required=["items"])
    out=ask(SENSE_TASK,"\n".join(str(i+1)+" "+json.dumps(v,ensure_ascii=False) for i,v in enumerate(items)),schema,len(items)*135)["items"]
    if any(not v['label'].strip() or not v['definition'].strip() for row in out for v in row):raise ValueError("empty lexical sense")
    return out


def groups(workers):
    lex,by=evidence()
    inputs=[lexical_input(g,refs,lex) for g,refs in sorted(by.items(),key=lambda x:-len(x[1]))]
    process("senses",[(digest(v),v) for v in inputs],propose,5,workers)


def choices(workers):
    lex,by=evidence()
    proposals=known(database(),"senses")
    gate=[]
    for g,refs in by.items():
        v=lexical_input(g,refs,lex)
        for alt in proposals[digest(v)]:
            row=[v,alt]
            gate.append((digest(row),row))
    process("distinct_senses",gate,distinguish,5,workers)
    approved=known(database(),"distinct_senses")
    todo=[]
    for g,refs in by.items():
        v=lexical_input(g,refs,lex)
        key=digest(v)
        if key not in proposals:raise ValueError("Sense inventory incomplete")
        alts=[a for a in proposals[key] if approved[digest([v,a])]]
        if not alts:continue
        options=[lex[g[0]]["meaning"]]+[a["definition"] for a in alts]
        for uid,j,context in refs:
            item=[context,options]
            todo.append((digest(item),item))
    process("sense_choice",todo,select,8,workers)


def distinguish(items):
    schema=dict(type="object",properties={"distinct":dict(type="array",items={"type":"boolean"},minItems=len(items),maxItems=len(items))},required=["distinct"])
    text=[]
    for i,(v,a) in enumerate(items,1):
        text.append(json.dumps([i,v[2],v[3],a["label"],a["definition"],v[4][:3]],ensure_ascii=False))
    result=ask("You are reviewing proposed dictionary corrections for Galileo. Each row gives old gloss and sense, proposed gloss and sense, and source contexts. Return true only if the highlighted original word actually has the proposed sense in at least one example AND it is meaningfully different from the old sense. Return false for synonyms that merely restate the existing sense, contextual illustrations of an already adequate sense, changes to a neighboring word, and inventions. An explicit old homonym (e.g. an arrow case for a pendulum's vibration) calls for a correction to the actual physical action.","\n".join(text),schema,len(items)*5+28)
    return result["distinct"]


def select(items):
    schema=dict(type="object",properties={"choices":dict(type="array",items={"type":"integer","minimum":0,"maximum":4},minItems=len(items),maxItems=len(items))},required=["choices"])
    text="\n".join(str(i)+". "+v[0]+" | "+" | ".join(str(j)+" "+s for j,s in enumerate(v[1])) for i,v in enumerate(items,1))
    out=ask("For each separate line choose the dictionary sense of the highlighted word ⟦ ⟧ in Salusbury’s Galileo. Read its actual context, not just the lexical label. 0 is the prior sense and can be correct. Return one number per line.",text,schema,4*len(items)+30)["choices"]
    if any(not 0<=j<len(v[1]) for j,v in zip(out,items,strict=True)):raise ValueError("unlisted sense")
    return out


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("phase",choices=["groups","choices"])
    p.add_argument("--workers",type=int,default=12)
    args=p.parse_args()
    (groups if args.phase=="groups" else choices)(args.workers)
