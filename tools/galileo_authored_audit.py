"""Read the compiled individually edited passages for errors hidden by English stem labels."""
from collections import Counter
import json
import re
from tools.galileo_adjudicate import reading,source_lines
from tools.galileo_candidates import CANDIDATES
from tools.galileo_review import CACHE,TAGS,TOKEN,ask,database,digest,known,load,material,process
from tools.galileo_source import note_voice
from tools.galileo_working import save


def check(items):
    results=[]
    for item in items:
        words=item["nativeWords"]
        excerpts=item["excerpts"]
        phrase=dict(type="string",pattern=r"^[A-Za-z0-9][A-Za-z0-9'’/-]*( [A-Za-z0-9'’/-]+){0,7}$")
        schema=dict(type="object",properties={
            "incompatibleWord":dict(type="integer",minimum=0,maximum=len(words)),
            "sourceExcerpt":dict(type="integer",minimum=1,maximum=len(excerpts)),
            "dictionaryDenotation":phrase,"sourceDenotation":phrase},
            required=["incompatibleWord","sourceExcerpt","dictionaryDenotation","sourceDenotation"])
        prompt=("Check the individual lexical senses in the numbered nativeWords against the historical text. "
                "Choose a word number ONLY for a concrete conflict of denotation, such as a currency for "
                "'some', a clergyman for the zodiacal Lion, or a mathematical product for a political outcome. "
                "For a plausible ordinary, derived or figurative use, return zero. Articles may be omitted. "
                "Do not assess word order, smoothness or fragment boundaries. Select an actual source excerpt. "
                "In dictionaryDenotation and sourceDenotation give two short noun or verb phrases denoting the "
                "two meanings, such as 'the multiplication of quantities' and 'the outcome of a decision'. "
                "If there is no conflict, give the same short contextual meaning twice.")
        results.append(ask(prompt+"\n"+TAGS,json.dumps(item,ensure_ascii=False),schema,79))
    return results


def requests(package):
    old,lex=material()
    lex=lex|package["lexicon"]
    from tools.galileo_revision import Editor
    editor=Editor()
    for unit,candidate in zip(old,package["units"],strict=True):
        if not candidate["authored"]:continue
        a,b=unit["sourceOffsets"]
        line=source_lines()[unit["sourceLine"]]
        item=dict(english=unit["source"],speaker=unit["speaker"],preceding=line[max(0,a-80):a],
                  following=line[b:b+80],construction=reading(candidate["base"],lex))
        tokens=[t.partition(":")[0] for t in TOKEN.findall(candidate["base"]) if t.partition(":")[0] in lex]
        item["nativeWords"]={i:[k,lex[k]["label"],lex[k]["meaning"][:140]] for i,k in enumerate(tokens,1)}
        item["excerpts"]={i:m[0].strip() for i,m in enumerate(re.finditer(r"(?:\S+\s*){1,6}",unit["source"]),1)}
        witness=editor.print_readings.get(unit["id"])
        if witness:item["printedReading"]=witness["printed"]
        if voice:=note_voice(unit):item["sourceVoice"]=voice
        yield unit["id"],item


def inspect_word(items):
    results=[]
    phrase=dict(type="string",pattern=r"^[A-Za-z0-9][A-Za-z0-9'’/-]*( [A-Za-z0-9'’/-]+){0,8}$")
    schema=dict(type="object",properties={"licensed":dict(type="boolean"),
        "correspondingSourceMeaning":phrase},required=["licensed","correspondingSourceMeaning"])
    prompt=("Decide whether the ONE named native word can convey its own part of the source. Read its actual "
            "dictionary sense and the short native context to find the right correspondence. An inflection, "
            "ordinary metaphor, or same person with a historical name can be appropriate. The quotation may be "
            "fragmentary or contain a restored reading. Ignore other words. For example a household page used "
            "for a book leaf is unlicensed; both the surname of a named author and the scholarly title used of "
            "him are licensed in the relevant part of his title page. State the corresponding source meaning "
            "as a short phrase.")
    for item in items:
        results.append(ask(prompt,json.dumps(item,ensure_ascii=False),schema,63))
    return results


def audit(available=False,package=None):
    if package is None:package=load(CANDIDATES)
    work=dict(requests(package))
    if not available:process("authored_audit",[(digest(v),v) for v in work.values()],check,1,5)
    con=database()
    saved=known(con,"authored_audit")
    rows={}
    suspicious={}
    for uid,item in work.items():
        verdict=saved.get(digest(item))
        if verdict is None:
            if available:continue
            raise ValueError("Missing individual word check for "+uid)
        position=verdict["incompatibleWord"]
        if position:
            word=item["nativeWords"][position]
            suspect=dict(source=item["english"],nearbyNativeWords=[w[1] for i,w in item["nativeWords"].items() if abs(i-position)<=5],
                         word=word[1],definition=word[2])
            if "printedReading" in item:suspect["printedReading"]=item["printedReading"]
            suspicious[uid]=suspect
        rows[uid]=dict(english=item["english"],constructionDigest=digest(item["construction"]),
                       excerpt=item["excerpts"][verdict["sourceExcerpt"]],
                       questionedWord=item["nativeWords"].get(position),**verdict)
    process("authored_word_check",[(digest(v),v) for v in suspicious.values()],inspect_word,1,5)
    checks=known(con,"authored_word_check")
    con.close()
    for uid,item in suspicious.items():
        rows[uid]["wordCheck"]=checks[digest(item)]
    filename="authored-audit-in-progress.json.gz" if available else "authored-audit-findings.json.gz"
    save(CACHE/filename,rows)
    print(Counter("remaining" if not r.get("wordCheck",{}).get("licensed",True) else "supported" for r in rows.values()),flush=True)
    return rows


def reviewed(package):
    from tools.galileo_revision import table
    rows=audit(package=package)
    rulings={(uid,k):note for uid,k,note in table("galileo_authored_word_rulings.tsv")}
    unresolved={}
    for uid,row in rows.items():
        if row.get("wordCheck",{}).get("licensed",True):continue
        key=row["questionedWord"][0]
        decision=rulings.get((uid,key))
        if decision:row["editorialRuling"]=decision
        else:unresolved[uid]=row
    if unresolved:
        save(CACHE/"open-authored-words.json.gz",unresolved)
        raise ValueError(f"{len(unresolved)} individually authored word readings need a source decision")
    return rows


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--available",action="store_true")
    audit(parser.parse_args().available)
