"""Reconcile each original provisional sense and each source-aligned edition unit."""
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
import re

from tools.riemann_review_workbench import FIRST, baseline
from tools.riemann_editorial import ARGUMENT_KEYS, PACKAGE, PRIMITIVE_KEYS, UP_TO, ZERO_KEYS, argument_witnesses, finite_predicates, passage_readings, power_expression_readings, predicate_role_readings, prime_to_witnesses, redirects, restore_finite_predicates, reviewed_definitions, sense_witnesses
from tools.riemann_source import SOURCE_SHA, WORK
from tools.riemann_disputes import decisions as source_editor_decisions

REVIEW = WORK / "Editorial review"


def digest(text):
    return sha256(text.encode("utf8")).hexdigest()


def save(name, result):
    REVIEW.mkdir(parents=True, exist_ok=True)
    target = REVIEW / name
    stage = target.with_suffix(".tmp")
    stage.write_text(json.dumps(result, ensure_ascii=False, indent=1)+"\n", "utf8")
    stage.replace(target)


def audit(units=None):
    if units is None:
        with gzip.open(WORK/"ledger.json.gz","rt",encoding="utf8") as f:
            units = json.load(f)["units"]
    archived = baseline()
    old = json.loads((FIRST.parents[1]/"mathematical-prose/lexicon.json").read_bytes())["entries"]
    current = json.loads((PACKAGE/"lexicon.json").read_bytes())["entries"]
    assert current == json.loads((WORK/"dictionary-additions.json").read_bytes())["entries"]
    assert all(v["status"] in ("authored","reviewed") for v in current.values())
    assert not (set(redirects()) & current.keys())
    old_units = {u["id"]:u for u in archived}
    by_id = {u["id"]:u for u in units}
    reviewed = passage_readings()
    assert reviewed.keys()<=by_id.keys()
    assert list(old_units)==list(by_id) and len(old_units)==len(units)==len(archived)
    children=defaultdict(set)
    counts=Counter()
    refs=defaultdict(list)
    current_usage=set()
    for k,v in old.items():
        for component in v["derivationKeys"]:
            children[component].add(k)
    chapters=defaultdict(Counter)
    for a,b in zip(archived, units,strict=True):
        uid=a["id"]
        assert (a["source"],a["sourceOffsets"],a["sourceParagraph"],a["kind"],a["chapter"]) == (
            b["source"],b["sourceOffsets"],b["sourceParagraph"],b["kind"],b["chapter"]), uid
        stat=chapters[b["chapter"]]
        stat["passages"]+=1
        stat["changedNative"]+=int(a["text"]!=b["text"])
        stat["changedAnalysis"]+=int(a["analysis"]!=b["analysis"])
        if "individualReading" in b:
            r=reviewed[uid]
            assert r["sourceSha256"]==digest(a["source"]) and r["originalAnalysis"]==a["analysis"]
            assert b["individualReading"]=={
                "analysisSha256":digest(r["analysis"]),"decision":r["decision"]
            },uid
            stat["individuallyRead"]+=1
            stat["individualRevisions"]+=int(r["decision"]=="revise")
        for k in set(a["keys"]):
            counts[k]+=1
            if len(refs[k])<4:refs[k].append(uid)
        current_usage.update(b["keys"])
    assert not (set(redirects())&current_usage)
    assert not any(k in redirects() for e in current.values() for k in e["derivationKeys"])
    definitions=reviewed_definitions()
    decisions={}
    for k,e in sorted(old.items()):
        if e["status"]!="working-sense":continue
        found=set()
        search={k}
        witnesses=list(refs[k])
        while not witnesses and search:
            found.update(search)
            search={d for parent in search for d in children[parent]}-found
            witnesses=list(dict.fromkeys(uid for d in sorted(search) for uid in refs[d]))
        assert witnesses,(k,"missing source witness")
        d=dict(originalLabel=e["label"], directPassages=counts[k],
               citedPassages=[dict(id=uid,source=old_units[uid]["source"]) for uid in witnesses[:4]])
        if not counts[k]:d["throughDerivatives"]=sorted(search)
        if k in redirects():
            replacement,reason=redirects()[k]
            # Record the complete replacement construction for every retired-key use,
            # including the five modal and two uses/use ambiguities.
            d.update(decision="retire",replacement=replacement,reason=reason,
                     occurrences=[dict(id=u["id"],correctedAnalysis=by_id[u["id"]]["analysis"])
                                  for u in archived if k in u["keys"]])
        else:
            assert current[k]["status"]=="reviewed" and current[k]["meaning"]==definitions[e["label"]]
            d.update(decision="define",definition=current[k]["meaning"],native=current[k]["roman"])
        decisions[k]=d
    assert len(decisions)==1347 and sum(d["decision"]=="retire" for d in decisions.values())==19
    save("sense-decisions.json",dict(sourceSha256=SOURCE_SHA,originalProvisional=1347,decisions=decisions))
    complete=[int(k.split()[1]) for k,c in chapters.items() if k.startswith("Chapter ") and c["individuallyRead"]==c["passages"]]
    constructions = {}
    surfaces = {"argument": ("argument", "arguments"), "prime to": ("prime to",), "primitive": ("primitive", "primitives"), "zero": ("zero", "zeros")}
    for name, witnesses in (("argument", argument_witnesses()), ("prime to", prime_to_witnesses()), ("primitive", sense_witnesses("primitive-readings.tsv")), ("zero", sense_witnesses("zero-readings.tsv"))):
        totals = Counter()
        for uid, rows in witnesses.items():
            unit = by_id[uid]
            analysis = unit["analysis"]
            expected = Counter()
            for a, b, sense, checksum in rows:
                text = unit["source"]
                assert checksum == digest(text)
                assert text[a:b].lower() in surfaces[name]
                expected[sense] += 1
            if name=="argument":
                for sense, count in expected.items():
                    assert unit["keys"].count(ARGUMENT_KEYS[sense]) >= count, (uid, sense)
            elif name=="zero":
                for sense, count in expected.items():
                    assert unit["keys"].count(ZERO_KEYS[sense]) >= count, (uid, sense)
            elif name=="primitive":
                for sense, count in expected.items():
                    selected = unit["keys"].count(PRIMITIVE_KEYS[sense])
                    if sense=="char":
                        selected += unit["keys"].count("math_primitive_character")
                    assert selected >= count, (uid, sense)
            else:
                assert unit["keys"].count("math_coprime") >= expected["coprime"], (uid, expected)
                powers = analysis.count("math_prime math_raised_to") + analysis.count("math_prime math_raise:psv:m to") + len(re.findall(r"\bmath_power(?::[a-z]+)* with math_base math_prime\b",analysis)) + analysis.count("math_power of math_prime of math_exponent")
                assert powers >= expected["power"], (uid, expected, analysis)
            totals.update(expected)
        constructions[name] = dict(totals)
    named_subtractions={}
    for line in (PACKAGE/"named-arithmetic-readings.tsv").read_text("utf8").splitlines():
        if not line or line.startswith("#"):continue
        uid,operator,checksum,phrase=line.split("|")
        if operator=="subtractive less":
            unit=by_id[uid]
            assert checksum==digest(unit["source"]) and phrase.startswith("math_difference of ") and phrase in unit["analysis"],uid
            named_subtractions[uid]=phrase
    for name, filename in (("integer offset","integer-offset-readings.tsv"),("reduction","reduction-readings.tsv"),
                           ("subtractive less","subtraction-readings.tsv")):
        totals = Counter()
        for uid, rows in sense_witnesses(filename).items():
            unit = by_id[uid]
            expected = Counter()
            for a, b, sense, checksum in rows:
                assert checksum == digest(unit["source"]) and 0 <= a < b <= len(unit["source"]), uid
                expected[sense] += 1
            selected = {"increment":"math_steps_above","decrement":"math_steps_below","comparison":"math_less_than",
                        "rewrite":"math_equivalent_reduction","quotient":"math_pass_to_the_quotient",
                      "modulus":"math_reduction_modulus","diminish":"damei_lessen",
                      "binary":"math_minus","postfix":"math_minus"}
            for sense, count in expected.items():
                if uid == "rh.0566.06" and sense == "decrement":
                    assert "math_integer math_minus unta_cardinal_b_over_b" in unit["analysis"]
                elif sense=="postfix" and "math_steps_below" in unit["keys"]:
                    assert "unta_cardinal_b_over_b math_steps_below this size" in unit["analysis"], uid
                elif uid=="rh.4139.04" and sense=="binary":
                    assert "math_raised_to math_difference of math_index and math_rank" in unit["analysis"],uid
                elif uid=="rh.5358.09" and sense=="binary":
                    assert "math_reciprocal of math_difference of math_prime and unta_cardinal_b_over_b" in unit["analysis"],uid
                elif sense=="binary" and uid in named_subtractions:
                    assert unit["analysis"].count(named_subtractions[uid])+unit["keys"].count("math_minus")>=count,uid
                else:
                    assert unit["keys"].count(selected[sense]) >= count, (uid,sense,unit["analysis"])
            totals.update(expected)
        constructions[name] = dict(totals)
    for name,file in (("up to","up-to-readings.tsv"),("power complement","power-complements.tsv")):
        counts=Counter()
        for uid,rows in sense_witnesses(file).items():
            unit=by_id[uid]
            assert all(unit["source"][a:b].lower()==("up to" if name=="up to" else "to") and h==digest(unit["source"])
                       for a,b,_,h in rows), uid
            senses=Counter(s for _,_,s,_ in rows)
            if name=="power complement":
                assert unit["analysis"].count("math_raised_to")+len(re.findall(r"\bmath_power(?::[a-z]+)* with math_base\b",unit["analysis"]))>=senses["exponent"],uid
            else:
                for sense,count in senses.items():
                    if sense in UP_TO:
                        assert unit["keys"].count(UP_TO[sense])>=count,uid
            counts.update(senses)
        constructions[name]=dict(counts)
    counts = Counter()
    for uid, rows in sense_witnesses("one-readings.tsv").items():
        unit = by_id[uid]
        for a,b,sense,h in rows:
            assert unit["source"][a:b].lower()=="one" and digest(unit["source"])==h,uid
            if sense=="human":
                assert "one" in unit["keys"],uid
            elif sense=="anaphor" and uid not in reviewed:
                assert "math_one_of_the_stated_kind" in unit["keys"],uid
            counts[sense]+=1
    constructions["one after a potential modifier"]=dict(counts)
    counts=Counter()
    for uid, rows in predicate_role_readings().items():
        unit=by_id[uid]
        for a,w,old,new,reading,h in rows:
            assert unit["source"][a:a+len(w)]==w and digest(unit["source"])==h,uid
            if uid=="rh.0851.13":
                assert "every math_element" in unit["analysis"] and "unta_times_b_over_b math_count:gn" in unit["analysis"],uid
            else:
                assert new in unit["analysis"],(uid,new,unit["analysis"])
            counts[reading]+=1
    constructions["predicate role and shared force"]=dict(counts)
    counts=Counter()
    for uid,rows in power_expression_readings().items():
        unit=by_id[uid]
        for a,b,sense,h,old,new in rows:
            assert unit["source"][a:b].lower()=="to" and digest(unit["source"])==h,uid
            if sense=="exponent":
                assert "math_raised_to" in unit["analysis"] or re.search(r"\bmath_power(?::[a-z]+)* with math_base\b",unit["analysis"]),uid
            counts[sense]+=1
    constructions["additional power expressions"]=dict(counts)
    counts=Counter()
    for uid,rows in finite_predicates().items():
        unit=by_id[uid]
        assert restore_finite_predicates(uid,unit["source"],unit["analysis"])==unit["analysis"],uid
        fragment=rows[0][2]=="parallel comparative"
        if not fragment:
            assert re.search(r":(?:gn|imp|pa|fu|perf|pp)\b",unit["analysis"]),uid
        counts["correlative comparative" if fragment else "finite predicate"]+=1
    constructions["main clause reviewed for predication"]=dict(counts)
    counts=Counter()
    stipulated={}
    for line in (PACKAGE/"stipulated-predicates-readings.tsv").read_text("utf8").splitlines():
        if line and not line.startswith("#"):
            uid, offset, word, construction, selected, checksum=line.split("|")
            stipulated[uid, int(offset), word, checksum]=selected
    for uid,rows in finite_predicates("clause-force-readings.tsv").items():
        unit=by_id[uid]
        for a,w,mode,old,new,h in rows:
            assert unit["source"][a:a+len(w)]==w and digest(unit["source"])==h,uid
            equivalent=new.replace("add:", "math_contribute_a_term:") if w.casefold().startswith("contribut") else new
            if new.startswith("pull:") and uid in finite_predicates("point-and-pullback-corrections.tsv"):
                equivalent=new.replace("pull:","math_pullback:",1)
            selected=stipulated.get((uid,a,w,h))
            if selected and selected.split(":")[0]==new.split(":")[0]:
                equivalent=selected
            if new=="math_order:imp":
                assert any(k in unit["analysis"] for k in (new,"math_sort:imp","arrange:imp")),uid
            else:
                assert new in unit["analysis"] or equivalent in unit["analysis"],(uid,new)
            counts[mode]+=1
    constructions["imperatives checked for an explicit subject"]=dict(counts)
    from tools.riemann_editorial import INTEGRAL_TERM, integral_readings
    counts=Counter()
    for uid,rows in integral_readings().items():
        unit=by_id[uid]
        targets=[m.group() for m in INTEGRAL_TERM.finditer(unit["analysis"])]
        for offset,word,position,old,new,h in rows:
            assert unit["source"][offset:offset+len(word)]==word and digest(unit["source"])==h,uid
            if old!=new:
                selected=new.split()[0].split(":")[0]
                assert targets[position].split(":")[0]==selected,(uid,position,new,targets)
            counts["changed" if old!=new else "confirmed"]+=1
    constructions["integral in analytic, arithmetic and geometric contexts"]=dict(counts)
    occurrence_counts=Counter()
    occurrences=set()
    for row in (PACKAGE/"integral-occurrence-review.tsv").read_text("utf8").splitlines():
        if not row or row.startswith("#"):continue
        uid,start,word,slot,selected,independent,meaning,checksum=row.split("|")
        unit=by_id[uid]
        start=int(start)
        assert digest(unit["source"])==checksum and unit["source"][start:start+len(word)]==word
        assert (uid,start) not in occurrences and independent in {"A","I","?"},uid
        occurrences.add((uid,start))
        if slot=="compound":
            assert all(t.split(":")[0] in unit["keys"] for t in selected.split()),(uid,selected)
        else:
            targets=list(INTEGRAL_TERM.finditer(unit["analysis"]))
            assert targets[int(slot)][0].split(":")[0]==selected.split(":")[0],(uid,slot,selected)
        occurrence_counts[meaning]+=1
    assert occurrences=={(u["id"],m.start()) for u in units for m in re.finditer(r"\bintegrals?\b",u["source"],re.I)}
    constructions["all source occurrences of integral"]=dict(occurrence_counts)
    counts=Counter()
    by_location={}
    for line in (PACKAGE/"there-readings.tsv").read_text("utf8").splitlines():
        if line.startswith("#") or not line:continue
        uid,offset,meaning,checksum=line.split("|")
        unit=by_id[uid]
        assert digest(unit["source"])==checksum and unit["source"][int(offset):int(offset)+5].lower()=="there",uid
        by_location.setdefault(uid,[]).append(meaning)
        counts[meaning]+=1
    for uid,meanings in by_location.items():
        assert by_id[uid]["analysis"].split().count("there")==meanings.count("locative"),uid
    constructions["locative and existential there"]=dict(counts)
    counts=Counter()
    for line in (PACKAGE/"past-form-witnesses.tsv").read_text("utf8").splitlines():
        if not line or line.startswith("#"):continue
        uid,a,w,role,old,new,checksum=line.split("|")
        unit=by_id[uid]
        assert digest(unit["source"])==checksum and unit["source"][int(a):int(a)+len(w)].casefold()==w.casefold(),uid
        counts[role]+=1
    revised_from=defaultdict(list)
    for (uid,source_hash,_),entry in source_editor_decisions().items():
        reviewed_output=entry.get("reviewedOutputAnalysisSha256")
        if reviewed_output and entry["decision"]=="revise":
            revised_from[uid,source_hash,reviewed_output].append(entry["examinedAnalysis"])
    for uid,rows in finite_predicates("predicate-and-attachment.tsv").items():
        unit=by_id[uid]
        assert restore_finite_predicates(uid,unit["source"],unit["analysis"],"predicate-and-attachment.tsv")==unit["analysis"],uid
        # Reverse recorded linguistic layers on each signed predecessor, too.
        # A later individual decision may refine a different constituent after
        # a lexical rule has replaced an entire earlier construction.
        layers=("arithmetic-carry-corrections.tsv","placing-and-number-field-places-corrections.tsv","temporal-and-half-integral-corrections.tsv","ordered-word-corrections.tsv","postnominal-modifier-corrections.tsv","torsion-levels-and-idelic-moduli-corrections.tsv","spacing-and-cycle-boundaries-corrections.tsv","contraction-in-context-corrections.tsv","centers-and-trace-duals-corrections.tsv","commands-after-an-introduction-corrections.tsv","prior-selection-and-integer-offsets-corrections.tsv","clause-complements-and-precedence-corrections.tsv","modulus-and-clause-heads-corrections.tsv","complexes-and-supplementary-conditions-corrections.tsv","stipulated-predicates-corrections.tsv","exponents-and-measure-corrections.tsv","averages-and-integration-corrections.tsv","divisors-and-chain-conditions-corrections.tsv","moduli-and-geometric-corrections.tsv","anaphora-and-precedence-corrections.tsv","necessity-and-subobject-corrections.tsv","point-and-pullback-corrections.tsv","entire-proper-strip-corrections.tsv","parity-and-disjointness-corrections.tsv","translate-form-corrections.tsv","introductory-predicate-corrections.tsv","order-corrections.tsv","gerund-corrections.tsv","naming-corrections.tsv","calculation-and-remainder-corrections.tsv")
        history={unit["analysis"]}
        pending=list(history)
        source_hash=digest(unit["source"])
        while pending:
            current=pending.pop()
            preceding=current
            for layer in layers:
                for _,_,_,old,new,_ in reversed(finite_predicates(layer).get(uid,())):
                    preceding=preceding.replace(new,old,1)
            history.add(preceding)
            predecessors=[v for stage in {current,preceding} for v in revised_from.get((uid,source_hash,digest(stage)),())]
            for earlier in predecessors:
                if earlier not in history:
                    history.add(earlier)
                    pending.append(earlier)
        for _,_,_,_,new,_ in rows:
            assert any(new in version for version in history),(uid,new)
        if unit["kind"]=="prose":
            assert re.search(r":(?:gn|imp|pa|fu|perf|pp)\b",unit["analysis"]),uid
    constructions["past forms compared with source predicates and modifiers"]=dict(counts)
    counts=Counter()
    for line in (PACKAGE/"calculation-and-remainder-readings.tsv").read_text("utf8").splitlines():
        if not line or line.startswith("#"):continue
        uid,offset,w,key,checksum=line.split("|")
        unit=by_id[uid]
        assert digest(unit["source"])==checksum and unit["source"][int(offset):int(offset)+len(w)]==w,uid
        assert key in unit["analysis"],(uid,key)
        counts[key]+=1
    constructions["calculation, contribution, remainder and spectra"]=dict(counts)
    counts=Counter()
    for line in (PACKAGE/"naming-readings.tsv").read_text("utf8").splitlines():
        if not line or line.startswith("#"):continue
        uid,offset,verb,head,word,reading,checksum=line.split("|")
        unit=by_id[uid]
        assert digest(unit["source"])==checksum and unit["source"][int(offset):int(offset)+len(verb)]==verb,uid
        assert unit["source"][int(head):int(head)+len(word)]==word,uid
        assert re.search(r"(?<!\S)(?:call|name|math_denote):imp\b",unit["analysis"]),uid
        counts[reading]+=1
    constructions["object and complement of mathematical naming"]=dict(counts)
    counts=Counter()
    for uid, records in finite_predicates("gerund-readings.tsv").items():
        unit=by_id[uid]
        for a,w,role,old,new,checksum in records:
            assert digest(unit["source"])==checksum and unit["source"][a:a+len(w)].casefold()==w.casefold(),uid
            if old!=new:
                final_key=new
                if new.startswith("math_place:") and uid in finite_predicates("placing-and-number-field-places-corrections.tsv"):
                    final_key="put:"+new.split(":",1)[1]
                assert " "+final_key+" " in " "+unit["analysis"]+" ", (uid,final_key)
            counts[role]+=1
    constructions["nominal subjects and dependent actions"]=dict(counts)
    counts=Counter()
    for line in (PACKAGE/"order-readings.tsv").read_text("utf8").splitlines():
        if not line or line.startswith("#"):continue
        uid,offset,word,role,key,checksum=line.split("|")
        unit=by_id[uid]
        assert digest(unit["source"])==checksum and unit["source"][int(offset):int(offset)+len(word)]==word,uid
        assert key in unit["keys"],(uid,role,key)
        if key=="math_order_of_vanishing":
            assert not re.search(r"\bmath_order_of_vanishing(?::[a-z]+)* of math_vanish(?:\b|:)",unit["analysis"]),uid
        counts[role]+=1
    constructions["order in arithmetic, geometry and analysis"]=dict(counts)
    counts=Counter()
    for line in (PACKAGE/"nominal-and-adjectival-predicate-readings.tsv").read_text("utf8").splitlines():
        if not line or line.startswith("#"):continue
        uid,offset,word,decision,old,examined,checksum=line.split("|")
        u=by_id[uid]
        assert digest(u["source"])==checksum and u["source"][int(offset):int(offset)+len(word)].casefold()==word.casefold(),uid
        assert examined and uid in reviewed,uid
        counts[decision]+=1
    constructions["nouns and adjectives compared with finite forms"]=dict(counts)
    counts=Counter()
    for line in (PACKAGE/"joined-numeral-readings.tsv").read_text("utf8").splitlines():
        if not line or line.startswith("#"):continue
        uid,offset,word,value,key,checksum=line.split("|")
        unit=by_id[uid]
        assert digest(unit["source"])==checksum and unit["source"][int(offset):int(offset)+len(word)].casefold()==word.casefold(),uid
        assert key in unit["keys"],(uid,value,key)
        counts["denominator" if key.startswith("unta_fraction") else "cardinal"]+=1
    constructions["joined English number words"]=dict(counts)
    precise_senses={}
    for line in (PACKAGE/"modulus-and-clause-heads-readings.tsv").read_text("utf8").splitlines():
        if line and not line.startswith("#"):
            uid,offset,word,reason,key,h=line.split("|")
            if word.casefold() in {"modulus","moduli"}:precise_senses[uid,int(offset),h]=key
    for filename in ["introductory-predicate-readings.tsv","comparative-selection-readings.tsv","unit-fraction-readings.tsv","translate-form-readings.tsv","parity-and-disjointness-readings.tsv","entire-proper-strip-readings.tsv","point-and-pullback-readings.tsv","necessity-and-subobject-readings.tsv","anaphora-and-precedence-readings.tsv","moduli-and-geometric-readings.tsv","divisors-and-chain-conditions-readings.tsv","averages-and-integration-readings.tsv","exponents-and-measure-readings.tsv","stipulated-predicates-readings.tsv","complexes-and-supplementary-conditions-readings.tsv","modulus-and-clause-heads-readings.tsv","clause-complements-and-precedence-readings.tsv","commands-after-an-introduction-readings.tsv","centers-and-trace-duals-readings.tsv","contraction-in-context-readings.tsv","spacing-and-cycle-boundaries-readings.tsv","torsion-levels-and-idelic-moduli-readings.tsv"]:
        counts=Counter()
        for line in (PACKAGE/filename).read_text("utf8").splitlines():
            if not line or line.startswith("#"):continue
            uid,offset,word,construction,key,checksum=line.split("|")
            unit=by_id[uid]
            assert digest(unit["source"])==checksum and unit["source"][int(offset):int(offset)+len(word)].casefold()==word.casefold(),uid
            if filename=="exponents-and-measure-readings.tsv" and key=="math_absolute_value" and word.casefold()=="moduli":
                key=precise_senses.get((uid,int(offset),checksum),key)
            if filename=="exponents-and-measure-readings.tsv" and key=="math_haar_measure_factor" and word.casefold()=="haar modulus":
                key=precise_senses.get((uid,int(offset)+len("Haar "),checksum),key)
            assert key in unit["analysis"],(uid,key,construction)
            counts[construction]+=1
        constructions[filename.removesuffix("-readings.tsv")]=dict(counts)
    selection_coverage=set()
    chosen_counts=Counter()
    for line in (PACKAGE/"prior-selection-and-integer-offsets-readings.tsv").read_text("utf8").splitlines():
        if not line or line.startswith("#"):continue
        uid,start,word,construction,key,checksum=line.split("|")
        u=by_id[uid];offset=int(start)
        assert digest(u["source"])==checksum and u["source"][offset:offset+len(word)]==word,uid
        assert key in u["analysis"].split() or key in u["analysis"],(uid,key)
        selection_coverage.add((uid,offset));chosen_counts[construction]+=1
    assert selection_coverage=={(u["id"],m.start()) for u in units for m in re.finditer(r"\b(?:chosen|(?:one|two) greater than)\b",u["source"],re.I)}
    constructions["prior-selection-and-integer-offsets"]=dict(chosen_counts)
    centers=defaultdict(list)
    for line in (PACKAGE/"centers-and-trace-duals-readings.tsv").read_text("utf8").splitlines():
        if not line or line.startswith("#"):continue
        uid,start,word,construction,key,checksum=line.split("|")
        if re.fullmatch(r"cent(?:er|re)s?",word,re.I):
            centers[uid].append((int(start),key))
    center_words=r"(?<!\S)(math_(?:center|commuting_center|center_of_modification|center_on_a_base|frequency_center))(?=[:\s]|$)"
    for u in units:
        offsets=[m.start() for m in re.finditer(r"\bcent(?:er|re)s?\b",u["source"],re.I)]
        if not offsets:continue
        expected=sorted(centers[u["id"]])
        assert offsets==[n for n,_ in expected],u["id"]
        reading=u["analysis"]
        if u["id"]=="rh.0442.01":
            # The same stem also translates the participle "centred" before the two nouns.
            reading=reading.replace("math_center:psv:cv ","",1)
        assert re.findall(center_words,reading)==[k for _,k in expected],u["id"]
    word_terms=defaultdict(list)
    for row in (PACKAGE/"ordered-word-readings.tsv").read_text("utf8").splitlines():
        if not row or row.startswith("#"):continue
        uid,offset,surface,reading,key,checksum=row.split("|")
        u=by_id[uid];start=int(offset)
        assert checksum==digest(u["source"]) and u["source"][start:start+len(surface)]==surface,uid
        word_terms[uid].append((start,key))
    vocabulary={key for readings in word_terms.values() for _,key in readings}
    word_counts=Counter()
    for u in units:
        offsets=[m.start() for m in re.finditer(r"\b(?:words?|seeds?)\b",u["source"],re.I)]
        if not offsets:continue
        expected=sorted(word_terms[u["id"]]);keys=[t.split(":")[0] for t in u["analysis"].split() if t.split(":")[0] in vocabulary]
        assert offsets==[s for s,_ in expected] and Counter(keys)==Counter(k for _,k in expected),u["id"]
        word_counts.update(keys)
    constructions["ordered words and seed functions"]=dict(word_counts)
    expression_readings=defaultdict(list)
    for line in (PACKAGE/"temporal-and-half-integral-readings.tsv").read_text("utf8").splitlines():
        if line and not line.startswith("#"):
            uid,at,word,reason,key,h=line.split("|")
            unit=by_id[uid];at=int(at)
            assert unit["source"][at:at+len(word)]==word and digest(unit["source"])==h,uid
            expression_readings[uid].append((at,key.split(":")[0],reason))
    counts=Counter()
    for unit in units:
        hits=list(re.finditer(r"\bonce\b|\bhalf[- ](?:integer|integral)\b|\bnumber of times\b|\b(?:many|several|multiple|few|more) times\b",unit["source"],re.I))
        if not hits:continue
        readings=expression_readings[unit["id"]]
        assert [x.start() for x in hits]==[r[0] for r in readings],unit["id"]
        found=Counter(t.split(":")[0] for t in unit["analysis"].split())
        assert not (Counter(r[1] for r in readings)-found),unit["id"]
        counts.update(r[2] for r in readings)
    constructions["frequency, temporal conditions and half-integral forms"]=dict(counts)
    contractions=defaultdict(list)
    carries=defaultdict(list)
    for line in (PACKAGE/"arithmetic-carry-readings.tsv").read_text("utf8").splitlines():
        if not line or line.startswith("#"):continue
        uid,at,word,meaning,head,checksum=line.split("|")
        u=by_id[uid];at=int(at)
        assert digest(u["source"])==checksum and u["source"][at:at+len(word)]==word,uid
        carries[uid].append(head)
    heads={head for selected in carries.values() for head in selected}
    for u in units:
        actual=[t.split(":")[0] for t in u["analysis"].split() if t.split(":")[0] in heads]
        assert actual==carries.get(u["id"],[]),u["id"]
    constructions["residue, positional, signed and centered carries"]=dict(Counter(k for ks in carries.values() for k in ks))
    placing={}
    for row in (PACKAGE/"placing-and-number-field-places-readings.tsv").read_text("utf8").splitlines():
        if not row or row.startswith("#"):continue
        uid,at,word,reason,predicate,checksum=row.split("|")
        u=by_id[uid];at=int(at)
        assert digest(u["source"])==checksum and u["source"][at:at+len(word)]==word,uid
        assert predicate in u["analysis"].split(),(uid,predicate)
        placing[uid]=predicate
    assert not any(re.search(r"(?<!\S)math_place:(?:psv|gn|inf|imp|ev|cv|can|pa|fu)",u["analysis"]) for u in units)
    constructions["placing objects in the indicated destination"]=dict(Counter(placing.values()))
    postnominal=Counter()
    for row in (PACKAGE/"postnominal-modifier-readings.tsv").read_text("utf8").splitlines():
        if not row or row.startswith("#"):continue
        uid,off,word,head_at,head,old,new,context,rule,h=row.split("|")
        u=by_id[uid];start=int(off);before=int(head_at)
        assert digest(u["source"])==h and u["source"][start:start+len(word)]==word,uid
        assert before<start and u["source"][before:before+len(head)]==head,uid
        applied=new
        if new=="math_place:psv:m" and uid in placing:
            assert placing[uid]=="put:psv:m",uid
            applied=placing[uid]
        assert old.endswith(":psv:cv") and new==old[:-2]+"m" and applied in u["analysis"].split(),uid
        postnominal[rule]+=1
    constructions["postnominal passive descriptions"]=dict(postnominal)
    for row in (PACKAGE/"contraction-in-context-readings.tsv").read_text("utf8").splitlines():
        if row and not row.startswith("#"):
            uid,offset,word,construction,key,checksum=row.split("|")
            contractions[uid].append((int(offset),key))
    for u in units:
        offsets=[m.start() for m in re.finditer(r"\bcontract(?:s|ed|ing|ion|ions)?\b",u["source"],re.I)]
        if not offsets:continue
        expected=sorted(contractions[u["id"]])
        assert offsets==[o for o,_ in expected],u["id"]
        keys={k for _,k in expected}
        actual=[t.split(":")[0] for t in u["analysis"].split() if t.split(":")[0] in keys]
        assert actual==[k for _,k in expected],u["id"]
    modulus_seen=set()
    modulus_terms=re.compile(r"(?<!\S)math_(?:modulus|absolute_value|haar_measure_factor|reduction_modulus|moduli|normalized_scalar_modulus|residue_ring_size)(?::[a-z]+)*(?!\S)")
    for line in (PACKAGE/"modulus-occurrence-review.tsv").read_text("utf8").splitlines():
        if not line or line.startswith("#"):continue
        uid,start,word,slot,selected,independent,meaning,checksum=line.split("|")
        u=by_id[uid]
        assert independent in {"C","V","H","T","O"} and digest(u["source"])==checksum
        assert u["source"][int(start):int(start)+len(word)]==word
        assert modulus_terms.findall(u["analysis"])[int(slot)].split(":")[0]==selected,(uid,selected)
        assert (uid,int(start)) not in modulus_seen
        modulus_seen.add((uid,int(start)))
    assert modulus_seen=={(u["id"],m.start()) for u in units for m in re.finditer(r"\bmodulus\b",u["source"],re.I)}
    reviewed_complexes=defaultdict(list)
    for line in (PACKAGE/"complexes-and-supplementary-conditions-readings.tsv").read_text("utf8").splitlines():
        if not line or line.startswith("#"):continue
        uid, offset, word, _, key, _=line.split("|")
        if word.casefold() in {"complex","complexes"}:reviewed_complexes[uid].append((int(offset),key))
    for u in units:
        words=list(re.finditer(r"\bcomplex(?:es)?\b",u["source"],re.I))
        selected=sorted(reviewed_complexes.get(u["id"], ()))
        assert [m.start() for m in words]==[o for o,_ in selected],u["id"]
        native=re.findall(r"(?<!\S)(math_(?:double_complex|cell_complex|differential_complex|complex))(?=[:\s]|$)",u["analysis"])
        assert native==[k for _,k in selected],u["id"]
    result=dict(originalProvisional=1347,defined=1328,retired=19,remainingProvisional=0,
                occurrenceReadings=constructions,
                individuallyRead=sum(c["individuallyRead"] for c in chapters.values()),
                individualRevisions=sum(c["individualRevisions"] for c in chapters.values()),
                completeIndividualChapters=complete,
                changedNativePassages=sum(c["changedNative"] for c in chapters.values()),
                sourceAligned=len(units), chapters=chapters)
    save("review-progress.json",result)
    return {k:v for k,v in result.items() if k!="chapters"}


if __name__=="__main__":
    print(json.dumps(audit(),ensure_ascii=False))

