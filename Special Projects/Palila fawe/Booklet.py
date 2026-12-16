"""Print-friendly, offline lyric booklet with the original Thimfora master font."""
import base64, json, html, re, sys
from pathlib import Path
from fontTools.ttLib import TTFont
from html.parser import HTMLParser
out=Path(__file__).resolve().parent
root=out.parents[1]
esc=html.escape
fontpath=root/'data/runtime-fonts/Thimfora_79.ttf'
font=base64.b64encode(fontpath.read_bytes()).decode()
glyphs=set(map(chr,TTFont(fontpath).getBestCmap()))
song=json.loads((out/'Song ledger.json').read_text(encoding='utf8'))
styles=(out/'Style.txt').read_text(encoding='utf8').strip()
suno=(out/'Suno lyrics.txt').read_text(encoding='utf8').strip()
links=[
 ('5:33','v6-mini','b8630329-8f89-4cd3-8fcf-22dbd86f17b3'),
 ('4:33','v6-mini','b81c3dae-0162-40c2-9269-f9b3c3a2e786'),
 ('1:00','v6.1 preview A','1cca8f71-a10f-4c1c-88e5-852dc9a86aac'),
 ('1:00','v6.1 preview B','fda1b669-d809-4ce3-a114-8eff276d63e3')]
