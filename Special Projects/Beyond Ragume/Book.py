"""Offline songbook with the submitted style, singing guide and native lyrics."""
import json, base64, re, html
from pathlib import Path
from fontTools.ttLib import TTFont
from html.parser import HTMLParser

base=Path(__file__).resolve().parent
esc=html.escape
def read(name):return json.loads((base/name).read_text(encoding='utf8'))
data=read('Scores.json')
takes=read('Takes.json') if (base/'Takes.json').exists() else {}
face=base.parents[1]/'data/runtime-fonts/Thimfora_79.ttf'
font=base64.b64encode(face.read_bytes()).decode()
glyphs=set(map(chr,TTFont(face).getBestCmap()))
index=[]; texts=[]; links=set()
for s in data:
    n=s['n']
    title=esc(s['title'])
    en=esc(s['english'])
    bpm=s['style'].split(' BPM')[0]
    listen=[]
    for label,(url,duration) in zip('AB',takes.get(n,[])):
        assert re.fullmatch('https://suno.com/song/[0-9a-f-]{36}',url) and url not in links
        links.add(url)
        listen.append(f'<a class="take" href="{url}" target="_blank" rel="noopener">▶ {label} &nbsp;{esc(duration)}</a>')
    if not listen:
        listen.append(f'<a class="scorelink" href="#s{n}">Read score</a>')
    index.append(f'<li><a href="#s{n}"><small>{n}</small><span><strong>{title}</strong><br>{en}</span></a><span>{esc(s["genre"])} · {bpm} BPM</span><div>{"".join(listen)}</div></li>')
    rows=[]
    for part in s['sections']:
        rows.append('<section><h3>'+esc(part['cue'][1:-1].replace(' | ',' · '))+'</h3>')
        for r in part['rows']:
            native=r['native'].strip('()').replace('…','...').replace('-',' ')
            assert set(native)<=glyphs,(n,native,set(native)-glyphs)
            cls="reply" if r['echo'] else "line"
            rows.append(f'<div class="{cls}"><div><div class="native" aria-hidden="true">{esc(native)}</div>{esc(r["reading"])}</div><i>{esc(r["meaning"].strip("()"))}</i></div>')
        rows.append('</section>')
    texts.append(f'''<article id="s{n}"><small>{n} &nbsp; / &nbsp; {esc(s["genre"])} · {bpm} BPM requested</small><h2>{title}</h2>
    <em>{en}</em><p>{esc(s["aim"])}</p><div>{"".join(listen) if n in takes else "Score ready · awaiting Suno generation"}</div>
    <details><summary>Style and singing sheet</summary><h3>Style</h3><pre class="style">{esc(s['style'])}</pre><h3>Suno lyrics</h3><pre class="score">{esc(s["lyrics"])}</pre></details>
    {''.join(rows)}<a href="#album">↑ All songs</a></article>''')
css="""@font-face{font-family:Thimfora;src:url(data:font/ttf;base64,FONTDATA)}*{box-sizing:border-box}
body{background:#f9f5ea;color:#113a38;font:18px/1.48 Georgia,serif;margin:0}main,header>div,nav>div{width:min(92%,1010px);margin:auto}
header{background:#103f3e;color:#fffaee;border-bottom:5px solid #c47d4f;padding:48px 0 38px}
small,h3,li>span,summary,nav,a.take,footer{font:600 14px/1.5 'Segoe UI',Arial,sans-serif}small,h3{letter-spacing:.07em;text-transform:uppercase;color:#9c4c2b}header small{color:#f2c99b}
h1,h2{font-weight:400;line-height:1.02;margin:12px 0;letter-spacing:-.035em}h1{font-size:clamp(45px,7vw,80px)}h2{font-size:clamp(40px,5vw,60px)}p{max-width:68ch;margin:10px 0 18px}header p{margin-bottom:0;color:#e0ede6}
nav{position:sticky;top:0;background:#f1ead9;z-index:1}nav>div{display:flex;gap:20px;flex-wrap:wrap;padding:12px 0}nav a{margin-right:auto}
li,li>a,.line,.reply{display:grid;align-items:center;gap:16px}li{grid-template-columns:1.3fr 1fr auto;border-top:1px solid #cccabd;padding:16px 0}li>a{grid-template-columns:2em auto;text-decoration:none}li>span{color:#516f6e}strong{font-size:23px;font-weight:400}
a{color:#135f5d;text-underline-offset:4px}a:hover strong,a:hover{color:#963914;text-decoration:underline}a.take{background:#155655;color:#fff9eb;display:inline-block;margin:3px 6px 3px 0;padding:9px 13px;text-decoration:none;border-radius:5px}
a.take:hover{background:#954329}ol{padding:0;margin:25px 0 68px}article{border-top:3px solid #bd784c;padding:26px 0 64px;scroll-margin-top:70px}em{font-size:24px;color:#9d4b2a}
.line,.reply{grid-template-columns:1.5fr 1fr;padding:5px 0;break-inside:avoid}i{color:#505f5a;font-size:17px}.reply,.reply i{color:#087267}.reply>div{padding-left:1em}.native{font:31px/1.3 Thimfora;overflow-wrap:anywhere}
body:has(#eng:checked) i,body:has(#script:checked) .native{display:none}body:has(#eng:checked) .line,body:has(#eng:checked) .reply{grid-template-columns:1fr}
section,details{border-top:1px solid #cbc7b7;margin:22px 0;break-inside:avoid}h3{margin:14px 0 8px;font-size:13px}summary{cursor:pointer;padding-top:15px}pre{white-space:pre-wrap;font:16px/1.5 'Segoe UI',sans-serif}footer{padding-bottom:32px}
@media(max-width:780px){li,.line,.reply{display:block}li>span,li>div{display:block;margin-left:3.15rem}.reply i{padding-left:1em}nav>div{gap:8px;font-size:12px}.native{font-size:26px}}
@media print{header{padding:0;background:white;color:black}header p,header small{color:#163530}nav,a.take,details,article>a{display:none}article{break-before:page}li{padding:6px}body,.line i,.reply i{font-size:11pt}.native{font-size:17pt}}"""
page=f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Beyond Ragume · Vayrshemon songbook</title><style>{css.replace('FONTDATA',font)}</style></head>
<body id="album"><header><div><small>Vayrshemon &nbsp; / &nbsp; Suno v6-mini</small><h1>Beyond Ragume</h1>
<p>A red ribbon flies from a ship’s mast. When it crosses the sea again, it carries the summer harvest. Follow the voyage through ten voices.</p></div></header>
<nav><div><a href="#album">All songs</a><label><input id="script" type="checkbox"> Hide Thimfora</label><label><input id="eng" type="checkbox"> Hide English</label></div></nav>
<main><p>{len(takes)} of {len(data)} songs recorded · {len(links)} takes on Suno</p><ol>{''.join(index)}</ol><p>Choose a title for the words. Indented lines answer the lead. A and B are Suno takes of the same score. Tempos are requested values. Sung phrasing and words can vary.</p>
{''.join(texts)}<footer>17 December 2026 · Thimfora 79 · Transliteration 7 · English<br>Advanced · Female · Auto duration · Normal variety · Weirdness and Style Influence 50% · Personalize and Max Mode off</footer></main></body></html>'''
HTMLParser().feed(page)
assert page.count('<article ')==10 and page.count('class="reply"')==80
(base/'Beyond Ragume.html').write_text(page,encoding='utf8')
print(len(links),'distinct take links and all native lyrics verified.')
