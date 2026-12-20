"""Check every archived and revised reading, the canonical rebuild and the shared examples."""
from collections import Counter
import gzip
import json
import re
from tools.astronomical_register import load_into
from tools.galileo_release import sha
from tools.galileo_review import ARCHIVE,REVIEW,WORK,load,material
from tools.galileo_source import BOOK,TITLE,SOURCE_SHA
from tools.galileo_working import Reading
from tools.galileo_title_page import edition_units


def check():
    prior,_=material()
    summaries=load(REVIEW/"passage-comparison-summary.json")
    pub=load(WORK/"completion-report.json")
    final=load(WORK/"ledger.json.gz")["units"]
    pack=load(REVIEW/"approved-constructions.json.gz")
    use=load(WORK/"used-vocabulary.json.gz")
    with gzip.open(REVIEW/"passage-comparisons.jsonl.gz","rt",encoding="utf8") as f:
        records=[json.loads(line) for line in f]
    chapters=Counter(r["chapter"] for r in prior)
    public=BOOK/(BOOK.name+".vay")
    assert pub["sha256"]==summaries["releasedNativeSha256"]==sha(public)
    assert summaries["priorNativeSha256"]==sha(ARCHIVE/(ARCHIVE.name+".vay"))
    assert summaries["sourceSha256"]==SOURCE_SHA and summaries["comparisonSha256"]==sha(REVIEW/"passage-comparisons.jsonl.gz")
    assert summaries["ledgerSha256"]==sha(WORK/"ledger.json.gz") and summaries["constructionsSha256"]==sha(REVIEW/"approved-constructions.json.gz")
    assert len(records)==len(prior)==len(pack["units"])==summaries["passages"]
    assert Counter(r["chapter"] for r in records)==chapters
    flat=[uid for f in final for uid in f.get("sourcePassages",[f["id"]])]
    assert flat==[u["id"] for u in prior]
    r=Reading()
    r.lang.lexicon.update(use)
    r.lang.glosses.update({k:e["label"] for k,e in use.items()})
    by={}
    for old,record,field in zip(prior,records,pack["units"],strict=True):
        assert old["id"]==record["id"]==field["id"]
        assert old["source"]==record["english"] and old["text"]==record["previousNative"] and old["gloss"]==record["previousGloss"]
        assert all(old[k]==record[k] for k in ("chapter","speaker","sourceLine","sourceOffsets"))
        if "noteVoice" in record:
            from tools.galileo_source import note_voice
            assert record["noteVoice"]==note_voice(old)
        assert field["analysis"]==record["analysis"] and record["reason"].strip()
        c=r.lang.compile(field["analysis"],initial=field["initial"])
        assert c["text"]==record["native"] and c["gloss"]==record["gloss"]
        assert record["nativeChanged"]==(record["native"]!=old["text"])
        if summaries["open"]==0:assert record["status"]=="accepted" and record["blindReading"] and record["sourceComparison"]
        if record.get("sourceAnchor"):assert record["sourceAnchor"] in record["english"]
        if detail:=record.get("authoredWordCheck"):
            from tools.galileo_adjudicate import reading
            from tools.galileo_review import digest
            assert detail["english"]==record["english"] and detail["excerpt"] in record["english"]
            assert detail["constructionDigest"]==digest(reading(field["analysis"],use))
            if q:=detail["questionedWord"]:
                assert q[0] in c["keys"] and (detail["wordCheck"]["licensed"] or detail["editorialRuling"].strip())
        by[record["id"]]=record
    from tools.galileo_review import TOKEN
    repeats=0
    for uid,row in by.items():
        if row["chapter"]!="Index":continue
        for other in row.get("parallelPassages",[]):
            margin=by[other]
            assert uid in margin["parallelPassages"] and row["status"]==margin["status"]=="accepted"
            note=re.fullmatch(r"\[Note:\s*(.*?)\]",margin["english"].strip(),re.I)
            assert note and re.findall(r"\w+",note[1].casefold())==re.findall(r"\w+",row["english"].casefold())
            wrapped=re.fullmatch(r"\[\s*note\s*:\s*(.*?)\s*\]",margin["analysis"],re.S)
            assert wrapped and TOKEN.findall(wrapped[1])==TOKEN.findall(row["analysis"]),(uid,other)
            repeats+=1
    assert repeats==summaries.get("parallelIndexReadings",0)
    if summaries["open"]==0:
        assert all(row.get("authoredWordCheck") for row in records if row["method"]=="authored")
        from tools.galileo_confirm import polarity_gap
        from tools.galileo_adjudicate import reading
        from tools.galileo_revision import MISREAD_IN_GALILEO
        wrong_senses=MISREAD_IN_GALILEO
        example_abbreviations=0
        figure_labels={e["label"] for k,e in use.items() if k.startswith("gal_label_")}
        printed_integers=printed_labels=duplicate_page_markers=0
        for row in records:
            stems=[t.partition(":")[0] for t in TOKEN.findall(row["analysis"])]
            assert not wrong_senses.intersection(stems),(row["id"],wrong_senses.intersection(stems))
            markers=len(re.findall(r"\bv\.\s*gr?\.",row["english"],re.I))
            assert sum(k in {"example","instance"} for k in stems)>=markers,row["id"]
            example_abbreviations+=markers
            if not row.get("facsimileReading"):
                source=row["english"]
                digits=Counter(int(s) for s in re.findall(r"(?<![\w/])\d+(?![\w/])",source))
                numbers=Counter(int(use[k]["label"]) for k in stems if k.startswith("unta_") and use[k]["label"].isdigit())
                if "gal_duplicatedpage" in stems and "〈1 page duplicate〉" in source:
                    numbers[1]+=1
                    duplicate_page_markers+=1
                assert not digits-numbers,(row["id"],digits-numbers)
                letters=Counter(x for x in re.findall(r"\b[A-Z]{2,4}\b",source) if x in figure_labels)
                native=Counter(use[k]["label"] for k in stems if k.startswith("gal_label_"))
                assert not letters-native,(row["id"],letters-native)
                printed_integers+=sum(digits.values())
                printed_labels+=sum(letters.values())
            if row["method"] in {"literal","authored"}:continue
            confirmed=row.get("confirmation")
            if confirmed:assert confirmed["agrees"] and confirmed["analysis"]==row["analysis"]
            if polarity_gap(row["english"],reading(row["analysis"],use)[0]):
                assert confirmed and confirmed.get("polarityChecked"),row["id"]
    for u in final:
        parts=[by[x] for x in u.get("sourcePassages",[u["id"]])]
        assert u["text"]==" ".join(x["native"] for x in parts)
        assert u["gloss"]==" · ".join(x["gloss"] for x in parts)
    assert summaries["nativePassagesChanged"]==sum(x["nativeChanged"] for x in records)
    if "dictionaryRulingsSha256" in summaries:
        path=REVIEW/"dictionary-rulings.json.gz"
        assert summaries["dictionaryRulingsSha256"]==sha(path)
        rulings=load(path)["rulings"]
        assert summaries["dictionaryRulings"]==len(rulings)
        expected=set()
        for stamp,entry in rulings.items():
            assert entry["reason"].strip() and entry["previousMeaning"].strip() and entry["target"].strip()
            for occurrence in entry["occurrences"]:
                uid,slot=occurrence["passage"],occurrence["slot"]
                old=by[uid]
                x,y=occurrence["sourceOffsets"]
                a,b=old["sourceOffsets"]
                assert a<=x<y<=b and old["english"][x-a:y-a]==occurrence["word"]
                expected.add((uid,slot,stamp))
        assert expected=={(row["id"],slot,stamp) for row in records for slot,stamp in row.get("dictionaryRulings",[])}
        assert len(expected)==summaries["markedDictionaryOccurrences"]
    if "dictionaryAttestationsSha256" in summaries:
        path=REVIEW/"dictionary-attestations.json.gz"
        assert sha(path)==summaries["dictionaryAttestationsSha256"]
        samples=load(path)["entries"]
        assert len(samples)==summaries["dictionaryDefinitionsCompared"]
        assert sum(map(len,samples.values()))==summaries["dictionaryCitationsCompared"]
        for key,entries in samples.items():
            for uid,item in entries.items():
                assert uid in by and isinstance(item["fits"],bool) and item["reading"].strip()
                assert item["context"].replace("⟦","").replace("⟧","") in by[uid]["english"]
    if "clauseDivisionSha256" in summaries:
        path=REVIEW/"clause-divisions.json.gz"
        assert summaries["clauseDivisionSha256"]==sha(path)
        parts=load(path)["readings"]
        assert len(parts)==summaries["clauseBoundariesCompared"]
        for part in parts:
            a,b=by[part["left"]],by[part["right"]]
            assert [a["english"],b["english"]]==part["english"]
            assert (a["editionUnit"]==b["editionUnit"])==part["printedTogether"]
    if "passagesWithPrintReadings" in summaries:
        witnesses=load(REVIEW/"facsimile-readings.json")
        from tools.galileo_source import ROOT
        assert sha(ROOT/witnesses["source"])==witnesses["sha256"]
        assert len(witnesses["readings"])==summaries["passagesWithPrintReadings"]
        for x in witnesses["readings"]:
            row=by[x["id"]]
            assert x["suppliedEnglish"]==row["english"] and row["method"]=="authored"
            assert all(x[k]==v for k,v in row["facsimileReading"].items())
            for word in x.get("partialWords",[]):
                left,right=word["sourceOffsets"]
                assert row["english"][left:right]==word["fragment"] and word["reading"].strip()
        assert all("gal_illegibletext" in by[x["id"]]["analysis"] for x in witnesses["quantitiesIndistinct"])
        if "corroboratingWitness" in witnesses:
            from tools.galileo_review import CACHE
            from tools.unta_language import semantic_key
            w=witnesses["corroboratingWitness"]
            cached=CACHE/"Nagoya-NULWR-000047-001.pdf"
            if cached.is_file():assert sha(cached)==w["sha256"]
            for i,ref in witnesses["indexReferencesRestoredFromTargetPages"].items():
                assert by[i]["analysis"]==semantic_key(ref["printedPage"],notation="digits")
            for i,n,d in [("gal.3685.026",1000,1056),("gal.4898.001",5113294,5800000),("gal.4964.006",90,436)]:
                reference=" ".join([semantic_key(n,notation="digits"),"part","from",semantic_key(d,notation="digits"),"equal","part"])
                assert reference in by[i]["analysis"]
    reg=REVIEW/"Astronomical register"
    shared=load(reg/"lexicon.json")["entries"]
    rules=load(reg/"grammar.json")["rules"]
    lookup={x["id"]:x for x in final}
    examples=0
    for k,e in shared.items():
        assert not k.startswith(("unta_","gal_label_","gal_reading_"))
        assert all(e[field]==use[k][field] for field in ("form","roman","pos","meaning","label"))
        for uid in e["passages"]:assert k in lookup[uid]["keys"]
        x=e["example"];u=lookup[x["passage"]]
        assert x["native"]==u["text"] and x["english"]==u["source"] and x["gloss"]==u["gloss"] and k in u["keys"]
        examples+=1
    from tools.editorial_language import EditorialLanguage
    from tools.galileo_source import ROOT
    clean=EditorialLanguage(ROOT/"data/language/later-dramatic-0.13")
    from tools.mathematical_register import load_into as mathematical
    mathematical(clean)
    assert load_into(clean,reg)==load_into(clean,reg)==rules
    assert all(clean.lexicon[k]["form"]==e["form"] for k,e in shared.items())
    manifest=load(reg/"manifest.json")
    assert manifest["editionLedgerSha256"]==sha(WORK/"ledger.json.gz")
    assert all(sha(reg/p)==h for p,h in manifest["files"].items())
    if (reg/"dictionary-search.js").is_file():
        from tools.galileo_portal import search_script
        assert (reg/"dictionary-search.js").read_text("utf8")==search_script(shared)
        from html.parser import HTMLParser
        class RegisterIndex(HTMLParser):
            def __init__(self):
                super().__init__()
                self.articles=[]
            def handle_starttag(self,tag,attrs):
                if tag=="article":self.articles.append(dict(attrs)["id"])
        index=RegisterIndex()
        index.feed((reg/"Open the Galileo register.html").read_text("utf8"))
        ids=set(shared)|{"grammar-"+k for k in rules}
        assert len(index.articles)==len(ids) and set(index.articles)==ids
    receipt=dict(title=TITLE,sourceSha256=SOURCE_SHA,nativeSha256=sha(public),priorPassages=len(prior),
        alignedBlocks=len(edition_units(final)),reviewedAlignedBlocks=len(final),sourceOrderMatches=True,archivedTextMatchedAndRevisedConstructionsRecompiled=True,
        accepted=summaries["accepted"],open=summaries["open"],nativePassagesChanged=summaries["nativePassagesChanged"],
        sharedEntries=len(shared),citedExamplesVerified=examples,grammarRules=len(rules),doubleImportVerified=True)
    if summaries["open"]==0:
        receipt.update(printedExampleAbbreviationsVerified=example_abbreviations,verifiedExcludedMisreadings=sorted(wrong_senses))
        receipt["transcriptionReferencesVerified"]=dict(decimalIntegerOccurrences=printed_integers,
            multiLetterDiagramLabels=printed_labels,onePageDuplicateMarkers=duplicate_page_markers,
            scope="Supplied English outside the passages with separate facsimile readings. Fractions are treated by the numerical and facsimile checks.")
    (REVIEW/"review-verification.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n","utf8")
    return receipt


if __name__=="__main__":
    print(check())
