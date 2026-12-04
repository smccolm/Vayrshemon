"""Bind passage comparisons and editorial dispositions to the reopened edition."""
import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import file_digest
import json
from pathlib import Path
import sqlite3

from tools.riemann_disputes import decisions as disputed_readings
from tools.riemann_local_comparison import CHECKS, digest
from tools.riemann_source import BOOK, CACHE, SOURCE, SOURCE_SHA, WORK
from tools.riemann_language import RES


def read_database(filename, table, control_name, result_column="result"):
    controls=json.loads((CHECKS/control_name).read_bytes())
    method=controls["method"]
    with sqlite3.connect(CACHE/filename,timeout=60) as db:
        rows=db.execute(f"SELECT id,source,gloss,{result_column} FROM {table} WHERE method=? ORDER BY rowid",(method,))
        return method,{(i,s,g):json.loads(value) for i,s,g,value in rows}


def literal_evidence():
    path=CHECKS/"literal-comparisons.jsonl.gz"
    if not path.exists():return {}
    with gzip.open(path,"rt",encoding="utf8") as f:
        return {(r["id"],r["sourceSha256"],r["glossSha256"]):r for r in map(json.loads,f)}


def revised_passive_evidence():
    path=CHECKS/"postnominal-predecessors.jsonl.gz"
    if not path.exists():return {}
    rules=defaultdict(list)
    for line in (RES/"postnominal-modifier-readings.tsv").read_text("utf8").splitlines():
        if not line or line.startswith("#"):continue
        i,offset,word,head_at,head,old,new,context,reason,h=line.split("|")
        rules[i].append((int(offset),word,int(head_at),head,old,new,reason,h))
    reliable={"retained on contextual reading","source and constructed reading agree",
              "matched lexical heads and grammatical roles","direct question resolved on contextual reading",
              "initial ambiguity resolved on direct contextual reading","source and construction agree on direct reading",
              "source recovered in competing readings and bidirectional comparison",
              "source and construction agree on contextual reading"}
    checked={}
    with gzip.open(path,"rt",encoding="utf8") as source:
        for r in map(json.loads,source):
            i=r["id"];old=r["predecessor"];s=r["source"];a=r["predecessorAnalysis"]
            assert digest(s)==old["sourceSha256"] and digest(a)==old["analysisSha256"]
            assert digest(r["predecessorGloss"])==old["glossSha256"]
            if old["disposition"] not in reliable:continue
            tokens=a.split();edits=[]
            for pos,word,k,head,before,after,reason,h in rules[i]:
                assert digest(s)==h and s[pos:pos+len(word)]==word and s[k:k+len(head)]==head
                assert before.endswith(":psv:cv") and after==before[:-2]+"m" and tokens.count(before)==1
                tokens[tokens.index(before)]=after
                edits.append(dict(head=head,word=word,sourceOffsets=[k,pos],reason=reason,before=before,after=after))
            final=digest(" ".join(tokens))
            assert rules[i] and final==r["reviewedOutputAnalysisSha256"],i
            checked[i,digest(s),final]=dict(priorDisposition=old["disposition"],priorGlossSha256=old["glossSha256"],changes=edits)
    return checked


def write_json(path,data):
    stage=path.with_suffix(".part")
    stage.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n","utf8")
    stage.replace(path)


def embedded_grammar(native_path):
    from tools.dampier_completion_audit import state_chunks
    from vayrshemon import language
    marker='"language":{"version":"1.0.0","objects":'
    decoder=json.JSONDecoder()
    with native_path.open(encoding="utf8") as stream:
        chunks=iter(state_chunks(json.load(stream)["stateEncoding"]))
    pending=""
    for block in chunks:
        pending+=block
        offset=pending.find(marker)
        if offset<0:
            pending=pending[-len(marker):]
            continue
        pending=pending[offset+len('"language":'):]
        while True:
            try:
                saved,_=decoder.raw_decode(pending)
                break
            except json.JSONDecodeError:
                pending+=next(chunks)
        embedded={r["id"]:r for r in language.dataset(saved)["grammar"] if r["id"].startswith("riemann.rule.")}
        reference=json.loads((RES/"grammar.json").read_bytes())["rules"]
        assert set(embedded)=={"riemann.rule."+k for k in reference}
        for k,v in reference.items():
            record=embedded["riemann.rule."+k]
            assert (record["label"],record["statement"])==(v["label"],v["rule"]),k
        return len(embedded)
    raise ValueError("Embedded language state missing")


