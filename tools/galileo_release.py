"""Freeze source-linked editorial decisions and compile the native manuscript ledger."""
import argparse
from collections import Counter
from hashlib import sha256
import gzip
import json
import re
from tools.galileo_adjudicate import norm,options,source_decision,reading
from tools.galileo_candidates import CANDIDATES
from tools.galileo_revision import Editor,table
from tools.galileo_review import ARCHIVE,CACHE,REVIEW,WORK,TOKEN,database,digest,known,load
from tools.galileo_source import BOOK,PUBLIC_BOOK,TITLE,SOURCE_SHA,note_voice,marginal_spans
from tools.galileo_working import save
from tools.galileo_resolution import RESOLVED


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def dictionary_evidence(ed,partial,source_table=None):
    from tools.galileo_register_choices import proposals
    if source_table is None:source_table=table("galileo_dictionary_rulings.tsv")
    rulings={stamp:(key,label,target,reason) for stamp,key,label,target,reason in source_table}
    evidence={}
    witnesses={}
    units={u["id"]:u for u in ed.units}
    for (uid,slot),group,proposal,context in proposals(complete=not partial):
        stamp=digest((group[0],group[2],proposal["label"],proposal["definition"]))
        if stamp not in rulings:continue
        key,label,target,reason=rulings[stamp]
        token,lo,hi,*_=ed.trace[uid][slot-1]
        assert token.partition(":")[0]==key
        entry=evidence.setdefault(stamp,dict(previousKey=key,previousMeaning=ed.old[key]["meaning"],
                  proposedLabel=label,proposedMeaning=proposal["definition"],target=target,
                  reason=reason,occurrences=[]))
        source=ed.source[units[uid]["sourceLine"]]
        entry["occurrences"].append(dict(passage=uid,slot=slot,sourceOffsets=[lo,hi],word=source[lo:hi],context=context))
        witnesses.setdefault(uid,[]).append([slot,stamp])
    if not partial:assert evidence.keys()==rulings.keys()
    return evidence,witnesses


def compile_ledger(units,fields,lex,numbers,status,alignment=None):
    from tools.galileo_working import Reading
    r=Reading()
    r.lang.lexicon.update(lex)
    r.lang.glosses.update({k:e["label"] for k,e in lex.items()})
    used=set()
    out=[]
    for u,selection in zip(units,fields,strict=True):
        assert selection["id"]==u["id"]
        a=selection["analysis"]
        c=r.lang.compile(a,initial=selection["initial"])
        assert c["text"].strip() and c["gloss"].strip()
        used.update(c["keys"])
        out.append(dict(u,analysis=a,**c))
    if any(k.startswith("gal_reading_") for k in used):
        raise ValueError("Unresolved lexical placeholders would enter manuscript")
    lex={k:lex[k] for k in sorted(used)}
    from tools.galileo_clause_groups import group_clauses
    save(WORK/"ledger.json.gz",dict(title=TITLE,sourceSha256=SOURCE_SHA,units=group_clauses(out,alignment),status=status))
    save(WORK/"used-vocabulary.json.gz",lex)
    save(WORK/"dictionary-additions.json",dict(entries={k:e for k,e in lex.items() if k.startswith("gal_")}))
    save(WORK/"unta-readings.json",{k:v for k,v in numbers.items() if k in used})
    return out


