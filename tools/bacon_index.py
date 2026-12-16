"""Local passage finder. All text and page links derive from the verified native book."""

from base64 import b64encode
from hashlib import sha256
from urllib.parse import quote
import json

from tools.bacon_source import BOOK, WORK, ROOT
from tools.bacon_proof import read, source_check

HTML = """<!doctype html>
<html lang="en">
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Francis Bacon · The Advancement of Learning · Passage index</title>
<style>
@font-face{font-family:Thimfora;src:url("__SCRIPT_FACE__")}
@font-face{font-family:Reading;src:url("__ROMAN_FACE__")}
*{box-sizing:border-box}
:root{color:#29251f;background:#f7f4ec;font:16px/1.5 Georgia,serif;--muted:#6b5a48;--rule:#cfc4aa;--accent:#803b29}
body{max-width:96rem;margin:auto;padding:1.75rem clamp(1rem,4vw,4rem)}
header,nav,.actions,.ref{display:flex;align-items:center;gap:.65rem;flex-wrap:wrap}
header{justify-content:space-between;border-bottom:1px solid var(--rule);padding-bottom:1rem}
h1{margin:.12em 0;font-size:clamp(1.75rem,3.3vw,3.1rem);font-weight:400;line-height:1.14}
h2,.author,.ref{font:600 .76rem/1.4 system-ui;color:var(--accent);letter-spacing:.075em;text-transform:uppercase}
h2{margin:0 0 .6rem}
small,nav,input,button,select,.actions,footer{font: .92rem/1.45 system-ui;color:var(--muted)}
a{color:var(--accent);text-underline-offset:.2em}
nav{margin:1.2rem 0 .7rem}
button,input,select{padding:.6rem .75rem;border:1px solid #bdb299;border-radius:4px;background:#fffdf6;color:inherit}
button,select{cursor:pointer}
button:hover,button:focus-visible{background:#efe4cf}
button:disabled{cursor:default;opacity:.45}
input[type=number]{width:6rem}input[type=search]{flex:1;min-width:13rem}
#status{margin-right:auto}
article{padding:1.1rem 0 1.35rem;border-top:1px solid var(--rule)}
.ref{margin-bottom:.85rem}
.ref a{margin-left:auto}
.cols{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:clamp(1rem,2.5vw,2.25rem)}
p{margin:0;font-size:1.08rem;line-height:1.65;overflow-wrap:anywhere;white-space:pre-wrap}
.native,.roman{font-size:1.28rem;line-height:1.68;font-kerning:normal}
.native{font-family:Thimfora}.roman{font-family:Reading}
.gloss{color:#554c41}.source{color:#191811}
.actions{padding:.25rem 0 1rem}
footer{border-top:1px solid var(--rule);padding-top:1rem}
@media(max-width:950px){.cols{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:540px){.cols{grid-template-columns:1fr}input[type=search]{flex-basis:100%}}
</style>
<header><div><div class="author">Francis Bacon &nbsp; · &nbsp; 1605</div>
<h1>The Advancement of Learning</h1>
<small>Passage index &nbsp; · &nbsp; Literary revision &nbsp; · &nbsp; 1,107 spreads</small></div>
<div class="actions"><a href="../__NATIVE__">Native manuscript</a> &nbsp; <a href="textual-notes.txt">Reading notes</a></div></header>
<nav aria-label="Passage search">
<input id="q" type="search" aria-label="Find a phrase" placeholder="Search the source, gloss or transliteration">
<select id="part" aria-label="Section"><option value="">Entire book</option><option>Title page</option><option>Book I</option><option>Book II</option></select>
<form id="jump"><label>Page <input id="page" type="number" min="1" max="2214" required></label> <button>Go</button></form>
<button id="clear">Reset</button></nav>
<div class="actions"><span id="status" role="status"></span><button id="prev">Previous</button><button id="next">Next</button></div>
<main id="list"></main>
<footer>Page numbers refer to the native manuscript. Choose either page to see its whole spread. The source keeps the supplied spelling and gaps. New vocabulary and readings of damaged text are provisional.</footer>
<script id="records" type="application/json">__DATA__</script>
<script>
const byId=id=>document.getElementById(id), rows=JSON.parse(byId('records').textContent);
const fold=s=>s.normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase().replace(/\\s+/g,' ').trim();
const keys=rows.map(r=>fold([r[3],r[4],r[6]].join(' ')));
const labels=['Vayrshemon','Transliteration 7','Construction gloss','Supplied source'];
const styles=['native','roman','gloss','source'];
const groups=new Map();
for(let i=0;i<rows.length;i++){let n=rows[i][0];if(!groups.has(n))groups.set(n,[]);groups.get(n).push(i)}
let hits=[],pos=0,browse=true;
function search(term,part){
 const t=fold(term);
 return rows.map((r,i)=>i).filter(i=>(!part||rows[i][1]===part)&&keys[i].includes(t))
}
function show(){
 const n=hits[pos],page=browse?n:rows[n]?.[0];
 const batch=browse?groups.get(n):hits.slice(pos,pos+6);
 byId('list').replaceChildren();byId('page').value=page||'';
 byId('status').textContent=!hits.length?'No matches':browse?
 'Pages '+n+'–'+(n+1)+' · '+rows[batch[0]][1]:
 'Matches '+(pos+1)+'–'+(pos+batch.length)+' of '+hits.length;
 byId('prev').disabled=pos===0;byId('next').disabled=pos+(browse?1:6)>=hits.length;
 for(let i of batch){
   const [num,section,ref,source,gloss,text,roman]=rows[i],a=document.createElement('article');
   const head=document.createElement('div');head.className='ref';
   head.textContent=section+' · Pages '+num+'–'+(num+1)+' · Source '+ref;
   if(!browse){const link=document.createElement('a');link.href='#p'+num;link.textContent='See spread';link.onclick=e=>{e.preventDefault();go(num)};head.append(link)}
   const box=document.createElement('div');box.className='cols';
   for(let j=0;j<4;j++){
     const cell=document.createElement('div'),label=document.createElement('h2'),p=document.createElement('p');
     label.textContent=labels[j];p.textContent=[text,text,gloss,source][j];p.className=styles[j];
     if(j===1)p.setAttribute('aria-label',roman);
     cell.append(label,p);box.append(cell)
   }
   a.append(head,box);byId('list').append(a)
 }
 if(browse && location.hash!=='#p'+n){try{history.replaceState(null,'','#p'+n)}catch(e){if(e.name!=='SecurityError')throw e}}
}
function filter(){
 const term=byId('q').value,part=byId('part').value;
 browse=!term.trim();
 hits=browse?[...groups.keys()].filter(n=>!part||rows[groups.get(n)[0]][1]===part):search(term,part);
 pos=0;show()
}
function go(n){
 byId('q').value='';byId('part').value='';browse=true;hits=[...groups.keys()];
 pos=Math.max(0,hits.indexOf(n%2?n:n-1));show();window.scrollTo(0,0)
}
byId('prev').onclick=()=>{pos-=browse?1:6;show()};
byId('next').onclick=()=>{pos+=browse?1:6;show()};
byId('q').oninput=byId('part').onchange=filter;
byId('jump').onsubmit=e=>{e.preventDefault();go(Number(byId('page').value))};
byId('clear').onclick=()=>go(1);
go(Number(location.hash.slice(2))||1)
</script></html>"""


