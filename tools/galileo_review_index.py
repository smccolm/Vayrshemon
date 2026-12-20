"""Build a self-contained passage reader for the source comparisons and the corrected text."""
from base64 import b64encode
import gzip
import json
from tools.galileo_review import ROOT,WORK,REVIEW,load
from tools.galileo_source import TITLE
from tools.galileo_working import Reading
from tools.galileo_title_page import EPIGRAPH, GREEK, ROMAN, OMISSIONS


def build():
    summary=load(REVIEW/"passage-comparison-summary.json")
    witnesses=REVIEW/"facsimile-readings.json"
    second=load(witnesses).get("corroboratingWitness",{}) if witnesses.exists() else {}
    rulings_path=REVIEW/"dictionary-rulings.json.gz"
    dictionary=load(rulings_path)["rulings"] if rulings_path.exists() else {}
    folios={uid:s["leftPage"] for s in load(WORK/"page-index.json")["spreads"] for uid in s["unitIds"]}
    lang=Reading().lang
    with gzip.open(REVIEW/"passage-comparisons.jsonl.gz","rt",encoding="utf8") as f:
        rows=[]
        for line in f:
            r=json.loads(line)
            initial=r["sourceComparison"] or {}
            credit=r["speaker"] or ""
            if r.get("noteVoice")=="Marginal note":credit="Marginal note"+(" in "+credit+"’s turn" if credit else "")
            elif r.get("noteVoice"):credit=" · ".join(x for x in [credit,r["noteVoice"]] if x)
            notes=[]
            witness=r.get("facsimileReading")
            witness_text=""
            facsimile_link=[]
            if witness:
                witness_text="Scan leaf "+str(witness["scanLeaf"])+" · "+witness["printed"]
                if witness.get("partialWords"):
                    pairs=["“"+word["fragment"]+"” → "+word["reading"] for word in witness["partialWords"]]
                    witness_text="Scan leaf "+str(witness["scanLeaf"])+" · "+" · ".join(pairs)
                    if not witness.get("kind"):witness_text+=". "+witness["printed"]
                page=second.get("primaryLeafToPrintedPage",{}).get(str(witness["scanLeaf"]))
                if page is not None:
                    pdf_page=second["printedPageToPdfPage"][str(page)]
                    facsimile_link=[second["pdf"]+"#page="+str(pdf_page),f"Nagoya copy, printed page {page}"]
            for slot,stamp in r.get("dictionaryRulings",[]):
                entry=dictionary[stamp]
                site=next(o for o in entry["occurrences"] if o["passage"]==r["id"] and o["slot"]==slot)
                note="“"+site["word"]+"” · "+entry["reason"]
                if note not in notes:notes.append(note)
            if ruling:=(r.get("authoredWordCheck") or {}).get("editorialRuling"):
                notes.append(ruling)
            english=r["english"]
            reason=r["reason"]
            if r["id"]==EPIGRAPH:
                english=ROMAN
                witness_text="Scan leaf 15 · "+GREEK
                facsimile_link=["../../Source figures/015 - Historical title.png","1661 title page"]
                reason="The source column transliterates the Greek on the title page. The supplied transcription gives "+r["english"]
            folio=None if r["id"] in OMISSIONS else folios[r["editionUnit"]]
            rows.append([r["id"],r["chapter"],credit,folio,english,r["native"],
                         lang.reading(r["native"]),r["gloss"],r["previousGloss"],r["blindReading"] or "",
                         initial.get("reason",initial.get("note","")),("“"+r["sourceAnchor"]+"” · " if r.get("sourceAnchor") else "")+reason,r["nativeChanged"],r["status"],
                         witness_text,r["previousNative"],lang.reading(r["previousNative"]),
                         (r.get("confirmation") or {}).get("independentReading",""),
                         (r.get("confirmation") or {}).get("comparison","")," ".join(notes),r.get("parallelPassages",[]),facsimile_link])
    data=json.dumps(rows,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    font=b64encode((ROOT/"data/runtime-fonts/Thimfora_79.ttf").read_bytes()).decode("ascii")
    count=f'{summary["accepted"]:,} accepted · {summary["open"]:,} open · {summary["nativePassagesChanged"]:,} changed native passages'
    html='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Galileo · Passage comparisons</title>
<style>@font-face{font-family:Thimfora;src:url(data:font/ttf;base64,FONTDATA)}body{font:1.05rem/1.5 Georgia,serif;max-width:67rem;margin:2rem auto;padding:0 1rem;color:#202521}h1{line-height:1.2}label{display:inline-block;margin:0 1rem .6rem 0}input,select,button{font:1rem system-ui;padding:.36rem}article{border-top:1px solid #a3aaa2;padding:1rem 0}article h2{font-size:1rem;font-family:system-ui}blockquote{margin:0 0 1rem;font-size:1.18rem}dt{font-weight:bold}dd{margin:0 0 .7rem}.native{font:1.38rem/1.5 Thimfora}nav{margin:1rem 0}small{font-family:system-ui}details{margin:.7rem 0}#q{width:min(28rem,80vw)}</style>
<h1>TITLETEXT</h1><p>Galileo Galilei · Passage comparisons with Thomas Salusbury’s English</p><p>COUNTS</p>
<label>Find a passage<br><input id="q" type="search" placeholder="English, gloss, or passage identifier"></label>
<label>Section<br><select id="s"><option value="">All sections</option></select></label>
<label>Readings<br><select id="f"><option value="">All readings</option><option value="changed">Native wording changed</option><option value="unchanged">Native wording retained</option><option value="open">Open readings</option></select></label>
<nav><button id="prev">Previous</button> <span id="count"></span> <button id="next">Next</button></nav><main id="display"></main>
<script id="records" type="application/json">PASSAGEDATA</script><script>
const el=id=>document.getElementById(id),raw=JSON.parse(el("records").textContent),esc=v=>String(v).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let start=0;for(const sec of new Set(raw.map(x=>x[1])))el("s").add(new Option(sec,sec));
function pair(k,v){return v?"<dt>"+k+"</dt><dd>"+esc(v)+"</dd>":""}
function parallels(ids){return ids.length?"<dt>Same wording elsewhere in the book</dt><dd>"+ids.map(id=>'<a href="?passage='+encodeURIComponent(id)+'">'+esc(id)+'</a>').join(", ")+"</dd>":""}
function scan(link){return link.length?'<dd><a href="'+esc(link[0])+'">'+esc(link[1])+'</a></dd>':""}
function draw(){const term=el("q").value.toLowerCase().trim(),sec=el("s").value,mode=el("f").value;
const hit=raw.filter(x=>(!sec||x[1]===sec)&&(!mode||(mode==="open"?x[13]==="open":x[12]===(mode==="changed")))&&(!term||[x[0],x[4],x[6],x[7],x[10],x[11],x[14]].some(v=>v.toLowerCase().includes(term))));
start=Math.max(0,Math.min(start,Math.floor(Math.max(0,hit.length-1)/20)*20));el("prev").disabled=start===0;el("next").disabled=start+20>=hit.length;
el("count").textContent=hit.length?(start+1)+"–"+Math.min(hit.length,start+20)+" of "+hit.length:"No passages";
el("display").innerHTML=hit.slice(start,start+20).map(x=>"<article><h2>"+esc(x[1])+" · "+esc(x[0])+(x[3]===null?" · Omitted from the reading edition":" · pp. "+x[3]+"–"+(x[3]+1))+(x[2]?" · "+esc(x[2]):"")+"</h2><blockquote>"+esc(x[4])+"</blockquote><p class=native>"+esc(x[5])+"</p><p>"+esc(x[6])+"</p><dl>"+pair("Construction gloss",x[7])+pair("Evidence from the printed source",x[14])+pair(x[13]==="open"?"Open reading":"Editorial reading",x[11])+"</dl><details><summary>Previous reading and comparison</summary><dl>"+pair("Earlier construction gloss",x[8])+pair("Blind English reconstruction",x[9])+pair("Initial comparison",x[10])+"</dl></details></article>").join("")}
for(const id of ["s","f","q"])el(id).addEventListener("input",()=>{start=0;draw()});el("prev").onclick=()=>{start-=20;draw()};el("next").onclick=()=>{start+=20;draw()};draw();
</script></html>'''
    html=html.replace('pair("Earlier construction gloss",x[8])',
            '"<dt>Earlier Vayrshemon</dt><dd class=native>"+esc(x[15])+"</dd>"+pair("Earlier Transliteration 7",x[16])+pair("Earlier construction gloss",x[8])')
    html=html.replace('pair("Initial comparison",x[10])',
            'pair("Initial comparison",x[10])+pair("Independent reading of the revised passage",x[17])+pair("Comparison of that reading",x[18])')
    html=html.replace('pair("Evidence from the printed source",x[14])',
            'pair("Evidence from the printed source",x[14])+scan(x[21])+pair("Dictionary reading in this passage",x[19])+parallels(x[20])')
    html=html.replace('let start=0;', 'el("q").value=new URLSearchParams(location.search).get("passage")||"";let start=0;')
    html=html.replace("FONTDATA",font).replace("TITLETEXT",TITLE).replace("COUNTS",count).replace("PASSAGEDATA",data)
    (REVIEW/"Open the passage comparisons.html").write_text(html,"utf8")
    return len(rows)


if __name__=="__main__":print(build(),"searchable source comparisons")
