"""Test a selected construction again when its first explanation is inconclusive."""
import json
import re
from tools.galileo_adjudicate import reading
from tools.galileo_review import TAGS,ask,database,digest,known,process


NEGATIVE=re.compile(r"\b(?:no|not|never|none|neither|nor|nothing|nobody|nowhere|without|cannot)\b|n['’]t\b",re.I)
NATIVE_NEGATIVE=re.compile(r":neg\b|\b(?:no|not|never|none|neither|nor|nothing|nobody|nowhere|without|cannot|"
                           r"lack|absent|absence|impossible|unable|deny|refuse|except|cease|invisible)\b",re.I)


def polarity_gap(source,line):
    return bool(NEGATIVE.search(source) and not NATIVE_NEGATIVE.search(line))


def echoes_source(explanation,source):
    words=lambda s:" ".join(re.findall(r"[\w’']+",s.casefold()))
    reason=words(explanation)
    return len(reason.split())>=4 and " "+reason+" " in " "+words(source)+" "


def inconclusive(entry,missing_negative=False,source=""):
    if entry["status"]!="accepted" or entry["method"] in {"literal","authored"}:return False
    if entry.get("confirmation",{}).get("analysis")==entry["analysis"] and (
            not missing_negative or entry["confirmation"].get("polarityChecked")):return False
    if any(attempt.get("disputedAnalysis")==entry["analysis"] for attempt in entry.get("revisionHistory",[])):
        return True
    reason=entry["reason"]
    return (missing_negative or echoes_source(reason,source) or bool(re.search(r":(?:pr|pa|fu|psv|imp|cv|pl|neg|inf)\b",reason))
        or not re.search(r"\w",entry.get("sourceAnchor") or "") or bool(re.search(
        r"\b(?:omits?|missing|fails? to|misleading|mistranslat\w*|incorrectly|misreads?|wrong sense)\b|"
        r"captures? the essence|preserves? (?:the |its )?(?:logical structure|speaker.s logical structure)|"
        r"(?:captures?|preserves?|conveys?) (?:the |its )?(?:general |overall |same )?(?:meaning|sense|substance|tone) of (?:the |this )?(?:original|text|passage|note|source)|"
        r"matches the English|the construction is adequate",reason,re.I)))


def backtranslate(items):
    schema=dict(type="object",properties={"reading":dict(type="string",minLength=1,maxLength=620)},required=["reading"])
    prompt=("Read the supplied Vayrshemon morpheme sequence using the supplied definitions. Give its literal "
            "English meaning, as a sentence or fragment. Preserve who does what, negation, qualifications, "
            "number and modal force. Give just the rendering. Do not guess a missing argument or clause.")
    return [ask(prompt+"\n"+TAGS,json.dumps(x,ensure_ascii=False),schema,160)["reading"] for x in items]


def compare(items):
    out=[]
    for x in items:
        schema=dict(type="object",properties={"agrees":dict(type="boolean"),
            "explanation":dict(type="string",minLength=1,maxLength=250),
            "excerpt":dict(type="integer",minimum=1,maximum=len(x["excerpts"]))},
            required=["agrees","explanation","excerpt"])
        prompt=("Compare the supplied English source with the selected native morphemes and the new literal "
                "reading. The rendering is fallible. Check the actual senses and inflections. Does the native "
                "construction make the same claim, question, concession, request or comparison, with the right "
                "referents? For disagreement name the exact change needed. For agreement identify a concrete "
                "relationship or choice of words. A fragment need only say its own part. Select the number of "
                "the source excerpt that supports your answer. Punctuation and articles may differ.")
        if x.get("checkPolarity"):
            prompt+=(" The source contains an explicit negative. The printed construction has no obvious negative "
                     "marker. Determine what the construction independently says. An affirmative existential "
                     "cannot translate a negative existential. Accept a different construction only if you can "
                     "identify the actual expression carrying the equivalent force, such as lack or absence.")
        result=ask(prompt+"\n"+TAGS,json.dumps(x,ensure_ascii=False),schema,145)
        if (x.get("checkPolarity") and re.match(r"there (?:is|are|was|were) no\b",x["source"],re.I)
                and re.search(r"\bthere (?:is|are|was|were)\b",x["reading"],re.I)
                and not NATIVE_NEGATIVE.search(x["reading"])):
            result.update(agrees=False,explanation="The independent reading asserts existence where the English denies it.")
        out.append(result)
    return out


def confirm(ed,decisions,lex,workers):
    todo={}
    gaps=set()
    for u in ed.units:
        entry=decisions.get(u["id"])
        if not entry or entry["method"] in {"authored","literal"}:continue
        previous=entry.get("confirmation",{})
        if previous and previous["analysis"]!=entry["analysis"]:
            entry.setdefault("revisionHistory",[]).append(dict(issue=previous["comparison"],result="The selected construction changed.",priorConfirmation=previous))
            del entry["confirmation"]
        elif previous and not previous["agrees"]:
            entry.update(status="open",reason=previous["comparison"])
        if entry["status"]!="accepted":continue
        gap=bool(NEGATIVE.search(u["source"])) and polarity_gap(u["source"],reading(entry["analysis"],lex)[0])
        if inconclusive(entry,gap,u["source"]):
            todo[u["id"]]=u
            if gap:gaps.add(u["id"])
    if not todo:return
    analyses={uid:reading(decisions[uid]["analysis"],lex) for uid in todo}
    process("selected_blind",[(digest(v),v) for v in analyses.values()],backtranslate,1,workers)
    con=database()
    translations=known(con,"selected_blind")
    checks={}
    for uid,u in todo.items():
        v=analyses[uid]
        snippets=[s[0].strip() for s in re.finditer(r"(?:\S+\s*){1,7}",u["source"])]
        checks[uid]=dict(source=u["source"],speaker=u["speaker"],construction=v,reading=translations[digest(v)],
                         excerpts=dict(enumerate(snippets,1)))
        if uid in gaps:checks[uid]["checkPolarity"]=True
    process("selected_comparison",[(digest(v),v) for v in checks.values()],compare,1,workers)
    compared=known(con,"selected_comparison")
    con.close()
    for uid,v in checks.items():
        j=compared[digest(v)]
        entry=decisions[uid]
        entry["confirmation"]=dict(analysis=entry["analysis"],previousReason=entry["reason"],
                                   independentReading=v["reading"],comparison=j["explanation"],agrees=j["agrees"],
                                   polarityChecked=uid in gaps)
        entry.update(reason=v["reading"] if j["agrees"] else j["explanation"],
                     sourceAnchor=v["excerpts"][j["excerpt"]],status="accepted" if j["agrees"] else "open")
