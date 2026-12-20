"""Rework material discrepancies that survive the first comparison of alternatives."""
from collections import Counter
from tools.galileo_adjudicate import *
from tools.galileo_candidates import Candidates, alternate_features
from tools.galileo_recast import for_editor, drafts
from tools.galileo_revision import Editor
from tools.galileo_working import save
import gzip
import re

RESOLVED=CACHE/"editorial-resolutions.json.gz"


def run(partial=False,workers=12,rounds=2):
    pack=load(CACHE/"candidate-preview.json.gz" if partial else CANDIDATES)
    ed=Editor()
    lex=ed.old|pack["lexicon"]
    ed.lang.lexicon.update(lex)
    ed.lang.glosses.update({k:v["label"] for k,v in lex.items()})
    ed.reg.occupied.update(e["form"].casefold() for e in lex.values())
    builder=object.__new__(Candidates)
    builder.ed=ed
    builder.lemma={}
    acc={}
    con=database()
    verdicts=known(con,"adjudication")
    if not partial:
        # A source correction made while the first selection is running may change
        # the candidate constructions. Compare the exact revised choices on entry.
        missing={}
        for u,c in zip(ed.units,pack["units"],strict=True):
            if source_decision(u,c):continue
            _,v=options(u,c,lex)
            h=digest(v)
            if h not in verdicts:missing[h]=v
        if missing:
            process("adjudication",list(missing.items()),judge,1,workers)
            verdicts=known(con,"adjudication")
    new_words={}
    pending={}
    for u,c in zip(ed.units,pack["units"],strict=True):
        assert u["id"]==c["id"]
        item=source_decision(u,c)
        if item:
            a,reason,method=item
            acc[u["id"]]=dict(analysis=a,status="accepted",reason=reason,method=method)
            continue
        aa,v=options(u,c,lex)
        j=verdicts.get(digest(v))
        if not j:
            if not partial:raise ValueError("Missing final comparison for "+u["id"])
            continue
        selected=aa[j["choice"]-1]
        acc[u["id"]]=dict(analysis=selected,status="accepted" if j["verdict"]=="adequate" else "open",reason=j["reason"],sourceAnchor=j.get("anchor"),method="adjudicated")
        if j["verdict"]=="repair":pending[u["id"]]=(u,c)
    from tools.galileo_confirm import confirm
    confirm(ed,acc,lex,workers)
    pending={u["id"]:(u,c) for u,c in zip(ed.units,pack["units"],strict=True)
             if u["id"] in acc and acc[u["id"]]["status"]=="open"}
    for n in range(rounds):
        work={}
        from tools.galileo_confirm import backtranslate
        revised={uid:reading(acc[uid]["analysis"],lex) for uid,(u,c) in pending.items()
                 if acc[uid]["analysis"]!=u["analysis"]}
        process("selected_blind",[(digest(v),v) for v in revised.values()],backtranslate,1,workers)
        blind_readings=known(con,"selected_blind")
        for uid,(u,c) in pending.items():
            entry=acc[uid]
            start=entry["analysis"]
            changed=dict(u,analysis=start,**ed.lang.compile(start))
            current_reading=blind_readings[digest(revised[uid])] if uid in revised else c["blind"]
            v=for_editor(changed,lex,current_reading,entry["reason"])
            if n:v["previous_attempt"]=entry.get("revisionHistory",[])[-1]["result"]
            work[uid]=(changed,v)
        phase="targeted_repair"
        process(phase,[(digest(v),v) for _,v in work.values()],drafts,2,workers)
        made=known(con,phase)
        comparisons={}
        for uid,(changed,v) in work.items():
            entry=acc[uid]
            try:
                a=builder.recast(changed,TOKEN.findall(changed["analysis"]),made[digest(v)],lex)
                compiled=ed.lang.compile(a)
                for k in compiled["keys"]:
                    if k not in lex:
                        lex[k]=new_words[k]=dict(ed.lang.lexicon[k],label=ed.lang.glosses.get(k,k))
            except (ValueError,KeyError,IndexError) as exc:
                entry.setdefault("revisionHistory",[]).append(dict(issue=entry["reason"],result=str(exc)))
                continue
            u,c=pending[uid]
            aa,v2=options(u,c,lex,[entry["analysis"],a])
            comparisons[uid]=(aa,v2)
        process("adjudication",[(digest(v),v) for _,v in comparisons.values()],judge,1,workers)
        now=known(con,"adjudication")
        for uid,(aa,v) in comparisons.items():
            j=now[digest(v)]
            ent=acc[uid]
            ent.setdefault("revisionHistory",[]).append(dict(issue=ent["reason"],disputedAnalysis=ent["analysis"],
                independentReading=work[uid][1]["independent_reading"],result=j["reason"]))
            ent.update(analysis=aa[j["choice"]-1],reason=j["reason"],sourceAnchor=j.get("anchor"),method="targeted repair",
                       status="accepted" if j["verdict"]=="adequate" else "open")
        confirm(ed,acc,lex,workers)
        pending={uid:x for uid,x in pending.items() if acc[uid]["status"]=="open"}
        if not pending:break
    if not partial and any(v["status"]=="open" for v in acc.values()):
        from tools.galileo_source_repair import refine
        refine(pack,ed,builder,acc,lex,new_words,workers)
    out=RESOLVED if not partial else CACHE/"resolutions-preview.json.gz"
    save(out,dict(readings=acc,lexicon=new_words,candidatesDigest=digest(pack)))
    print(dict(Counter(x["status"] for x in acc.values())),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--partial",action="store_true")
    p.add_argument("--workers",type=int,default=12)
    p.add_argument("--rounds",type=int,default=2)
    args=p.parse_args()
    run(args.partial,args.workers,args.rounds)
