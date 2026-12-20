"""Read source boundaries at which a predicate and one of its arguments may be separated."""
from bisect import bisect_right
from collections import defaultdict
import gzip
import json
import re
from tools.galileo_review import CACHE,ask,database,digest,known,material,process
from tools.galileo_source import SYNTAX
from tools.galileo_working import save

OUTPUT=CACHE/"reviewed-clause-boundaries.json"


def candidates():
    units,_=material()
    lines=defaultdict(list)
    for u in units:lines[u["sourceLine"]].append(u)
    result={}
    for row in gzip.open(SYNTAX,"rt",encoding="utf8"):
        line,sents=json.loads(row)
        group=lines[line]
        ends=[u["sourceOffsets"][1] for u in group]
        boundaries=set()
        for sent in sents:
            for t in sent:
                head,rel=t[4:6]
                if not head or rel.split(":")[0] not in {
                    "nsubj","obj","csubj","iobj","cop","aux","det","nummod","compound","flat","case","amod"}:continue
                h=sent[head-1]
                if t[2]=="PUNCT" or h[2]=="PUNCT":continue
                a,b=sorted([bisect_right(ends,t[6]),bisect_right(ends,h[6])])
                if b<len(group) and b-a<=2:boundaries.update(range(a,b))
        for i,(u,v) in enumerate(zip(group,group[1:])):
            if u["speaker"]!=v["speaker"] or len((u["source"]+" "+v["source"]).split())>72:continue
            inside_note=u["source"].count("[")>u["source"].count("]") and "]" in v["source"]
            near_predicate=v["source"].split()[0].lower() in {
                "is","are","was","were","hath","hast","have","hath","doth","do","must","shall","should","would","may","might"}
            if inside_note or (u["source"].endswith(",") and (i in boundaries or near_predicate)):
                result[u["id"]]=[u["source"],v["source"]]
    return result


def choose(items):
    schema=dict(type="object",properties={"join":dict(type="array",minItems=len(items),maxItems=len(items),
                                                       items=dict(type="boolean"))},required=["join"])
    prompt=("Each numbered pair contains consecutive printed English fragments from one speaker in Salusbury’s Galileo. "
            "For each pair choose true when a break here detaches a subject from its predicate, a verb from its required object, "
            "a condition from its immediately following result, an interrupted name from its remainder, a marginal heading "
            "from its content, or the parts of a single comparison or question. Choose false when both clauses can be "
            "read separately with their own arguments, even if the second follows logically or supplies another example. "
            "Judge the actual English; do not join merely because there is a comma or a sentence continues. One answer per pair.")
    data="\n".join(json.dumps([i,*x],ensure_ascii=False) for i,x in enumerate(items,1))
    return ask(prompt,data,schema,5*len(items)+25)["join"]


def run():
    rows=candidates()
    process("source_clause_boundary",[(digest(v),v) for v in rows.values()],choose,6,8)
    answers=known(database(),"source_clause_boundary")
    save(OUTPUT,dict(readings={u:dict(english=v,join=answers[digest(v)]) for u,v in rows.items()}))
    print(len(rows),"source boundaries read;",sum(answers[digest(v)] for v in rows.values()),"continuations",flush=True)


if __name__=="__main__":run()
