"""Choose between independently compiled readings of a particular source passage."""
import argparse
import json
import re
from collections import Counter
from functools import lru_cache
from tools.galileo_source import inventory,note_voice
from tools.galileo_candidates import CANDIDATES
from tools.galileo_review import CACHE, TAGS, TOKEN, ask, database, digest, known, literal, load, material, process


def norm(analysis):
    return " ".join(TOKEN.findall(analysis))


@lru_cache(maxsize=1)
def source_lines():
    return {r["line"]:r["source"] for r in inventory()}


def reading(analysis, lex):
    words=[]
    definitions={}
    for t in TOKEN.findall(analysis):
        key,_,ends=t.partition(":")
        e=lex.get(key)
        if not e:
            words.append(t)
            continue
        label=e["label"]
        words.append(label+(":"+ends if ends else ""))
        sense=e["meaning"].split('; "')[0]
        if sense.lower()!=label.lower() and not key.startswith(("unta_","gal_label_")):
            definitions[label]=sense[:125]
    return [" ".join(words),definitions]


def options(u,c,lex,repairs=()):
    from tools.galileo_revision import FIXED,MISREAD_IN_GALILEO
    basekeys={t.partition(":")[0] for t in TOKEN.findall(c["base"])}
    invalid={old.partition(":")[0] for _,old,_,why in c["contextual"] if
             old.partition(":")[0] in FIXED and old.partition(":")[0] not in basekeys and why.startswith("Contextual reading of")}
    invalid.update(MISREAD_IN_GALILEO-basekeys)
    # A prose-level comparison cannot undo a word-sense finding by choosing a
    # smooth gloss of the known wrong homonym in the archived construction.
    for _,old,replacement,why in c["contextual"]:
        k=old.partition(":")[0]
        if k in basekeys or not replacement or why.startswith("The source name"):continue
        e=lex.get(k,{})
        if e.get("pos") in {"noun","verb","adjective","modifier","adverb","proper","numeral"}:
            invalid.add(k)
    unique={}
    example_markers=len(re.findall(r"\bv\.\s*gr?\.",u["source"],re.I))
    printed_labels=Counter("gal_label_"+s.lower() for s in re.findall(r"\b[A-Z]{2,4}\b",u["source"]))
    source_numbers=Counter(re.findall(r"(?<![\w/])\d+(?![\w/])",u["source"]))
    def references(analysis):
        roots=[t.partition(":")[0] for t in TOKEN.findall(analysis)]
        labels=Counter(k for k in roots if k.startswith("gal_label_"))
        numbers=Counter(lex[k]["label"] for k in roots if k.startswith("unta_") and k in lex)
        return labels & printed_labels,numbers & source_numbers
    base_labels,base_numbers=references(c["base"]) if printed_labels or source_numbers else ({},{})
    for a in [c["base"],c["variant"],u["analysis"],*repairs]:
        if a and a!=c["base"] and (base_labels or base_numbers):
            labels,numbers=references(a)
            if base_labels-labels or base_numbers-numbers:continue
        if a and example_markers and c["base"].split().count("example")>=example_markers:
            if sum(t.partition(":")[0] in {"example","instance"} for t in TOKEN.findall(a))<example_markers:continue
        if (a==u["analysis"] and c["idioms"] and norm(a)!=norm(c["base"])):continue
        if a and not any(t.partition(":")[0] in invalid for t in TOKEN.findall(a)):
            unique.setdefault(norm(a),a)
    # Vary presentation order. The reader cannot identify the previous edition by option position.
    analyses=sorted(unique.values(),key=lambda a:digest([u["id"],norm(a)]))
    lines=[]; defs={}
    for a in analyses:
        line,meanings=reading(a,lex)
        # Keep definitions per option when two native words have the same English label.
        lines.append([line,{k:v for k,v in meanings.items() if k in defs and v!=defs[k]}])
        for k,v in meanings.items():defs.setdefault(k,v)
    a,b=u["sourceOffsets"]
    source=source_lines()[u["sourceLine"]]
    source_info=dict(reviewProtocol="single passage with quotation and substantive reading",english=u["source"],
                     speaker=u["speaker"],preceding=source[max(0,a-80):a],following=source[b:b+80],constructions=lines,definitions=defs)
    if voice:=note_voice(u):source_info["printedVoice"]=voice+"; speaker names the surrounding dialogue turn."
    return analyses,source_info


