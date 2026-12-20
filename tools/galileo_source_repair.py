"""Repair disputed native readings by changing identified spans of their construction."""
import json
from tools.galileo_adjudicate import options,judge
from tools.galileo_recast import bank
from tools.galileo_review import TAGS,TOKEN,ask,database,digest,known,process


def request_edits(items):
    if len(items)!=1:raise ValueError("A disputed passage must be edited separately")
    item=items[0]
    stop=len(item["words"])+1
    span=dict(type="object",properties={
        "start":dict(type="integer",minimum=1,maximum=stop),
        "end":dict(type="integer",minimum=0,maximum=stop-1),
        "replacement":dict(type="string",maxLength=900)},
        required=["start","end","replacement"])
    schema=dict(type="object",properties={
        "edits":dict(type="array",items=span,maxItems=6),
        "evidence":dict(type="string",minLength=1,maxLength=245)},required=["edits","evidence"])
    prompt="""Edit one disputed passage in its own Vayrshemon construction notation. Compare the historical source directly with each native word and its endings. The stated issue could be mistaken. Preserve everything that is already licensed by the source. Amend a wrong sense, a missing argument or a misplaced inflection by replacing one or more numbered spans. Return base lexical words and grammatical codes in replacement. Reuse the exact supplied identifiers for names, quantities and figure letters. Empty replacement deletes a span. For an insertion before word n use start n and end n-1. Use ordered, non-overlapping spans, including punctuation where needed. You may replace a whole clause when its construction is substantially wrong. Do not add the surrounding text. If the present reading already preserves the quoted meaning, return no changes and cite the exact construction that carries it. Give brief, specific evidence about the source and the revised or retained construction."""
    return [ask(prompt+"\n"+TAGS,json.dumps(item,ensure_ascii=False),schema,470)]


def refine(pack,ed,builder,acc,lex,new_words,workers,rounds=3):
    index={u["id"]:(u,c) for u,c in zip(ed.units,pack["units"],strict=True)}
    con=database()
    for iteration in range(rounds):
        disputed={k:v for k,v in acc.items() if v["status"]!="accepted"}
        if not disputed:break
        work={}
        for uid,entry in disputed.items():
            u,_=index[uid]
            prior=entry["analysis"]
            changed=dict(u,analysis=prior,**ed.lang.compile(prior))
            aliases,tokens=bank(changed,lex)
            defs={w:lex[k]["meaning"][:130] for w,k in aliases.items()}
            a,b=u["sourceOffsets"]
            source=ed.source[u["sourceLine"]]
            item=dict(english=u["source"],speaker=u["speaker"],before=source[max(0,a-110):a],
                      following=source[b:b+110],issue=entry["reason"],previous=entry.get("revisionHistory",[])[-2:],
                      words=list(enumerate(tokens,1)),definitions=defs,
                      references={w:lex[k]["label"] for w,k in aliases.items() if w.startswith(("qty_","fig_","name_"))})
            work[uid]=changed,tokens,item
        process("source_span_edits",[(digest(v),v) for _,_,v in work.values()],request_edits,1,workers)
        proposed=known(con,"source_span_edits")
        comparisons={}
        for uid,(changed,tokens,v) in work.items():
            entry=acc[uid]
            proposal=proposed[digest(v)]
            cursor=0
            edited=[]
            try:
                for span in proposal["edits"]:
                    start,stop=span["start"]-1,span["end"]
                    if not cursor<=start<=stop<=len(tokens):raise ValueError("Span bounds overlap or are out of order")
                    edited.extend(tokens[cursor:start])
                    edited.extend(span["replacement"].split())
                    cursor=stop
                edited.extend(tokens[cursor:])
                result=entry["analysis"]
                if edited!=tokens:
                    result=builder.recast(changed,TOKEN.findall(result)," ".join(edited),lex)
                    for k in ed.lang.compile(result)["keys"]:
                        if k not in lex:lex[k]=new_words[k]=dict(ed.lang.lexicon[k],label=ed.lang.glosses.get(k,k))
            except (ValueError,KeyError,IndexError) as exc:
                entry.setdefault("revisionHistory",[]).append(dict(issue=entry["reason"],result=str(exc)))
                continue
            u,c=index[uid]
            analyses,item=options(u,c,lex,[entry["analysis"],result])
            item["editorialObservation"]=proposal["evidence"]
            comparisons[uid]=analyses,item
        process("adjudication",[(digest(v),v) for _,v in comparisons.values()],judge,1,workers)
        verdicts=known(con,"adjudication")
        for uid,(analyses,v) in comparisons.items():
            j=verdicts[digest(v)]
            entry=acc[uid]
            entry.setdefault("revisionHistory",[]).append(dict(issue=entry["reason"],disputedAnalysis=entry["analysis"],result=j["reason"],
                    editorialObservation=v["editorialObservation"]))
            entry.update(analysis=analyses[j["choice"]-1],reason=j["reason"],sourceAnchor=j["anchor"],
                         status="accepted" if j["verdict"]=="adequate" else "open",method="source span review")
        from tools.galileo_confirm import confirm
        confirm(ed,acc,lex,workers)
    con.close()
