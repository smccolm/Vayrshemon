"""Locate disagreement about clause force between English and the current native reading."""
from collections import Counter
from hashlib import sha256
import gzip
import json
import re

from tools.riemann_editorial import one_readings, prime_to_readings
from tools.riemann_predicates import evidence
from tools.riemann_source import WORK, SOURCE_SHA
from tools.riemann_working import Translator, Register, whole_words, MODALS, IMPERATIVE


def sentences_for(paragraph):
    joined = []
    for s in paragraph:
        if joined and joined[-1][-1][0] not in (".", "?", "!"):
            shift = len(joined[-1])
            for w in s:
                if w[4]:
                    w[4] += shift
            joined[-1].extend(s)
        else:
            joined.append(s)
    return [whole_words(s) for s in joined]


def suggest(s, i, tag, form):
    w = s[i]
    surface = w[0].lower()
    stem, *features = form.split(":")
    if not stem or " " in stem:
        return
    if "imp" in features and i and tag == "VERB":
        # A conjunct can share the first predicate's subject and auxiliary.
        j = i
        while s[j][5] == "conj" and 0 < s[j][4] <= j:
            j = s[j][4]-1
        children = [x for x in s if x[4] == j+1]
        aux = [x[0].lower() for x in children if x[5] == "aux"]
        subject = [x for x in children if x[5].startswith("nsubj")]
        if j != i and any(x[5]=="mark" and x[0].lower()=="to" for x in children):
            return stem+":inf", "coordinated infinitive"
        if j != i and subject and aux:
            for a in aux:
                if a in ("will","shall"):
                    return stem+":fu", "shared future auxiliary"
                if a in MODALS:
                    return stem+":"+MODALS[a]+":gn", "shared modal auxiliary"
                if a == "would":
                    return stem+":cond:gn", "shared hypothetical auxiliary"
        if subject and (i != j or w[5] == "root") and not aux:
            return stem+":gn", "explicit subject of statement"
        if w[5]=="root" and any(x[3] in ("NNS","NNPS") and x[4]==i+1 and x[6]<w[6] for x in s):
            return stem+":gn", "plural subject before predicate"
    if "imp" in features and tag in ("NOUN","ADJ","ADP","ADV") and i:
        return form, "possible nonverbal command"
    if i and w[3] in ("JJ","NN","NNS") and tag=="VERB" and not set(features)&{"gn","imp","inf","cv","fu","perf","pa"}:
        return form, "possible uninflected predicate"
    if w[3]=="VBD" and "pa" in features and surface.endswith(("ed","en")) and i and (
        s[i-1][0].lower() in ("the","its","their","these","those","both","each","such","our","a","an")
        or tag == "ADJ"
    ):
        return stem+":psv:m", "possible attributive participle"
    if i == 0 and surface in IMPERATIVE and tag=="VERB" and "imp" not in features:
        return stem+":imp", "possible initial command"


def run():
    with gzip.open(WORK/"ledger.json.gz","rt",encoding="utf8") as f:
        ledger=json.load(f)
    assert ledger["sourceSha256"] == SOURCE_SHA
    with gzip.open(WORK/"source-syntax.jsonl.gz","rt",encoding="utf8") as f:
        parsed=[json.loads(line) for line in f]
    tr=Translator(Register())
    tr.reg.surface.update(v[0].lower() for p in parsed for s in p for v in s)
    tr.reg.lemmas.update(w for w,n in tr.reg.surface.items() if n>3)
    units={u["id"]:u for u in ledger["units"]}
    path=WORK/"Editorial review/Checks/clause-candidates.jsonl.gz"
    counts=Counter()
    with gzip.open(path.with_suffix(".part"),"wt",encoding="utf8") as dest:
        for p,para in enumerate(parsed):
            tr.paragraph=p
            for j,s in enumerate(sentences_for(para),1):
                uid=f"rh.{p:04}.{j:02}"
                u=units.get(uid)
                if not u or u["kind"]!="prose":
                    continue
                tr.chapter=int(u["chapter"].split()[1]) if u["chapter"].startswith("Chapter ") else 0
                align=[]
                tr.sentence(s,prime_to=prime_to_readings(uid,u["source"],s[0][6]),
                            one_senses=one_readings(uid,u["source"],s[0][6]),alignment=align)
                assert len(s)==len(align)
                saved=u["analysis"].split()
                for i,w in enumerate(s):
                    form=align[i]
                    if not form or form not in saved:
                        continue
                    tag=evidence()[p].get(tuple(w[6:8]))
                    result=suggest(s,i,tag,form)
                    if result:
                        correction,reason=result
                        row=dict(id=uid,offset=w[6]-s[0][6],surface=w[0],native=form,suggested=correction,
                                 reason=reason,unambiguousForm=align.count(form)==saved.count(form)==1,
                                 sourceSha256=sha256(u["source"].encode()).hexdigest())
                        dest.write(json.dumps(row,ensure_ascii=False)+"\n")
                        counts[reason]+=1
    path.with_suffix(".part").replace(path)
    print(dict(counts))


if __name__=="__main__":
    run()
