"""Recover the source-token alignments used to examine the saved mathematical readings."""
from hashlib import sha256
import gzip
import json

from tools.riemann_clause_comparison import sentences_for
from tools.riemann_editorial import one_readings, prime_to_readings
from tools.riemann_predicates import evidence
from tools.riemann_source import CACHE, SOURCE_SHA, WORK
from tools.riemann_working import Register, Translator


PATH = CACHE / "lexical-alignment.jsonl.gz"


def build():
    with gzip.open(WORK/"ledger.json.gz","rt",encoding="utf8") as f:
        ledger=json.load(f)
    assert ledger["sourceSha256"]==SOURCE_SHA
    units={u["id"]:u for u in ledger["units"]}
    with gzip.open(WORK/"source-syntax.jsonl.gz","rt",encoding="utf8") as f:
        parsed=[json.loads(line) for line in f]
    tr=Translator(Register())
    tr.reg.surface.update(w[0].lower() for p in parsed for s in p for w in s)
    tr.reg.lemmas.update(w for w,n in tr.reg.surface.items() if n>3)
    tags=evidence()
    with gzip.open(PATH.with_suffix(".part"),"wt",encoding="utf8") as out:
        for p,paragraph in enumerate(parsed):
            tr.paragraph=p
            for j,s in enumerate(sentences_for(paragraph),1):
                uid=f"rh.{p:04}.{j:02}"
                u=units.get(uid)
                if not u:
                    continue
                tr.chapter=int(u["chapter"].split()[1]) if u["chapter"].startswith("Chapter ") else 0
                offset=s[0][6]
                align=[]
                tr.sentence(s,u["kind"]!="prose",prime_to=prime_to_readings(uid,u["source"],offset),
                            one_senses=one_readings(uid,u["source"],offset),alignment=align)
                assert len(s)==len(align)
                # Save both taggers and the compiler's word, never substituting
                # these for the actual target in the edition under review.
                tokens=[[*w[:6],w[6]-offset,w[7]-offset,tags[p].get(tuple(w[6:8])),a]
                        for w,a in zip(s,align,strict=True)]
                out.write(json.dumps([uid,sha256(u["source"].encode()).hexdigest(),tokens],
                                     ensure_ascii=False,separators=(",",":"))+"\n")
    PATH.with_suffix(".part").replace(PATH)


if __name__=="__main__":
    build()
