"""Install independent search results in the issued indexes and preserve the earlier volumes."""

from tools.bacon_register import *
from tools.automation_indexes import PAGES
from tools.bacon_literary import OLD
from urllib.parse import quote
from base64 import b64encode
from shutil import copy2
from html import escape

INDEX = "Open the Bacon supplement.html"
BASE = "../" + quote(NAME) + "/"
LINK = BASE + quote(INDEX)
NAV = '<a href="' + LINK + '">Bacon · The Advancement of Learning</a>'
ARCH = OLD.parent.parent


def install(p, content):
    bs = content.encode("utf8")
    if p.exists():
        if p.read_bytes() == bs:
            return
        before = ARCH / p.relative_to(SAVES)
        if not before.exists():
            before.parent.mkdir(parents=True, exist_ok=True)
            copy2(p, before)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(bs)


def compact(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


LOOKUP = """(()=>{
const data=__DATA__,url=__URL__,query=document.getElementById('query')||document.getElementById('q');
const box=document.createElement('div');box.id='bacon-search';query.insertAdjacentElement('afterend',box);
const norm=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim();
const index=data.map(([id,title,roman,desc])=>[id,title,roman,norm(title),norm(roman),norm(desc)]);
function list(){const s=norm(query.value);box.replaceChildren();if(!s)return;
 const hits=index.filter(x=>x.slice(3).some(z=>z.includes(s))).sort((a,b)=>rank(b)-rank(a));
 function rank(x){return x[3]===s||x[4]===s?4:x[3].startsWith(s)||x[4].startsWith(s)?3:x[3].includes(s)||x[4].includes(s)?2:1}
 if(!hits.length)return;
 const summary=document.createElement('div');summary.style='color:#75492b;font-size:.87em;margin-top:.7em';summary.textContent='Bacon · '+hits.length+' matches';box.append(summary);
 for(const [key,title,roman] of hits.slice(0,5)){const a=document.createElement('a');a.href=url+'#'+encodeURIComponent(key);a.textContent=title+(roman?' · '+roman:'');a.style='display:inline-block;margin:.28em .82em .28em 0';box.append(a)}
 if(hits.length>5){const more=document.createElement('a');more.href=url+'#search='+encodeURIComponent(query.value);more.textContent='All Bacon matches';box.append(more)}
}query.addEventListener('input',list);list()})();"""
HTML = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Bacon · Vayrshemon vocabulary</title>
<style>@font-face{font-family:thim;src:url(data:font/ttf;base64,__FONT__)}
*{box-sizing:border-box}body{max-width:1160px;margin:auto;padding:2rem 4%;font:17px/1.52 Georgia,serif;color:#252920;background:#faf8f1}
header{border-top:5px solid #373e37;border-bottom:1px solid #b5ac97;padding:1em 0}
h1,h2,h3,p{margin:.24em 0 .65em}h1{font-weight:400;font-size:clamp(1.9em,4vw,2.75em);line-height:1.15}
h2{font-size:1.53em;font-weight:400;line-height:1.2}h3,small,nav,label,#total,.kind{font:14px/1.5 system-ui,sans-serif;color:#635940}
.kind,h3{font-size:13px;text-transform:uppercase;letter-spacing:.10em}h3{margin-top:1.6em}
a{color:#215552;text-underline-offset:3px}nav a{margin-right:1.2em;display:inline-block;padding:.23em 0}
main{display:grid;grid-template-columns:30% 1fr;gap:5%;margin-top:1.55em}
aside{min-width:0}input,select{display:block;width:100%;font:inherit;padding:.37em;margin:.3em 0 .46em;background:#fffef9;border:1px solid #bdb6a4;color:inherit}
#list{overflow-y:auto;max-height:67vh;margin-top:.7em}#list a{display:block;border-bottom:1px solid #ddd6c7;padding:.55em .5em;text-decoration:none}
#list a[aria-current=true]{background:#e9e5d5;border-left:3px solid #936436}
article{min-width:0;overflow-wrap:anywhere;padding-bottom:1em}.native{font:25px/1.7 thim}.head{font-size:34px}
.quote{border-left:3px solid #af9766;padding:.1em 1.2em;margin:.7em 0 1.2em}.source{color:#60452c}.gloss{font:15px/1.6 Georgia,serif;color:#666154}
.links a{display:inline-block;margin:.18em .85em .18em 0}footer{border-top:1px solid #b5ac97;padding-top:.6em;color:#6e685c}
@media(max-width:740px){body{padding:1em}main{display:block}#list{max-height:190px;margin-bottom:1.4em}.native{font-size:21px}.head{font-size:28px}}</style>
<header><div class="kind">Vayrshemon · Francis Bacon · 1605</div><h1>The Advancement of Learning</h1>
<nav><a href="#bac_onym_london">Native names</a><a href="#bac_learning">Dictionary</a><a href="#choice-1">Word choices</a><a href="#idioms">Idioms</a><a href="#grammar">Grammar</a><a href="__BOOK__">Four-column reference book</a><a href="__INDEX__">Translation</a></nav></header>
<main><aside><label for="find">Find a word or expression</label><input id="find" type="search" placeholder="London, learning, dust…" autocomplete="off">
<select aria-label="Category" id="scope"><option value="">All entries</option><option>Dictionary</option><option>Native name</option><option>Word choice</option><option>Idiom</option><option>Grammar</option><option>Related word</option></select>
<div id="total"></div><div id="list"></div></aside><article id="entry"></article></main>
<footer><small>__COUNTS__ · Native forms follow the Thimfora chart. Pronunciations and new senses are provisional. Examples reproduce the revised manuscript.</small></footer>
<script id="data" type="application/json">__DATA__</script><script>
const $=s=>document.getElementById(s),items=JSON.parse($('data').textContent),book='__INDEX__';
const esc=s=>String(s||'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const fold=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim();
const anchor=(key,label)=>'<a href="#'+encodeURIComponent(key)+'">'+esc(label)+'</a>';
const label=e=>e.label+(e.roman?' · '+e.roman:'');
const links=ids=>'<div class="links">'+ids.map(k=>anchor(k,label(items[k]))).join(' ')+'</div>';
const passage=x=>'<div class="quote"><div class="native">'+esc(x.text)+'</div><p>'+esc(x.roman)+'</p><p class="gloss">'+esc(x.gloss)+'</p>'+(x.english?'<p class="source">'+esc(x.english)+'</p><a href="'+book+'#p'+x.page+'">'+esc(x.section)+' · '+esc(x.reference)+' · pp. '+x.page+'–'+(x.page+1)+'</a>':'')+'</div>';
const keys=Object.keys(items),idx=keys.map(k=>{let x=items[k];return [k,fold(x.label),fold(x.roman||''),fold([x.meaning,x.form,...(x.keys||[]).map(a=>label(items[a]))].join(' '))]});
let current='',size=45;
function find(){let q=fold($('find').value),scope=$('scope').value;
 let hits=idx.filter(([k,t,r,m])=>(!scope||items[k].type===scope)&&(!q||[t,r,m].some(s=>s.includes(q))));
 function score(x){return x[1]===q||x[2]===q?3:x[1].startsWith(q)||x[2].startsWith(q)?2:x[3].includes(q)?0:1}
 if(q)hits.sort((a,b)=>score(b)-score(a));
 $('total').textContent=hits.length.toLocaleString()+' entries';
 $('list').innerHTML=hits.slice(0,size).map(([k])=>'<a href="#'+encodeURIComponent(k)+'" aria-current="'+(k===current)+'">'+esc(label(items[k]))+'</a>').join('');
 if(hits.length>size){const el=document.createElement('button');el.textContent='More results';el.onclick=()=>{size+=80;find()};$('list').append(el)}
 return hits;}
function show(k){let e=items[k];if(!e)return;current=k;
 let t='<div class="kind">'+e.type+(e.page?' · supplement p. '+e.page:'')+'</div>';
 if(e.form)t+='<div class="native head">'+esc(e.form)+'</div>';
 t+='<h2>'+esc(label(e))+'</h2>';
 if(e.pos)t+='<small>'+esc(e.pos)+(e.ipa?' · /'+esc(e.ipa)+'/':'')+'</small>';
 if(e.phrase)t+=passage(e.phrase);
 t+='<p>'+esc(e.meaning)+'</p>';
 if(e.definition)t+=passage(e.definition);
 if(e.keys){t+=links(e.keys);for(const other of e.keys){const z=items[other];t+='<h3>'+esc(label(z))+'</h3>'+passage(z.example)}}
 if(e.example)t+='<h3>In the manuscript</h3>'+passage(e.example);
 if(e.usage?.length)t+='<h3>Word choices</h3>'+links(e.usage);
 if(e.related?.length)t+='<h3>Related readings</h3>'+links(e.related);
 if(e.instances?.length>1)t+='<details><summary>'+e.instances.length+' passages</summary><div class="links">'+e.instances.map(([p,r])=>'<a href="'+book+'#p'+p+'">'+esc(r)+'</a>').join(' ')+'</div></details>';
 $('entry').innerHTML=t;find();}
function openEntry(){let k=decodeURIComponent(location.hash.slice(1));if(k.startsWith('search=')){$('find').value=k.slice(7);$('scope').value='';query();return}
 if(k==='grammar')k='rule-native-names';if(k==='idioms')k=keys.find(i=>items[i].type==='Idiom');
 let e=items[k]||items.bac_onym_london;$('scope').value=e.type;$('find').value='';size=45;show(items[k]?k:'bac_onym_london');$('list').scrollTop=0;}
function query(){size=45;let hits=find();if(hits.length)show(hits[0][0]);else $('entry').textContent='No matching entry. Try a shorter form or another category.'}
$('find').oninput=query;$('scope').onchange=query;window.onhashchange=openEntry;openEntry();
</script></html>"""


def publish(draft=False):
    w = SC if draft else SW
    data = read(w / "register.json.gz")
    pages = (
        {}
        if draft
        else {i: s["leftPage"] for s in read(w / "page-index.json")["spreads"] for i in s["unitIds"]}
    )
    loc = (
        {}
        if draft
        else {i: s["leftPage"] for s in read(WORK / "page-index.json")["spreads"] for i in s["unitIds"]}
    )
    table = {}
    for k, e in {**data["entries"], **data["linked"]}.items():
        item = {
            a: e[a]
            for a in (
                "label",
                "form",
                "roman",
                "pos",
                "meaning",
                "example",
                "definition",
                "ipa",
                "related",
                "usage",
            )
            if a in e
        }
        item.update(
            type="Related word"
            if k in data["linked"]
            else "Native name"
            if e["pos"] == "proper"
            else "Dictionary",
            page=pages.get("d." + k),
            instances=[[loc.get(pid), pid[4:]] for pid in e["passages"]],
        )
        table[k] = item
    for g in data["groups"]:
        table[g["id"]] = dict(g, type="Word choice", page=pages.get("g." + g["id"]))
    for e in data["idioms"]:
        table[e["id"]] = dict(e, type="Idiom", page=pages.get(e["id"] + "a"))
    for k, r in data["rules"].items():
        table["rule-" + k] = dict(
            type="Grammar",
            label=k.replace("-", " ").capitalize(),
            meaning=r["rule"],
            example=r["example"],
            page=pages.get("r." + k),
        )
    for k, e in table.items():
        assert all(z in table for z in e.get("related", []) + e.get("keys", []) + e.get("usage", []))
        if e["type"] != "Related word" and not draft:
            assert e["page"]
    counts = f"{len(data['entries']):,} Bacon readings · {len(data['groups'])} word-choice groups · {len(data['idioms'])} idioms and images · {len(data['rules'])} grammar examples"
    font = b64encode((ROOT / "Inputs/font files/Thimfora_79.ttf").read_bytes()).decode()
    html = (
        HTML.replace("__FONT__", font)
        .replace("__BOOK__", quote(NAME + ".vay"))
        .replace("__INDEX__", "../" + quote(BOOK.name) + "/Working/Open%20the%20passage%20index.html")
        .replace("__COUNTS__", counts)
        .replace("__DATA__", compact(table))
    )
    lookup = LOOKUP.replace(
        "__DATA__",
        compact(
            [
                [k, e["label"], e.get("roman", ""), " ".join([e["meaning"], e.get("form", "")])]
                for k, e in table.items()
            ]
        ),
    ).replace("__URL__", compact(LINK))
    dest = SC if draft else SUP
    (dest / INDEX).write_text(html, encoding="utf8")
    (w / "bacon-search.js").write_text(lookup, encoding="utf8")
    assert json.loads(html.split('id="data" type="application/json">')[1].split("</script>")[0]) == table
    print(counts, len(table), "lookup records", flush=True)
    if draft:
        return
    reg = sha(PACKAGE / "lexicon.json")
    idx = dict(
        date=DATE,
        register=reg,
        reader=LINK,
        supplement=NAME,
        counts=counts,
        entries={
            k: dict(
                label=e["label"],
                type=e["type"],
                page=e.get("page"),
                link=LINK + "#" + quote(k),
                related=e.get("related", []),
            )
            for k, e in table.items()
        },
    )
    back = {}
    for kind, p in PAGES.items():
        t = p.read_text("utf8")
        marker = "<!-- Bacon vocabulary -->"
        if marker not in t:
            assert "</header>" in t and "</html>" in t
            t = t.replace(
                "</header>",
                marker
                + '<div style="margin:.5em 0;font-size:.89em">'
                + NAV
                + " · "
                + counts
                + "</div></header>",
                1,
            )
            t = t.replace("</html>", '<script src="' + BASE + 'Working/bacon-search.js"></script></html>', 1)
        else:
            t = re.sub(
                r"<!-- Bacon vocabulary -->.*?</div></header>",
                marker
                + '<div style="margin:.5em 0;font-size:.89em">'
                + NAV
                + " · "
                + counts
                + "</div></header>",
                t,
                count=1,
            )
        install(p, t)
        assert p.read_text("utf8").count("bacon-search.js") == 1
        back[str(p.relative_to(SAVES))] = sha(p)
        root = p.parent / "Working"
        save(root / "bacon-index.json", idx)
        if kind == "dictionary":
            copy2(SW / "bacon-senses.json.gz", root / "bacon-senses.json.gz")
        elif kind == "thesaurus":
            save(
                root / "bacon-groups.json",
                dict(
                    register=reg,
                    groups=[
                        dict(g, examples=[table[k]["example"] for k in g["keys"]]) for g in data["groups"]
                    ],
                ),
            )
        else:
            save(root / "bacon-reciprocal.json.gz", dict(register=reg, nodes=table))
    for p in SAVES.glob("Vayrshemon */Expanded vocabulary.html"):
        t = p.read_text("utf8")
        if NAV not in t and "</h1>" in t:
            install(p, t.replace("</h1>", "</h1><p>" + NAV + "</p>", 1))
    for title, target, details in [
        ("Comprehensive Vayrshemon Grammar", "grammar", data["rules"]),
        ("Vayrshemon Idiom Inventory", "idioms", data["idioms"]),
        ("Vayrshemon Dictionary", "bac_learning", idx["entries"]),
        ("Vayrshemon Thesaurus", "choice-1", data["groups"]),
    ]:
        for ed in ("Four-Column Progressive Edition", "Letter Print Edition"):
            folder = SAVES / (title + " - " + ed)
            assert folder.is_dir()
            page = folder / "The Advancement of Learning.html"
            url = LINK + "#" + target
            install(
                page,
                '<!doctype html><meta charset="utf-8"><title>Bacon · '
                + title
                + '</title><meta http-equiv="refresh" content="0;url='
                + url
                + '"><a href="'
                + url
                + '">The Advancement of Learning · '
                + title
                + "</a>",
            )
            work = folder / "Working"
            work.mkdir(exist_ok=True)
            save(work / "bacon-supplement.json", dict(register=reg, reader=url, entries=details))
    native = SUP / (NAME + ".vay")
    pub = dict(
        source=TITLE,
        sha256=sha(native),
        edition=sha(BOOK / (BOOK.name + ".vay")),
        date=DATE,
        register=reg,
        entries=len(data["entries"]),
        groups=len(data["groups"]),
        idioms=len(data["idioms"]),
        rules=len(data["rules"]),
        reciprocalLinks=sum(len(v.get("related", [])) for v in table.values()) // 2,
        lookupRecords=len(table),
        lookupPages=back,
        reader=sha(SUP / INDEX),
        script=sha(SW / "bacon-search.js"),
        receipt=read(SW / "layout-validation.json"),
    )
    assert pub["receipt"]["sha256"] == pub["sha256"]
    save(SW / "publication.json", pub)
    print("Installed into the three search pages and eight companion folders")


if __name__ == "__main__":
    publish("--draft" in sys.argv)