def judge(items):
    if len(items)>1:return [judge([item])[0] for item in items]
    item=items[0]
    excerpts=[m[0].strip() for m in re.finditer(r"(?:\S+\s*){1,7}",item["english"])]
    schema=dict(type="object",properties={
        "choice":dict(type="integer",minimum=1,maximum=len(item["constructions"])),
        "verdict":dict(type="string",enum=["adequate","repair"]),
        "anchor":dict(type="integer",minimum=1,maximum=len(excerpts)),
        "reason":dict(type="string",minLength=1,maxLength=225)},
        required=["choice","verdict","anchor","reason"])
    from tools.galileo_confirm import backtranslate,compare,polarity_gap
    clipped=dict(enumerate(excerpts,1))
    gaps=[n for n,(line,_) in enumerate(item["constructions"],1) if polarity_gap(item["english"],line)]
    evidence={**item,"excerpts":clipped}
    if gaps:evidence["polarityQuestion"]=("The English has an explicit negative. Check its force in choices "
        +", ".join(map(str,gaps))+", where there is no obvious negative marker. Locate an actual equivalent or mark repair.")
    data=json.dumps(evidence,ensure_ascii=False)
    prompt=("Choose the numbered native construction that most faithfully renders this English passage. "
            "Read its definitions and grammatical endings. Check agent, action, object, negation, modality, "
            "image, tone, scientific distinctions, quantities, and whose words these are. "
            "Read the marginal note and its speaker separately when present. The adjacent text is context. "
            "Do not complete a fragment or modernize an historical claim. Preserve genuine source damage and scan references. "
            "Native word order may differ, articles are optional, and a participle can express a relative clause. "
            "For adequate, briefly state in ordinary words what the chosen native passage actually says, with the "
            "particular object, contrast or qualification. For repair name the distortion or omission still present "
            "in the best option and the specific correction required. Cite the most relevant numbered source excerpt "
            "in anchor. Use about twelve words for the explanation, without praise or verdict formulas.")
    for trial in range(2):
        verdict=ask(prompt+"\n"+TAGS,data,schema,135)
        reason=verdict["reason"].strip()
        if reason and (trial or not re.search(
                r"captures? the essence|preserves? (?:the |its )?(?:logical structure|speaker.s logical structure)|"
                r"conveys? the substance of (?:the|this) (?:note|passage)|matches the English",reason,re.I)):
            verdict["anchor"]=excerpts[verdict["anchor"]-1]
            if verdict["verdict"]=="adequate" and verdict["choice"] in gaps:
                line,overrides=item["constructions"][verdict["choice"]-1]
                meanings={k:v for k,v in {**item["definitions"],**overrides}.items() if k in line}
                construction=[line,meanings]
                con=database()
                def cached(phase,value,reader):
                    key=digest(value)
                    hit=con.execute("select payload from readings where phase=? and stamp=?",(phase,key)).fetchone()
                    if hit:return json.loads(hit[0])
                    result=reader([value])[0]
                    con.execute("insert or ignore into readings values (?,?,?)",(phase,key,json.dumps(result,ensure_ascii=False)))
                    con.commit()
                    return result
                try:
                    blind=cached("selected_blind",construction,backtranslate)
                    check=dict(source=item["english"],speaker=item["speaker"],construction=construction,
                               reading=blind,excerpts=clipped,checkPolarity=True)
                    checked=cached("selected_comparison",check,compare)
                finally:con.close()
                if not checked["agrees"]:
                    verdict.update(verdict="repair",reason=checked["explanation"],anchor=excerpts[checked["excerpt"]-1])
            return [verdict]
        prompt+=" State what this construction asserts about the actual people, words or objects in this passage."
    raise ValueError("Empty editorial explanation")



def source_decision(u,c):
    direct=literal(u)
    if c["authored"]:
        return c["base"],c["authored"],"authored"
    if direct and norm(c["base"])==norm(u["analysis"]):
        return c["base"],direct["note"],"literal"
    return None


def unsettled_senses():
    """Passages for which the running lexical review could still change an option."""
    from tools.galileo_register_choices import match_input
    from tools.galileo_revision import Editor,table
    from tools.galileo_sense_review import evidence,lexical_input
    ed=Editor()
    lex,groups=evidence()
    con=database()
    proposed=known(con,"senses")
    checked=known(con,"distinct_senses")
    selected=known(con,"sense_choice")
    matched=known(con,"native_sense")
    authored={r[0] for r in table("galileo_dictionary_rulings.tsv")}
    con.close()
    pending=set()
    for group,refs in groups.items():
        data=lexical_input(group,refs,lex)
        alts=proposed.get(digest(data))
        if alts is None or any(digest([data,a]) not in checked for a in alts):
            pending.update(uid for uid,_,_ in refs)
            continue
        alts=[a for a in alts if checked[digest([data,a])]]
        if not alts:continue
        defs=[lex[group[0]]["meaning"]]+[a["definition"] for a in alts]
        matches=[match_input(ed,group,a) for a in alts]
        fixed=[digest((group[0],group[2],a["label"],a["definition"])) in authored for a in alts]
        for uid,_,context in refs:
            choice=selected.get(digest([context,defs]))
            if choice is None or (choice and not fixed[choice-1] and matches[choice-1][0]
                                  and digest(matches[choice-1][1]) not in matched):
                pending.add(uid)
    return pending


def run(partial=False,workers=12,settled=False):
    us,oldlex=material()
    pack=load(CACHE/"candidate-preview.json.gz" if partial else CANDIDATES)
    lex=oldlex|pack["lexicon"]
    unstable=unsettled_senses() if settled else set()
    todo=[]
    for u,c in zip(us,pack["units"],strict=True):
        assert c["id"]==u["id"]
        if not c["comparison"] or source_decision(u,c):continue
        if c["id"] in unstable:continue
        if settled and c["comparison"].get("action")=="amend" and not (c["variant"] or c["declinedVariant"]):continue
        analyses,v=options(u,c,lex)
        todo.append((digest(v),v))
    process("adjudication",todo,judge,1,workers)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--partial",action="store_true")
    parser.add_argument("--settled",action="store_true")
    parser.add_argument("--workers",type=int,default=12)
    args=parser.parse_args()
    run(args.partial,args.workers,args.settled)