takes=''.join(f'<a href="https://suno.com/song/{u}"><span>▷</span> {d} <small>{v}</small></a>' for d,v,u in links)
style="""@font-face{font-family:Thimfora;src:url(data:font/ttf;base64,BASE64) format('truetype');font-display:swap}
*{box-sizing:border-box}body{margin:0;background:#faf6eb;color:#153840;font:17px/1.55 Georgia,serif}
main,header>div,nav>div{max-width:1100px;width:92%;margin:auto}
header{background:#0b3341;color:#fff1cf;padding:32px 0 29px;position:relative;overflow:hidden}
header>div{position:relative}
svg{position:absolute;width:min(52%,700px);height:100%;top:0;right:0;opacity:.82}
b,nav,summary,h3,.takes,label,small,footer,.cue,.caps{font:600 13px/1.45 'Segoe UI',Arial,sans-serif}
.caps,h3,small{letter-spacing:.12em;text-transform:uppercase}
h1,h2{font-weight:400;line-height:1.18;margin:0}
h1{font-size:clamp(38px,5vw,65px);letter-spacing:-.028em}
header .caps{color:#acd5d1;margin-bottom:24px}
.native{font:34px/1.26 Thimfora,Georgia,serif;font-variant-ligatures:normal;overflow-wrap:anywhere}
header .native{font-size:clamp(58px,7.8vw,106px);color:#edbd74;line-height:1.08}
header p{font-style:italic;font-size:20px;margin:5px 0 23px}
.takes,nav>div{display:flex;gap:11px;flex-wrap:wrap;align-items:center}
.takes a{background:#fff1cf;color:#0b3341;display:flex;align-items:center;gap:9px;padding:7px 15px;text-decoration:none;border:1px solid #fff1cf;border-radius:3px;font-size:17px}
.takes a:nth-child(n+3){background:#0b3341;color:#c4ded8;border-color:#669092}
.takes a:hover{background:#edbd74;color:#0b3341}
.takes span{font:19px Georgia}.takes small{font-size:11px;letter-spacing:.06em}
nav{background:#f1ebdc;border-bottom:1px solid #d7cfb9;position:sticky;z-index:2;top:0;padding:12px 0}
nav>div{gap:20px}nav a{color:#16414a;text-decoration:underline;text-underline-offset:4px}
input{accent-color:#13515c}label{cursor:pointer}nav a:first-child{margin-right:auto}
#words,#notes,#prompt{scroll-margin-top:98px}
main{padding:22px 0 50px}
h2{font-size:33px;margin:18px 0 13px}
p{margin:0 0 15px}main>p{max-width:800px;font-size:18px}
section{break-inside:avoid;margin:22px 0;padding-top:16px;border-top:1px solid #b9bfaf}
.cue{display:flex;gap:18px;align-items:baseline;color:#865524;margin-bottom:9px;letter-spacing:.045em}
.cue b{font-size:12px;padding-left:2px;color:#4e7675}
.row{display:grid;grid-template-columns:minmax(0,1.9fr) minmax(0,1fr);gap:20px;align-items:center;padding:4px 0 6px}
.roman{font-size:19px}.meaning{font-style:italic;color:#50656a;font-size:17px}
.answer{color:#07686e;padding-left:26px}.answer .meaning{color:#07686e}
body:has(#hide:checked) .meaning,body:has(#roman:checked) main .native{display:none}
body:has(#hide:checked) .row{grid-template-columns:1fr}
#notes{background:#eaeade;border-top:3px solid #136569;padding:20px 28px}
#notes h2{margin-top:0}#notes h3{color:#865524;margin:16px 0 3px;letter-spacing:.055em}
#notes p{max-width:80ch}
summary{cursor:pointer;color:#0e5b61;padding:13px 0;font-size:16px}
details{border-top:1px solid #cfc7b6}
pre{white-space:pre-wrap;font:16px/1.6 'Segoe UI',Arial,sans-serif}
footer{padding-top:22px;color:#47696c}
@media(max-width:690px){.row{display:block}.meaning{font-size:16px}.native{font-size:29px}
.row{padding-top:9px}.answer{padding-left:16px}nav>div{gap:9px 15px}label{font-size:12px}
header .caps{font-size:11px}svg{opacity:.28}#notes{padding:16px}nav a:first-child{margin-right:0}
.takes a{padding:6px;gap:5px;font-size:15px}.takes small{font-size:10px}}
@page{margin:15mm 16mm}
@media print{nav,svg,.takes,details{display:none}main,header>div{width:100%}header{padding:0 0 8px;background:white}
body,header,header .caps,header .native{color:#102f35;background:white}h1{font-size:30pt}header .native{font-size:48pt}
header p{margin-bottom:0}section{margin:12px 0;padding-top:10px}.native{font-size:21pt}.meaning,.roman{font-size:11pt}#notes{break-before:page}p{font-size:12pt}}
""".replace('BASE64',font)
def sky():
    stars=[]
    for j in range(5):
        for i in range(7):
            if i+j>7 or i==6 and j==0:continue
            x=615-i*77-38*(j%2);y=325-j*70
            for end in (-38,38):
                if j<4 and i+j<7:
                    stars.append(f'<path d="M{x} {y} l{end} -70" opacity="{.58-.06*(i+j)}"/>')
            stars.append(f'<circle cx="{x}" cy="{y}" r="2.6" fill="#aed7cf"/>')
    for x,y,scale in [(270,119,1.1),(111,211,.74)]:
        stars.append(f'<path fill="#f6cf8a" stroke="none" transform="translate({x} {y}) scale({scale})" d="M0 -24 Q2 -3 16 0 Q2 3 0 24 Q-2 3 -16 0 Q-2 -3 0 -24Z"/>')
    return '<svg viewBox="0 0 640 360" aria-hidden="true" fill="none" stroke="#bfd4c9">'+''.join(stars)+'</svg>'
motifs=[
(673,'Where the net casts shade','A child grows up in the space made by the adults’ work. The first verse gives her two memories of that shelter, a hand around her own and the silver on a thumb.'),
(661,'Borrow the thumb, give back the mesh','The teacher lends the learner a measure. Giving the eye of the net back means knowing when to withdraw the guiding hand. That gesture waits until the last verse.'),
(830,'Give the setting star a sister','Choose your next guide while you can still see the first. The overlap matters. The second singer has to enter while the first is audible. The little answer “I see them both” is how the mother knows the lesson has taken.'),
(837,'To sail by the space between stars','Even when their names escape you, the interval between two stars can still guide you. The gap between two knots becomes the opening in the net. The same interval, measured against the sky, becomes a route.'),
(840,'Let the islands trade places','A change of vantage separates two islands that seemed to be one. The singers first agree on a single island. The second island opens a passage for the other boat.'),
(841,'Keep a star for the stranger','Give the visitor a mark she can recognize. The voyagers have sailed beyond their chart. The fisherwoman in the other boat sees a ship of strangers and shows them the way.'),
(829,'One night in two skies','People can pass through the same event and remember different landmarks. Here the two crews carry away different skies. Each vessel appears in the other’s eye.')]
witness=(root/'Saves/Vayrshemon Idiom Inventory - Four-Column Progressive Edition/Working/idioms.txt').read_text(encoding='utf-8-sig')
for key,label,_ in motifs:
    assert any(l.startswith('## '+label+' |') and l.endswith(' | idiom-'+str(key)) for l in witness.splitlines())
