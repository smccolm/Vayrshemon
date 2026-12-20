"""Measure and reopen the Salusbury edition in the approved facing-spread template."""
from vayrshemon import book_fonts
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from hashlib import sha256
import argparse
import gzip
import json
import os
from pathlib import Path
from tools import riemann_layout as layout
from tools.galileo_source import ROOT, BOOK, PUBLIC_BOOK, WORK, CACHE, SOURCE, SOURCE_SHA, TITLE, inventory
from tools.riemann_pack import publish
from tools.galileo_title_page import edition_units
from vayrshemon import language
from vayrshemon.archive_language import base

def setup():
    layout.setup()
    layout.METRICS=CACHE/"metrics"
    layout.METRICS.mkdir(parents=True,exist_ok=True)
    layout.proto.update(documentId="document.galileo.dialogue",title=TITLE)
    for f in layout.frames(layout.proto["pages"]):
        f["content"]["document"]["documentId"]=layout.proto["documentId"]
    face=layout.session.fonts.register(book_fonts.signs_path())
    layout.proto["fontSources"].append(dict(fontId=face.font_id,sha256=face.sha256,path=str(face.path)))
    layout.metrics_signature=layout.stamp([layout.metrics_signature,face.sha256])
    layout.fill=partial(original_fill,extra_font=face)

original_fill=layout.fill

def language_state():
    data=language.empty_data()
    parent=json.loads((ROOT/"Saves/Archive/Shakespeare Project 0.13/current-snapshot.json").read_bytes())["snapshot"]["language"]
    for field in ("orthographies","transliterations","numberConventions","inputLayouts"):
        data[field]=parent[field]
    sid="galileo.salusbury"
    data["sources"]=parent["sources"]+[dict(base(sid,TITLE,None,"",status="draft"),kind="other",
        path=SOURCE.relative_to(ROOT).as_posix(),sha256=SOURCE_SHA)]
    for p in sorted((BOOK/"Source figures").glob("*.png")):
        data["sources"].append(dict(base("galileo.plate."+p.stem.split()[0],p.stem,None,"",status="draft"),
              kind="other",path=(PUBLIC_BOOK/"Source figures"/p.name).relative_to(ROOT).as_posix(),sha256=sha256(p.read_bytes()).hexdigest()))
    entries=json.load(gzip.open(WORK/"used-vocabulary.json.gz","rt",encoding="utf8"))
    review=WORK/"Editorial review/passage-comparison-summary.json"
    register=WORK/"Editorial review/Astronomical register"
    refs=json.loads((register/"lexicon.json").read_bytes())["entries"] if (register/"lexicon.json").is_file() else {}
    local_rules=json.loads((register/"grammar.json").read_bytes())["rules"] if (register/"grammar.json").is_file() else {}
    from tools.galileo_working import Reading
    transcribe=Reading().lang.reading
    examples={}
    for entry in [*refs.values(),*local_rules.values()]:
        x=entry["example"]
        location=x["passage"]
        if location in examples:continue
        cid="galileo.example."+location
        examples[location]=cid
        label=" · ".join(v for v in (x["section"],x["speaker"],location) if v)
        data["corpus"].append(dict(base(cid,label,sid,location,status="draft"),
            text=x["native"],translation=x["english"],transliteration=transcribe(x["native"]),
            rawGloss=x["gloss"],orthographyId="thimfora-79",sourceFonts=[],tokens=[],offsetUnit="unicode-scalar"))
    for k,e in entries.items():
        key="galileo.lex."+k
        locator=refs[k]["example"]["passage"] if k in refs else k
        data["lexicon"].append(dict(base(key,e["label"],sid,locator,status="draft"),
            headword=e["form"],orthographyId="thimfora-79",pronunciation=e.get("roman",""),ipa="",
            partOfSpeech=e.get("pos","root"),senses=[dict(id=key+".s",definition=e["meaning"],status="draft",
            citations=[dict(sourceId=sid,locator=locator)])],variants=[],etymology=e.get("origin","Inherited"),
            exampleIds=[examples[locator]] if k in refs else [],audioLinks=[]))
    rules=json.loads((ROOT/"data/language/mathematical-prose/grammar.json").read_bytes())["rules"]
    rules.update(local_rules)
    for k,e in rules.items():
        location=e["example"]["passage"] if k in local_rules else k
        data["grammar"].append(dict(base("galileo.rule."+k,e["label"],sid,location,status="draft"),topic="construction",
            statement=e["rule"],morphologyIds=[],exampleIds=[examples[location]] if k in local_rules else [],alternatives=[]))
    state=language.initial()
    label=json.loads(review.read_bytes())["status"] if review.is_file() else "working readings"
    language.append_revision(state,data,"Galileo and Salusbury · "+label)
    return state

def run(workers,measure_only):
    units=json.load(gzip.open(WORK/"ledger.json.gz","rt",encoding="utf8"))["units"]
    metrics={}
    with ProcessPoolExecutor(workers,initializer=setup) as pool:
        for j,m in enumerate(pool.map(layout.measure,map(edition_units,layout.batches(units)))):
            metrics.update(m)
            if j%100==0:print("Measured",len(metrics),"of",len(units),flush=True)
    units=edition_units(units)
    setup()
    cues={row["line"] for row in inventory() if row["cue"]}
    # Start the two attributed epigraphs together on their historical spread.
    breaks={i for i,u in enumerate(units) if u["id"]=="gal.0005.001"}
    while True:
        groups=layout.make_plan(units,metrics,breaks)
        orphans={g[-1][0] for g in groups if units[g[-1][0]]["sourceLine"] in cues}
        if not orphans-breaks:break
        breaks.update(orphans)
    if orphans:raise ValueError("Speaker cue cannot fit with its reply")
    print(len(groups)*2,"native pages",flush=True)
    if not measure_only:
        publish(units,groups,metrics,layout.proto,layout.session,layout.fill,layout.frames,
                book=BOOK,work=WORK,cache=CACHE,title=TITLE,source_sha=SOURCE_SHA,
                section_samples={r["chapter"] for r in units},book_language=language_state(),id_prefix="gal")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--workers",type=int,default=12)
    parser.add_argument("--measure-only",action="store_true")
    args=parser.parse_args()
    run(args.workers,args.measure_only)