def freeze(partial=False):
    if BOOK.resolve()==PUBLIC_BOOK.resolve():
        raise ValueError("Freeze the review in a staging edition before native proof")
    pack=load(CACHE/"candidate-preview.json.gz" if partial else CANDIDATES)
    ed=Editor()
    decisionfile=CACHE/"resolutions-preview.json.gz" if partial else RESOLVED
    res=load(decisionfile) if decisionfile.exists() else {"readings":{},"lexicon":{}}
    if res["readings"] and res["candidatesDigest"]!=digest(pack):
        if not partial:raise ValueError("Decisions belong to a different set of native readings")
        res={"readings":{},"lexicon":{}}
    lex=ed.old|pack["lexicon"]|res["lexicon"]
    verdicts=known(database(),"adjudication")
    parallel=pack.get("parallelPassages",{})
    partners={**parallel,**{i:[m] for m,indexes in parallel.items() for i in indexes}}
    dictionary,witnesses=dictionary_evidence(ed,partial,pack.get("dictionaryRulings"))
    from tools.galileo_dictionary_examples import provisional,results
    attestations=results(pack,complete=not partial)
    authored_checks={}
    if not partial:
        from tools.galileo_authored_audit import reviewed
        authored_checks=reviewed(pack)
    rows=[];fields=[]
    for u,c in zip(ed.units,pack["units"],strict=True):
        assert u["id"]==c["id"]
        uid=u["id"]
        item=source_decision(u,c)
        if item:
            a,note,method=item
            chosen=dict(analysis=a,reason=note,method=method,status="accepted")
        elif uid in res["readings"]:chosen=res["readings"][uid]
        else:
            aa,v=options(u,c,lex)
            j=verdicts.get(digest(v))
            if j and j["verdict"]=="adequate":
                from tools.galileo_confirm import inconclusive,polarity_gap
                a=aa[j["choice"]-1]
                chosen=dict(analysis=a,reason=j["reason"],sourceAnchor=j.get("anchor"),method="adjudicated",status="accepted")
                if inconclusive(chosen,polarity_gap(u["source"],reading(a,lex)[0]),u["source"]):
                    chosen.update(status="open",method="pending independent comparison")
            elif partial:
                chosen=dict(analysis=c["base"],reason=(j or {}).get("reason","Source and construction await final comparison."),method="pending",status="open")
            else:raise ValueError("Unadjudicated passage "+uid)
        if not partial and (chosen["status"]!="accepted" or not c["blind"] or not c["comparison"]):raise ValueError("Unresolved source reading "+uid)
        a=chosen["analysis"]
        x,y=u["sourceOffsets"]
        row=ed.source[u["sourceLine"]]
        initial=x==0 or bool(re.search(r"[.!?]\s*$",row[:x]))
        fields.append(dict(id=uid,analysis=a,initial=initial))
        rows.append(dict(id=uid,chapter=u["chapter"],speaker=u["speaker"],noteVoice=note_voice(u),sourceLine=u["sourceLine"],sourceOffsets=[x,y],
                english=u["source"],previousNative=u["text"],previousGloss=u["gloss"],blindReading=c["blind"],
                sourceComparison=c["comparison"],lexicalFindings=c["contextual"],idioms=c["idioms"],authoredNote=c["authored"],
                dictionaryRulings=witnesses.get(uid,[]),parallelPassages=partners.get(uid,[]),alternativeDeclined=c["declinedVariant"],
                facsimileReading=ed.print_readings.get(uid),authoredWordCheck=authored_checks.get(uid),**chosen))
    REVIEW.mkdir(exist_ok=True,parents=True)
    status="literary review in progress" if partial else "literary review complete"
    final=compile_ledger(ed.units,fields,lex,pack["numbers"],status)
    edition_units=load(WORK/"ledger.json.gz")["units"]
    edition_ids={uid:u["id"] for u in edition_units for uid in u.get("sourcePassages",[u["id"]])}
    stored_lex=load(WORK/"used-vocabulary.json.gz")
    index={}
    with gzip.open(REVIEW/"passage-comparisons.jsonl.gz","wt",encoding="utf8") as f:
        for row,u in zip(rows,final,strict=True):
            uid=u["id"]
            row.update(editionUnit=edition_ids[uid],native=u["text"],gloss=u["gloss"],nativeChanged=row["previousNative"]!=u["text"])
            f.write(json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\n")
            accepted=set()
            if row["status"]=="accepted":
                for k in u["keys"]:
                    if not provisional(k):continue
                    check=attestations.get(k,{}).get(uid)
                    if check and check["fits"] or check is None and row["method"]=="authored":
                        accepted.add(k)
                for _,_,words,_ in row["lexicalFindings"]:
                    accepted.update(k for t in words.split() if (k:=t.partition(":")[0]) in u["keys"] and not provisional(k))
            index[uid]=dict(status=row["status"],approvedSenses=sorted(accepted),
                            attestedKeys=sorted({k for k in u["keys"] if k.startswith("gal_")}))
    save(REVIEW/"reading-index.json.gz",index)
    dictionary_file=REVIEW/"dictionary-rulings.json.gz"
    save(dictionary_file,dict(sourceSha256=SOURCE_SHA,rulings=dictionary))
    attest_file=REVIEW/"dictionary-attestations.json.gz"
    save(attest_file,dict(sourceSha256=SOURCE_SHA,entries=attestations))
    witness=load(WORK/"facsimile-register.json")
    damaged=[u for u in ed.units if "gal_illegibletext" in u["keys"]]
    unresolved=[dict(id=u["id"],english=u["source"],scanLeaf=227) for u in damaged if u["id"] not in ed.print_readings]
    assert not unresolved,unresolved
    second_witness=dict(library="Nagoya University Library",shelfmark="Hobbes I//248",
        catalogue="https://da.adm.thers.ac.jp/en/item/n003-20230901-00047",
        pdf="https://da.adm.thers.ac.jp/sites/default/files/pdf/thers/public/N003/NULWR-000047-001.pdf",
        sha256="1a12c14d045a991cc07aa9f7f5b96a153541417d6cb70783435666b97d1c8ef9",
        printedPageToPdfPage={"200":117,"268":153,"271":154,"279":158},
        primaryLeafToPrintedPage={"227":200,"296":268,"299":271,"307":279})
    checked_index={"gal.6979.002":{"printedPage":490,"targetLeaf":520},"gal.7469.003":{"printedPage":493,"targetLeaf":523}}
    save(REVIEW/"facsimile-readings.json",dict(source=witness["source"],sha256=witness["sha256"],
         corroboratingWitness=second_witness,indexReferencesRestoredFromTargetPages=checked_index,
         readings=[dict(id=row["id"],suppliedEnglish=row["english"],**row["facsimileReading"])
                   for row in rows if row["facsimileReading"]],quantitiesIndistinct=unresolved))
    # Durable publication input for a clean rebuild without the model or the review cache.
    save(REVIEW/"approved-constructions.json.gz",dict(status=status,sourceSha256=SOURCE_SHA,
        originalLedgerSha256=sha(ARCHIVE/"Working/ledger.json.gz"),units=fields,
        alignment=[u.get("sourcePassages",[u["id"]]) for u in edition_units],
        lexicon=stored_lex,numbers=load(WORK/"unta-readings.json")))
    summary=dict(edition=TITLE,status=status,method="Computer-assisted English reconstruction from the native morphological analysis and dictionary, comparison with Salusbury, editorial sense and clause corrections, and source adjudication of alternate constructions.",
        priorNativeSha256=sha(ARCHIVE/(ARCHIVE.name+".vay")),sourceSha256=SOURCE_SHA,passages=len(rows),alignedBlocks=len(edition_units),
        joinedBlocks=sum("sourcePassages" in u for u in edition_units),
        printedMarginalNotes=sum(map(len,marginal_spans().values())),
        passagesInMargins=sum(r["noteVoice"]=="Marginal note" for r in rows),
        passagesIncludingMargin=sum(r["noteVoice"]=="Includes a marginal note" for r in rows),
        passagesWithPrintReadings=len(ed.print_readings),indistinctQuantityPassages=len(unresolved),
        damagedWordReadings=sum(len(w.get("partialWords",[])) for w in ed.print_readings.values()),
        dictionaryRulings=len(dictionary),markedDictionaryOccurrences=sum(map(len,witnesses.values())),
        dictionaryRulingsSha256=sha(dictionary_file),
        dictionaryDefinitionsCompared=len(attestations),dictionaryCitationsCompared=sum(map(len,attestations.values())),
        dictionaryAttestationsSha256=sha(attest_file),
        accepted=sum(r["status"]=="accepted" for r in rows),open=sum(r["status"]!="accepted" for r in rows),
        blindReadings=sum(bool(r["blindReading"]) for r in rows),compared=sum(bool(r["sourceComparison"]) or r["method"]=="authored" for r in rows),
        nativePassagesChanged=sum(r["nativeChanged"] for r in rows),byMethod=dict(Counter(r["method"] for r in rows)),
        bySection={s:dict(passages=len(q),changed=sum(r["nativeChanged"] for r in q),accepted=sum(r["status"]=="accepted" for r in q))
            for s in dict.fromkeys(r["chapter"] for r in rows) if (q:=[r for r in rows if r["chapter"]==s])},
        comparisonFile="passage-comparisons.jsonl.gz",comparisonSha256=sha(REVIEW/"passage-comparisons.jsonl.gz"),
        ledgerSha256=sha(WORK/"ledger.json.gz"),constructionsSha256=sha(REVIEW/"approved-constructions.json.gz"))
    boundaries=CACHE/"reviewed-clause-boundaries.json"
    summary["parallelIndexReadings"]=sum(map(len,parallel.values()))
    summary["independentPolarityChecks"]=sum(bool((row.get("confirmation") or {}).get("polarityChecked")) for row in rows)
    summary["independentAuthoredWordChecks"]=len(authored_checks)
    if boundaries.is_file():
        source_order=[u["id"] for u in ed.units]
        following=dict(zip(source_order,source_order[1:]))
        readings=[dict(left=uid,right=following[uid],**item,
                       printedTogether=edition_ids[uid]==edition_ids[following[uid]])
                  for uid,item in load(boundaries)["readings"].items()]
        path=REVIEW/"clause-divisions.json.gz"
        save(path,dict(sourceSha256=SOURCE_SHA,readings=readings))
        summary.update(clauseBoundariesCompared=len(readings),clauseDivisionSha256=sha(path))
    (REVIEW/"passage-comparison-summary.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n","utf8")
    print({k:summary[k] for k in ["passages","compared","accepted","nativePassagesChanged","open"]},flush=True)


def rebuild():
    package=load(REVIEW/"approved-constructions.json.gz")
    assert package["sourceSha256"]==SOURCE_SHA and package["originalLedgerSha256"]==sha(ARCHIVE/"Working/ledger.json.gz")
    us=load(ARCHIVE/"Working/ledger.json.gz")["units"]
    alignment=package.get("alignment")
    if alignment is None:
        # The first checkpoints retained their partition in their verified ledger.
        ledger=WORK/"ledger.json.gz"
        assert sha(ledger)==load(REVIEW/"passage-comparison-summary.json")["ledgerSha256"]
        alignment=[u.get("sourcePassages",[u["id"]]) for u in load(ledger)["units"]]
    return compile_ledger(us,package["units"],package["lexicon"],package["numbers"],package["status"],alignment)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--partial",action="store_true")
    freeze(p.parse_args().partial)