def run():
    native = BOOK / (BOOK.name + ".vay")
    layout = read("layout-validation.json")
    assert layout["sha256"] == sha256(native.read_bytes()).hexdigest()
    data = read("ledger.json.gz")["units"]
    source_check(data)
    spreads = read("page-index.json")["spreads"]
    page = {uid: s["leftPage"] for s in spreads for uid in s["unitIds"]}
    assert list(page) == [u["id"] for u in data]
    orth = ROOT / "Saves/Archive/Shakespeare Project 0.13/Language/orthography.json"
    roman = str.maketrans(json.loads(orth.read_bytes())["romanBySlot"])
    rows = [
        [
            page[u["id"]],
            u["chapter"],
            u["reference"],
            u["source"],
            u["gloss"],
            u["text"],
            u["text"].translate(roman),
        ]
        for u in data
    ]
    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    template = HTML.replace("1,107 spreads", f"{len(spreads):,} spreads").replace(
        'max="2214"', f'max="{layout["pages"]}"'
    )
    for slot, file, digest in [
        (
            "__SCRIPT_FACE__",
            "Thimfora_79.ttf",
            "a9bb4075285df9acf2bf75c08446d44cfd83b29f6940937671cc07bd68f9f6cc",
        ),
        (
            "__ROMAN_FACE__",
            "Transliteration/transliteration 7.ttf",
            "9ba7c6f12d40ea8a0aafb8f07a69f8b65b424e374c6da95235a45edeb6292c52",
        ),
    ]:
        blob = (ROOT / "Inputs/font files" / file).read_bytes()
        assert sha256(blob).hexdigest() == digest
        template = template.replace(slot, "data:font/ttf;base64," + b64encode(blob).decode("ascii"))
    out = template.replace("__NATIVE__", quote(native.name)).replace("__DATA__", payload)
    target = WORK / "Open the passage index.html"
    target.write_text(out, "utf8")
    saved = target.read_text("utf8").split('type="application/json">')[1].split("</script>")[0]
    assert json.loads(saved) == rows
    print(len(rows), "passages in", target)


if __name__ == "__main__":
    run()
