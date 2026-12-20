"""Propose clause-level editorial readings for passages with a source discrepancy."""
import json
import re
import time
from tools.galileo_review import *


def alphabetic(n):
    return (alphabetic(n//26-1) if n>=26 else "")+chr(97+n%26)


def bank(u,lex):
    aliases={}
    reverse={}
    converted=[]
    for index,t in enumerate(TOKEN.findall(u["analysis"])):
        key,colon,tags=t.partition(":")
        if key not in lex:
            converted.append(t)
            continue
        e=lex[key]
        if key not in reverse:
            if key.startswith("unta_"):label="qty_"+alphabetic(sum(k.startswith("unta_") for k in reverse))
            elif key.startswith("gal_label_"):label="fig_"+key[len("gal_label_"):]
            elif key in {"i","you","he","she","it","wepl","they","thou"}:label=key
            else:
                label=re.sub(r"[^a-z]+","_",re.sub(r"\([^)]*\)","",e["label"].lower())).strip("_")
                if e["pos"]=="proper":label="name_"+label
                if not label:label="term"
            if label in aliases:label+="_"+alphabetic(index)
            aliases[label]=key
            reverse[key]=label
        converted.append(reverse[key]+colon+tags)
    return aliases,converted


def for_editor(u,lex,reading,reason):
    aliases,analysis=bank(u,lex)
    special={alias:lex[k]['label'] for alias,k in aliases.items() if alias.startswith(("qty_","fig_","name_"))}
    return dict(speaker=u["speaker"],english=u["source"],old=" ".join(analysis),independent_reading=reading,
                possible_error=reason,special_words=special)


INSTRUCTION="""Write a corrected INTERLINEAR analysis of each supplied passage of Galileo. English in the 'english' field is authoritative; 'possible_error' and the independent reading are fallible. Preserve the exact sense, speaker, tone, qualifications and all the technical details of this passage alone, even if it is a fragment. Use the compact analysis language shown in 'old'. Do not write a fluent English paraphrase. Keep every accurate root and number or name identifier from that analysis. Fix false friends and grammatical mistakes. You may add simple lowercase English stem labels when a meaning was missing. Use meaningful labels such as visible_disk or motionless for a homograph. Keep literal punctuation and bracketed marginal notes. Preserve every qty_, fig_, and name_ identifier unless a name actually named a different person, or the original letter/number was plainly a misreading. The script compiler adds the inflections, so output lemmas with grammatical suffixes, not inflected English. Verb last where idiomatic, and postpositions after their complements. Articles are normally absent. Use :pr for present, :pa past, :fu future, :perf present perfect, :pp past perfect, :inf infinitive, :imp imperative, :cv concurrent action, :m attributive modifier, :pl plural, :a accusative, :d dative, :g genitive. Place :neg, :psv, :can, :may, :must, :should, :cond before tense. Examples: 'if the Earth should move' = 'earth move:cond:pr if'; 'I did not say that the stone rises' = 'i stone rise:pr that say:neg:pa'; 'the wheels are moved by the water' = 'wheel:pl water by move:psv:pr'. Differentiate an argument attributed to an adversary from the speaker's assent. A repeated word or rhetorical question is intentional. Return one complete analysis for each item in the supplied order."""


def drafts(items):
    schema=dict(type="object",properties={"analyses":dict(type="array",items={"type":"string"},minItems=len(items),maxItems=len(items))},required=["analyses"])
    out=ask(INSTRUCTION,"\n".join(json.dumps(v,ensure_ascii=False) for v in items),schema,len(items)*195)["analyses"]
    if any(not s.strip() for s in out):raise ValueError("empty proposed reading")
    return out


def run(follow,workers):
    units,lex=material(); bs=[digest(blind_input(u,lex)) for u in units]
    con=database()
    while True:
        b=known(con,"blind"); comparisons=known(con,"comparison"); done=known(con,"recast")
        pending=0;todo=[]
        for j,u in enumerate(units):
            if literal(u):continue
            back=b.get(bs[j])
            if not back:pending+=1;continue
            a=comparisons.get(digest(comparison_input(units,j,lex,back)))
            if not a:pending+=1;continue
            if a["action"]!="amend":continue
            data=for_editor(u,lex,back,a["reason"])
            if digest(data) not in done:todo.append((digest(data),data))
        if todo:process("recast",todo,drafts,3,workers)
        if not pending or not follow:break
        if not todo:time.sleep(15)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--follow",action="store_true");p.add_argument("--workers",type=int,default=8)
    args=p.parse_args();run(args.follow,args.workers)
