"""Consult inherited dictionary senses before assigning a new native lexical identity."""
from tools.galileo_revision import Editor,plain,relevant,table
from tools.galileo_sense_review import evidence,lexical_input
from tools.galileo_review import database,digest,known,process,ask
from collections import defaultdict
import json
import re


def proposals(complete=True):
    lex,groups=evidence()
    con=database()
    offered=known(con,"senses");checked=known(con,"distinct_senses")
    selected=known(con,"sense_choice")
    for g,refs in groups.items():
        item=lexical_input(g,refs,lex)
        options=offered.get(digest(item))
        if options is None:
            if complete:raise ValueError("incomplete sense inventory")
            continue
        approved=[]
        for v in options:
            h=digest([item,v])
            if h not in checked and complete:raise ValueError("unchecked sense")
            if checked.get(h):approved.append(v)
        if not approved:continue
        definitions=[lex[g[0]]["meaning"]]+[a["definition"] for a in approved]
        for uid,j,context in refs:
            stamp=digest([context,definitions])
            if stamp not in selected and complete:raise ValueError("unchecked occurrence")
            choice=selected.get(stamp)
            if choice:
                yield (uid,j),g,approved[choice-1],context


def matches(ed,old,alt,pos,source_lemma):
    # Compare each proposal against the same inherited and editor-authored
    # vocabulary. Roots allocated while compiling this book are not witnesses.
    if not hasattr(ed,"reference_labels"):
        ed.reference_labels={k:tuple(v) for k,v in ed.bylabel.items()}
        ed.reference_keys=frozenset(ed.lang.lexicon)
        ed.label_terms=defaultdict(list)
        for head,keys in ed.reference_labels.items():
            for token in relevant(head.replace("_"," ")):ed.label_terms[token].extend(keys)
    label=plain(alt["label"])
    terms=[label,label.removeprefix("to_")]
    if label.startswith("the_"):terms.append(label.removeprefix("the_"))
    if label.endswith("_motion"):terms+=["motion",label[:-7]]
    if label.endswith("_body"):terms+=["body"]
    terms.append(plain(source_lemma))
    possible=[]
    for t in terms:
        possible.extend(ed.reference_labels.get(t,()))
        mapped=ed.root(t,pos,alt["definition"]) if t in ed.reference_keys else None
        if mapped and mapped in ed.reference_keys:possible.append(mapped)
    possible=[k for k in dict.fromkeys(possible) if k!=old and k in ed.lang.lexicon]
    focus=relevant(alt["definition"])
    words=relevant(alt["label"])
    nearby={k for t in words for k in ed.label_terms[t] if k!=old}
    typ={"VERB":{"verb"},"NOUN":{"noun"},"PROPN":{"proper"},"ADJ":{"adj","adjective","modifier"},
         "ADV":{"adverb","adv"}}.get(pos)
    close=[]
    for k in nearby:
        e=ed.lang.lexicon[k]
        if typ and e.get("pos") not in typ:continue
        overlap=focus & relevant(e["meaning"])
        if len(overlap)<2:continue
        headwords=relevant(ed.lang.glosses.get(k,e.get("label",k)))
        close.append((len(overlap),len(headwords&words)/max(len(headwords|words),1),k))
    possible.sort(key=lambda k:(-len(focus & relevant(ed.lang.lexicon[k]["meaning"])),not k.startswith("gal_phy_"),k))
    for _,_,k in sorted(close,key=lambda x:(-x[0],-x[1],x[2])):
        if k not in possible:possible.append(k)
        if len(possible)>=8:break
    return possible[:8]


def match_input(ed,g,alt):
    candidates=matches(ed,g[0],alt,g[2],g[1])
    v=[alt["label"],alt["definition"],[ed.lang.lexicon[k]["meaning"][:200] for k in candidates]]
    return candidates,v


def pick(items):
    schema=dict(type="object",properties={"choices":dict(type="array",items={"type":"integer","minimum":0,"maximum":8},minItems=len(items),maxItems=len(items))},required=["choices"])
    text="\n".join(json.dumps([i,x[0],x[1],[[j,s] for j,s in enumerate(x[2],1)]],ensure_ascii=False) for i,x in enumerate(items,1))
    out=ask("For each separate proposed dictionary sense, find an existing definition with the same denotation and use. 0 means none; choose it when the available word would introduce a wrong sense or only names part of the meaning. Mere shared spelling is no reason to choose a word. Choose a positive number if a definition really covers the sense. Honor parts of speech and distinct proper names.",text,schema,6*len(items)+35)["choices"]
    if any(not 0<=j<=len(v[2]) for j,v in zip(out,items,strict=True)):raise ValueError("invalid dictionary option")
    return out


def run():
    ed=Editor(); seen=set(); items=[]
    ruled={row[0] for row in table("galileo_dictionary_rulings.tsv")}
    for site,g,alt,ctxt in proposals():
        sig=g[0],g[2],alt["label"],alt["definition"]
        if sig in seen or digest(sig) in ruled:continue
        seen.add(sig)
        cand,v=match_input(ed,g,alt)
        if cand:items.append((digest(v),v))
    process("native_sense",items,pick,8,12)


if __name__=="__main__":
    run()
