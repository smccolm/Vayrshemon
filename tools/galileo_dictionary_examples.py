"""Check the English attestation for proposed public dictionary entries."""
import argparse
from collections import defaultdict
import json

from tools.galileo_candidates import CANDIDATES
from tools.galileo_review import CACHE,TOKEN,ask,database,digest,known,load,material,process


def provisional(key):
    return key.startswith(("gal_sense_","gal_rev_"))


def witnesses(package):
    old,lex=material()
    lex=lex|package["lexicon"]
    traces=load(CACHE/"source-slot-witnesses.json.gz")
    refs=defaultdict(dict)
    for u,c in zip(old,package["units"],strict=True):
        uid=u["id"]
        assert c["id"]==uid
        lo,_=u["sourceOffsets"]
        source=u["source"]
        trace=traces.get(uid,[])
        candidates={t.partition(":")[0] for a in [c["base"],c["variant"] or ""] for t in TOKEN.findall(a)}
        changed={i:words.split() for i,_,words,_ in c["contextual"]}
        for j,(tok,a,b,*_) in enumerate(trace,1):
            word=source[a-lo:b-lo]
            if not word.strip():continue
            for token in [tok,*changed.get(j,())]:
                k=token.partition(":")[0]
                if k not in candidates or not provisional(k):continue
                value=(word,source[max(0,a-lo-110):a-lo]+"⟦"+word+"⟧"+source[b-lo:b-lo+130])
                refs[k].setdefault(uid,value)
    for k,occ in sorted(refs.items()):
        # Citing different source spellings and settings helps discriminate homonyms.
        pool=sorted(occ,key=lambda uid:(len(occ[uid][1])<35,uid))
        sample=[]
        while pool and len(sample)<3:
            j=max(range(len(pool)),key=lambda i:(
                occ[pool[i]][0].casefold() not in {occ[s][0].casefold() for s in sample},
                min([abs(int(pool[i].split(".")[1])-int(s.split(".")[1])) for s in sample] or [0]),
                -i))
            sample.append(pool.pop(j))
        e=lex[k]
        item=dict(label=e["label"],partOfSpeech=e["pos"],definition=e["meaning"],
                  examples=[occ[uid][1] for uid in sample])
        yield k,sample,item


def assess(items):
    out=[]
    for item in items:
        n=len(item["examples"])
        entry=dict(type="object",properties={"fits":dict(type="boolean"),
                "reading":dict(type="string",minLength=1,maxLength=128)},required=["fits","reading"])
        schema=dict(type="object",properties={"examples":dict(type="array",items=entry,minItems=n,maxItems=n)},required=["examples"])
        prompt=("You are editing a dictionary of historical natural philosophy. For each highlighted word in its own "
                "English quotation, decide whether the stated dictionary entry actually describes that use. Inflected "
                "forms and spelling variants are legitimate. A noun derived from a verb may use that verb's sense. "
                "Check what the historian means in this sentence, especially historical measures, astronomical objects, "
                "proper names, material qualities, figures, and ordinary words with modern technical homonyms. "
                "Reject mere resemblance of the headword when the definition or referent is wrong. For each quotation "
                "give a short, concrete contextual reading of the highlighted expression; do not write an approval formula.")
        out.append(ask(prompt,json.dumps(item,ensure_ascii=False),schema,36*n+65)["examples"])
    return out


def read_usage(items):
    out=[]
    for item in items:
        n=len(item["examples"])
        entry=dict(type="object",properties={"usage":dict(type="string",minLength=1,maxLength=68),
                    "fits":dict(type="boolean")},required=["usage","fits"])
        schema=dict(type="object",properties={"examples":dict(type="array",items=entry,minItems=n,maxItems=n)},required=["examples"])
        prompt=("You are a historical lexicographer. For each bracketed expression, first give its local sense "
                "in two to seven plain English words, like 'tell a story' or 'arriving at the surface'. Give "
                "only the short gloss, without an introduction. Then mark whether that sense falls within the "
                "supplied definition. A relevant synonym or regular inflection fits. Distinguish physical, "
                "mathematical and rhetorical senses by the use in that quotation.")
        out.append(ask(prompt,json.dumps(item,ensure_ascii=False),schema,32*n+40)["examples"])
    return out


def settle_usage(items):
    out=[]
    schema=dict(type="object",properties={"usage":dict(type="string",minLength=1,maxLength=76),
                "fits":dict(type="boolean")},required=["usage","fits"])
    prompt=("Read the marked historical word in the English quotation. Two readers disagreed about its fit "
            "with the dictionary definition. Decide from the quotation yourself. Write a short English "
            "equivalent, as if substituting it into the sentence. Then say whether the given definition "
            "covers that use, allowing inflection and ordinary figurative extension where justified.")
    for item in items:
        out.append(ask(prompt,json.dumps(item,ensure_ascii=False),schema,58))
    return out


def results(package,complete=False):
    samples=list(witnesses(package))
    if complete:
        process("dictionary_examples",[(digest(item),item) for _,_,item in samples],assess,1,12)
        process("dictionary_usage",[(digest(item),item) for _,_,item in samples],read_usage,1,12)
    con=database()
    reviewed=known(con,"dictionary_examples")
    usages=known(con,"dictionary_usage")
    found=defaultdict(dict)
    disagreements={}
    for k,ids,item in samples:
        h=digest(item)
        if h not in reviewed:
            if complete:raise ValueError("Missing citation review for "+k)
            continue
        for i,(uid,example,verdict) in enumerate(zip(ids,item["examples"],reviewed[h],strict=True)):
            result=dict(**verdict,context=example,definition=item["definition"])
            if h in usages:
                usage=usages[h][i]
                result.update(reading=usage["usage"],firstAssessment=verdict["fits"],usageAssessment=usage["fits"])
                if usage["fits"]!=verdict["fits"]:
                    result["fits"]=False
                    disagreements[k,uid]=dict(headword=item["label"],definition=item["definition"],quotation=example)
            found[k][uid]=result
    if complete:
        process("dictionary_usage_dispute",[(digest(v),v) for v in disagreements.values()],settle_usage,1,12)
    settled=known(con,"dictionary_usage_dispute")
    for (k,uid),v in disagreements.items():
        answer=settled.get(digest(v))
        if answer:
            found[k][uid].update(fits=answer["fits"],reading=answer["usage"],disagreementSettled=True)
        elif complete:raise ValueError("A dictionary attestation is still disputed: "+k+" "+uid)
    con.close()
    return found


def run(partial=False):
    package=load(CACHE/"candidate-preview.json.gz" if partial else CANDIDATES)
    if not partial:
        readings=results(package,complete=True)
        print(len(readings),"definitions checked against their English witnesses",flush=True)
        return
    items=[(digest(item),item) for _,_,item in witnesses(package)]
    process("dictionary_examples",items,assess,1,12)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--partial",action="store_true")
    run(parser.parse_args().partial)