def collect(final=False, queue_only=False, snapshot=None):
    with gzip.open(WORK/"ledger.json.gz","rt",encoding="utf8") as f:ledger=json.load(f)
    assert ledger["sourceSha256"]==SOURCE_SHA
    units=ledger["units"]
    methods={}
    methods["comparison"],primary=read_database("second-reader.sqlite3","evidence","second-reader-controls.json")
    methods["contextualComparison"],secondary=read_database("adjudication.sqlite3","decisions","adjudication-controls.json")
    for queue in ("context-first-comparison","context-from-direct"):
        folder=CACHE/queue
        controls=folder/"adjudication-controls.json"
        if not (folder/"adjudication.sqlite3").exists() or not controls.exists():continue
        calibration=json.loads(controls.read_bytes())
        assert calibration["method"]==methods["contextualComparison"] and all(c["matched"] for c in calibration["results"])
        with sqlite3.connect(folder/"adjudication.sqlite3",timeout=60) as db:
            for i,s,g,value in db.execute("SELECT id,source,gloss,result FROM decisions WHERE method=? ORDER BY rowid",(calibration["method"],)):
                secondary[i,s,g]=dict(**json.loads(value),trigger=queue)
    methods["independentReadingCheck"],choices=read_database("reading-choices.sqlite3","decisions","reading-choices-controls.json")
    for folder in ("recovered-reading-choices","current-reading-choices"):
        recovered=CACHE/folder
        if (recovered/"reading-choices.sqlite3").exists() and (recovered/"reading-choices-controls.json").exists():
            calibration=json.loads((recovered/"reading-choices-controls.json").read_bytes())
            assert calibration["method"]==methods["independentReadingCheck"] and all(c["matched"] for c in calibration["controls"])
            with sqlite3.connect(recovered/"reading-choices.sqlite3",timeout=60) as db:
                for i,s,g,value in db.execute("SELECT id,source,gloss,result FROM decisions WHERE method=? ORDER BY rowid",(calibration["method"],)):
                    choices[i,s,g]=dict(**json.loads(value),trigger="current source, contextual objection and blind reconstruction ("+folder+")")
    methods["reconstructionEntailment"],nli=read_database("reconstruction-entailment.sqlite3","comparisons","reconstruction-entailment-controls.json")
    direct={}
    if (CHECKS/"direct-comparison-controls.json").exists() and (CACHE/"direct-comparison.sqlite3").exists():
        methods["directContextReading"],direct=read_database("direct-comparison.sqlite3","decisions","direct-comparison-controls.json")
    alternatives={}
    if (CHECKS/"competing-readings-controls.json").exists() and (CACHE/"competing-readings.sqlite3").exists():
        methods["competingReadings"],alternatives=read_database("competing-readings.sqlite3","decisions","competing-readings-controls.json")
    literal=literal_evidence()
    passive=revised_passive_evidence()
    word_readings={}
    word_file=WORK/"Editorial review"/"ordered-word-comparisons.jsonl"
    if word_file.exists():
        for item in map(json.loads,word_file.read_text("utf8").splitlines()):
            assert digest(item["source"])==item["sourceSha256"] and digest(item["reviewedConstruction"])==item["analysisSha256"]
            word_readings[item["id"],item["sourceSha256"],item["analysisSha256"]]=item
    placing={}
    with (WORK/"Editorial review"/"placing-comparisons.jsonl").open(encoding="utf8") as f:
        for item in map(json.loads,f):
            assert digest(item["source"])==item["sourceSha256"] and digest(item["reviewedConstruction"])==item["analysisSha256"]
            placing[item["id"],item["sourceSha256"],item["analysisSha256"]]=item["reason"]
    carry={}
    with (WORK/"Editorial review"/"arithmetic-carry-comparisons.jsonl").open(encoding="utf8") as f:
        for item in map(json.loads,f):
            assert digest(item["source"])==item["sourceSha256"] and digest(item["reviewedConstruction"])==item["analysisSha256"]
            carry[item["id"],item["sourceSha256"],item["analysisSha256"]]=item["sourceReadings"]
    individual=disputed_readings()
    examined={(i,s,rec["reviewedOutputAnalysisSha256"]):rec for (i,s,_),rec in individual.items()
              if "reviewedOutputAnalysisSha256" in rec}
    progress=json.loads((WORK/"Editorial review"/"review-progress.json").read_bytes())
    fully_read={f"Chapter {n}" for n in progress["completeIndividualChapters"]} | {"Title","Contents"}
    counts=Counter();chapters=defaultdict(Counter);pending=[];records=[]
    for u in units:
        uid=u["id"];s=digest(u["source"]);g=digest(u["gloss"]);key=(uid,s,g)
        r=primary.get(key,{});a=secondary.get(key,{}).get("decision","")
        choice=choices.get(key,{}).get("answer","")
        tested=nli.get(key)
        assessment=r.get("assessment","")
        old_decision=individual.get(key,{})
        final_decision=examined.get((uid,s,digest(u["analysis"])))
        full_chapter_reading=(u["chapter"] in fully_read and
                u.get("individualReading",{}).get("analysisSha256")==digest(u["analysis"]))
        direct_answer=direct.get(key,{}).get("answer")
        passive_evidence=passive.get((uid,s,digest(u["analysis"])))
        competing=alternatives.get(key,{}).get("comparisons",[])
        recovered_source=len(competing)==2 and all(x["answer"]==x["sourcePosition"] for x in competing)
        independent_agreement=(tested and all(v.get("entailment",0)>=0.95 for v in tested.values()))
        word_review=word_readings.get((uid,s,digest(u["analysis"])))
        placing_reason=placing.get((uid,s,digest(u["analysis"])))
        carry_reading=carry.get((uid,s,digest(u["analysis"])))
        if carry_reading:
            disposition="source editor compared the arithmetic carry construction"
        elif placing_reason:
            disposition="source editor compared the placing construction"
        elif word_review:
            disposition="source editor compared the word or seed construction"
        elif final_decision:
            disposition="source editor verified the resulting construction"
        elif old_decision.get("decision")=="retain":
            disposition="editor considered this objection"
        elif old_decision.get("decision")=="revise":
            disposition="check requested revision"
        elif key in literal:
            disposition="matched lexical heads and grammatical roles"
        elif passive_evidence and not (r.get("operatorFinding","").startswith("!") or assessment.startswith("!") or
                a.startswith(("FIX","OPEN")) or choice.startswith("EDIT") or direct_answer=="N"):
            disposition="earlier whole reading with verified passive modifier correction"
        elif not r and a.startswith("KEEP"):
            disposition="direct question resolved on contextual reading" if direct_answer in {"N","U"} else "source and construction agree on contextual reading"
        elif not r and a.startswith(("FIX","OPEN")):
            disposition="editor to determine source reading"
        elif not r and full_chapter_reading and direct_answer not in {"N","U"}:
            disposition="source editor compared the complete chapter"
        elif not r and direct_answer=="Y":
            disposition="source and construction agree on direct reading"
        elif not r:
            disposition="awaiting backtranslation of a flagged reading" if direct_answer else "awaiting new comparison"
        elif r.get("operatorFinding","").startswith("!"):
            disposition="check operator finding"
        elif assessment.startswith("=") and not a.startswith(("FIX","OPEN")):
            disposition="source and constructed reading agree"
        elif a.startswith("KEEP") or choice.startswith("KEEP"):
            disposition="retained on contextual reading"
        elif choice.startswith("EDIT"):
            disposition="editor to check proposed change"
        elif a.startswith("OPEN"):
            disposition="editor to determine source reading"
        elif direct_answer=="Y" and assessment.startswith("?") and not a.startswith("FIX"):
            disposition="initial ambiguity resolved on direct contextual reading"
        elif recovered_source and independent_agreement and assessment.startswith("?") and not a.startswith("FIX"):
            disposition="source recovered in competing readings and bidirectional comparison"
        elif not a:
            disposition="awaiting contextual reading"
        else:
            disposition="awaiting independent reading check"
        counts[disposition]+=1;chapters[u["chapter"]][disposition]+=1
        inf=dict(id=uid,chapter=u["chapter"],sourceSha256=s,glossSha256=g,
                 analysisSha256=digest(u["analysis"]),nativeSha256=digest(u["text"]),
                 disposition=disposition)
        if word_review:
            inf["wordOrSeedReadings"]=word_review["sourceReadings"]
            inf["additionalConstructionRevisions"]=word_review["otherRevisions"]
        if r:
            assert (r["id"],r["sourceSha256"],r["glossSha256"])==key
            inf.update(independentEnglish=r["independentEnglish"],reconstructionModel=r.get("reconstructionModel"),comparison=assessment)
        if a:
            inf["contextualComparison"]=a
            if "trigger" in secondary[key]:inf["contextualReadingRoute"]=secondary[key]["trigger"]
        if choice:
            inf["independentReadingCheck"]=choice
            if "trigger" in choices[key]:inf["independentReadingRoute"]=choices[key]["trigger"]
        if carry_reading:inf["arithmeticCarryReadings"]=carry_reading
        if placing_reason:inf["placingConstruction"]=placing_reason
        if tested:inf["reconstructionEntailment"]=tested
        if direct_answer:inf["directContextReading"]=direct[key]
        if competing:inf["competingReadings"]=competing
        if u.get("individualReading"):inf["individualReading"]=u["individualReading"]
        if key in literal:inf["literalComparison"]=literal[key]
        if passive_evidence:inf["verifiedPassiveRevision"]=passive_evidence
        if old_decision:inf["sourceEditorReason"]=old_decision["reason"]
        if final_decision:
            inf["sourceEditorReason"]=final_decision["reason"]
            inf["examinedPredecessorGlossSha256"]=final_decision["initialGlossSha256"]
        if disposition in {"check requested revision","check operator finding","editor to check proposed change","editor to determine source reading"}:
            pending.append({**inf,"source":u["source"],"analysis":u["analysis"],"gloss":u["gloss"]})
        if not queue_only:records.append(inf)
    pending.sort(key=lambda x:(x["disposition"]!="check operator finding",not x.get("comparison","").startswith("!"),
                               len(x["source"]),x["id"]))
    summary=dict(sourceSha256=SOURCE_SHA,expectedPassages=len(units),chapterCount=sum(k.startswith("Chapter ") for k in chapters),
                 compared=len(units)-counts["awaiting new comparison"],classifications=dict(counts),methods=methods,
                 blindReconstructions=sum((u["id"],digest(u["source"]),digest(u["gloss"])) in primary for u in units),
                 chapters={ch:dict(c) for ch,c in chapters.items()})
    if final:
        if queue_only or pending or any(c for k,c in counts.items() if k.startswith("awaiting")):
            raise ValueError(f"Incomplete passage dispositions: {dict(counts)}")
        if summary["blindReconstructions"]!=len(records) or any("reconstructionEntailment" not in rec for rec in records):
            raise ValueError("Each final reading needs a blind reconstruction and a bidirectional comparison")
        tested=json.loads((WORK/"completion-report.json").read_bytes())
        assert tested["reopenedFourColumnsMatch"] and tested["alignedUnits"]==len(records)
        assert tested["sourceSha256"]==SOURCE_SHA and summary["chapterCount"]==299
        assert tested["chapterNumeralsAndDestinations"]==299
        assert [u["id"] for u in units]==[r["id"] for r in records]
        witness=CHECKS/"second-reader.jsonl.gz"
        with gzip.open(witness,"rt",encoding="utf8") as stream:
            header=json.loads(next(stream))
            assert header["method"]==methods["comparison"] and header["sourceSha256"]==SOURCE_SHA
            for independent,record in zip(map(json.loads,stream),records,strict=True):
                assert all(independent[k]==record[k] for k in ("id","sourceSha256","glossSha256","independentEnglish")),record["id"]
        with witness.open("rb") as stream:
            summary["blindReadingExportSha256"]=file_digest(stream,"sha256").hexdigest()
        for location,expected in ((SOURCE,SOURCE_SHA),(BOOK/tested["native"],tested["sha256"]),
                                  (WORK/"ledger.json.gz",tested["ledgerSha256"]),
                                  (RES/"lexicon.json",tested["lexiconSha256"]),
                                  (RES/"grammar.json",tested["grammarSha256"])):
            with location.open("rb") as stream:
                assert file_digest(stream,"sha256").hexdigest()==expected,location
        summary["nativeSha256"]=tested["sha256"]
        summary["bidirectionalReconstructionComparisons"]=sum("reconstructionEntailment" in r for r in records)
        summary["nativePages"]=tested["nativePages"]
        summary["chapterNumeralsAndDestinations"]=tested["chapterNumeralsAndDestinations"]
        summary["individuallyAnnotatedPassages"]=progress["individuallyRead"]
        summary["changedNativePassages"]=progress["changedNativePassages"]
        summary["ledgerSha256"]=tested["ledgerSha256"]
        summary["sharedLanguage"]={key:tested[key] for key in ("lexiconSha256","grammarSha256")}
        summary["sharedLanguage"]["embeddedGrammarRules"]=embedded_grammar(BOOK/tested["native"])
        summary["sharedLanguage"]["embeddedDefinitions"]=tested["language"]["embeddedDefinitionsVerified"]
        summary["provisionalSenses"]={key:progress[key] for key in ("originalProvisional","defined","retired","remainingProvisional")}
        destination=WORK/"Editorial review"/"passage-comparisons.jsonl.gz"
        with gzip.open(destination.with_suffix(".part"),"wt",encoding="utf8") as f:
            for row in records:f.write(json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\n")
        destination.with_suffix(".part").replace(destination)
        with destination.open("rb") as stream:
            summary["passageComparisonFileSha256"]=file_digest(stream,"sha256").hexdigest()
        write_json(WORK/"Editorial review"/"passage-comparison-summary.json",summary)
    elif snapshot:
        destination=CACHE/(snapshot+".jsonl.gz")
        with gzip.open(destination.with_suffix(".part"),"wt",encoding="utf8") as f:
            for row in records:f.write(json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\n")
        destination.with_suffix(".part").replace(destination)
    else:
        write_json(CACHE/"comparison-status.json",summary)
        write_json(CACHE/"current-reading-queue.json",pending)
    print("Compared",summary["compared"],"of",len(units),dict(counts),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--final",action="store_true")
    p.add_argument("--queue-only",action="store_true")
    p.add_argument("--snapshot")
    opts=p.parse_args()
    if opts.snapshot and not all(c.isalnum() or c in "-_" for c in opts.snapshot):
        p.error("A snapshot name may contain letters, numbers, hyphens and underscores")
    collect(opts.final,opts.queue_only,opts.snapshot)