parts=[]
for i,section in enumerate(song,1):
    rows=[]
    for row in section['rows']:
        native=row['native'].strip('()').replace('…','...').replace('-',' ')
        assert set(native)<=glyphs,(native,set(native)-glyphs)
        desc=row['meaning'].strip('()')
        if desc=='◇':desc='Open vowels'
        typ='row answer' if row['echo'] else 'row'
        rows.append(f'<div class="{typ}"><div><div class="native" aria-hidden="true">{esc(native)}</div><div class="roman">{esc(row["reading"])}</div></div><div class="meaning">{esc(desc)}</div></div>')
    cue=section['cue'].strip('[]').replace(' | ',' · ')
    parts.append(f'<section><div class="cue"><b>{i:02d}</b>{esc(cue)}</div>'+''.join(rows)+'</section>')
content=''.join(parts)
notes=''.join(f'<h3>{n} &nbsp; {esc(label)}</h3><p>{esc(text)}</p>' for n,label,text in motifs)
page=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Palila fāwe · Vayrshemon</title><style>{style}</style></head>
<body><header>{sky()}<div><div class="caps">Vayrshemon &nbsp; / &nbsp; Two voices and a ship’s company</div>
<div class="native" aria-hidden="true">Palila fÅwe</div><h1>Palila fāwe</h1><p>Give the setting star a sister</p>
<div class="takes">{takes}</div></div></header>
<nav><div><a href="#words">Song</a><a href="#notes">Seven idioms</a><a href="#prompt">Suno score</a><label><input id="hide" type="checkbox"> Hide English</label><label><input id="roman" type="checkbox"> Roman only</label></div></nav>
<main><h2 id="words">The two hands</h2>
<p>At the net, a mother puts her thumb between two knots. At sea, her daughter holds a thumb between two stars. Beyond the edge of their chart, a woman in a small boat raises a hand. There is something familiar on her thumb.</p>
<p>Read the indented lines as replies. The two knocks at the beginning and end belong to the same count. <i>Kin neksus. Kinos neksus.</i></p>
{content}
<aside id="notes"><h2>The seven idioms</h2>{notes}
<h3>A new image for this song</h3><p><i>Thiril thirav’i omi. Nabūor’i omi.</i> The eye of the net. The eye of the sky. The second phrase is a new turn on the first. The numbers above refer to the Vayrshemon Idiom Inventory.</p></aside>
<h2 id="prompt">Suno score</h2>
<p>The title is the last two words of the proverb. The first part is the unaccompanied pickup. The ensemble answers on <i>Palila</i>. The longer take gives the refrain to the crew and the high reply to the soloist at about 2:31.</p>
<p>One Advanced generation on v6-mini, female lead, automatic duration, Weirdness 50%, Style Influence 50%, Normal variety, Max Mode and Personalize off. The two v6.1 clips are one-minute previews. Tempo and mode below are composition requests.</p>
<details open><summary>Style definition</summary><p>{esc(styles)}</p></details>
<details><summary>Performance text and markup</summary><p>For the voice model, <i>fāwe</i> is written <i>fay-weh</i> and <i>būorin</i> becomes <i>byoo-orin</i>. These are singing cues. The written forms above follow Transliteration 7. The sung vowels may vary between takes.</p><pre>{esc(suno)}</pre></details>
<footer>15 December 2026 · Thimfora 79 · Transliteration 7 · Vayrshemon Idiom Inventory, sections 42 and 54</footer></main></body></html>'''
assert page.count('class="roman"')==sum(len(p['rows']) for p in song)
assert page.count('https://suno.com/song/')==4
HTMLParser().feed(page)
(out/'Palila fawe.html').write_text(page,encoding='utf8')
print(len(song),'sections',page.count('class="roman"'),'lines',len(motifs),'idioms',len(page),'chars')
