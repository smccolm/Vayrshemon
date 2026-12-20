"""Trace a published construction back to the English word that supplied each slot."""
from collections import defaultdict
import gzip
import json
from tools.editorial_language import TOKEN
from tools.galileo_working import Reading,chunks,save
from tools.galileo_source import inventory,SYNTAX,CACHE
from tools.galileo_review import material


def trace():
    units,_=material()
    lines=defaultdict(list)
    for u in units:lines[u['sourceLine']].append(u)
    result={}
    r=Reading()
    for row,record in zip(inventory(),gzip.open(SYNTAX,"rt",encoding="utf8"),strict=True):
        n,sents=json.loads(record)
        assert n==row['line']
        src=row['source']
        if n in r.manual:continue
        pieces=[]
        for sent in sents:
            if len(sent)==1 and sent[0][0] in r.passages:
                pieces.append(None)
                continue
            analysis=r.analysis(sent,src,n)
            indexed=[str(i) if token else "" for i,token in enumerate(analysis)]
            for piece in chunks(sent,src):
                order=r.ordered(sent,indexed,piece)
                if not order and pieces:continue
                mapped=[]
                for i in map(int,order.split()):
                    word,lemma,pos,tag,h,rel,a,b=sent[i]
                    mapped.extend([slot,a,b,lemma,pos,rel] for slot in TOKEN.findall(analysis[i]))
                pieces.append(mapped)
        for u,m in zip(lines[n],pieces,strict=True):
            if not m:continue
            assert [s[0] for s in m]==TOKEN.findall(u["analysis"]),(u["id"],m)
            result[u["id"]]=m
    save(CACHE/"source-slot-witnesses.json.gz",result)
    print(len(result),"mapped passages;",sum(map(len,result.values())),"verified source slots")


if __name__=="__main__":
    trace()
