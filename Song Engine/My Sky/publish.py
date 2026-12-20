"""Publish the checked master, full-frame poster and a small offline review player."""
from pathlib import Path
import csv, json, hashlib, subprocess, shutil, html
from urllib.parse import quote
base=Path(__file__).resolve().parent
engine=base.parent
work=engine.parent/'.local/MySky'
esc=html.escape
def read(p):return json.loads(p.read_text(encoding='utf8'))
s=read(base/'Performance.json')
verified=read(base/'Film checks.json')
master=engine/verified['file']
def hashfile(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert hashfile(work/'My Sky.mp4')==verified['sha256']
if not master.exists():
    with (work/'My Sky.mp4').open('rb') as src,master.open('xb') as dst:shutil.copyfileobj(src,dst,1048576)
assert hashfile(master)==verified['sha256']
poster=base/'Rô’nabūor - Video Card.png'
subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(master),'-vf','select=eq(n\\,90)','-frames:v','1',str(poster)],check=True)
source=engine.parent/'Special Projects/Beyond Ragume/02'
written=[r for part in read(source/'Song ledger.json') for r in part['rows']]
def label(t):
    sec=int(t)
    return f'{sec//60}:{sec%60:02d}'
def texts(row):
    words=row['words']
    for col in range(4):
        order=sorted(words,key=lambda w:w['order']) if col==3 else words
        fields=[]
        for w in order:
            tok=w['cols'][col]
            if col in w.get('shared',[]) and fields and fields[-1]==tok:continue
            fields.append(tok)
        yield (' · ' if col==2 else ' ').join(fields)
rows=[];navigation=[]
with (base/'Timed lyrics.tsv').open('w',encoding='utf-8-sig',newline='') as out:
    t=csv.writer(out,delimiter='\t')
    t.writerow(['Start','Release','Section','Sung line','Native · Thimfora 79','Transliteration 7','Construction gloss','English','Submitted line','Submitted spelling'])
    for p in s['pages']:
        navigation.append((p['a'],p['name']))
        for j in p['rows']:
            row=s['rows'][j]
            n,v,g,e=texts(row);key=row['key'];a=row['a'];b=row['b']
            sourceLine=written[int(key)-1]['sung'] if key.isnumeric() else ''
            t.writerow([a,b,p['name'],j+1,n,v,g,e,key if sourceLine else '',sourceLine])
            rows.append(f'<button data-time="{a}" data-end="{b}"><small>{label(a)}</small><span>{esc(v)}</span><i>{esc(e)}</i></button>')
navigation=[(0,'Title')]+navigation+[(167.1,'Closing card')]
links=''.join(f'<button data-time="{t}">{label(t)} &nbsp; {esc(c)}</button>' for t,c in navigation)
head="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Rô’nabūor · My Sky</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;background:#071127;color:#e9f4ff;width:min(96%,1400px);font:17px/1.48 Georgia,serif}
h1,h2{font-weight:400;margin:.55em 0}h1{font-size:clamp(25px,3.3vw,40px)}header{display:flex;align-items:baseline;justify-content:space-between;gap:10px;flex-wrap:wrap}
a,small,nav button,footer{font:500 14px/1.5 'Segoe UI',sans-serif;color:#9dddff}header a{margin-right:14px}a:hover{color:white}
main{display:grid;grid-template-columns:1fr 228px;gap:22px;align-items:start}video{width:100%;height:auto;display:block;background:#06112a}
nav{display:grid;gap:5px}button{font:inherit;background:#112144;color:inherit;text-align:left;cursor:pointer;border:0;padding:8px 12px;border-radius:4px}
nav button{font-size:14px}button:hover,button.active{background:#225278;color:white}nav button:first-child,nav button:last-child{color:#ddd6ff}
section{display:grid;gap:3px}section button{display:grid;gap:12px;grid-template-columns:56px 1fr 1fr;align-items:center;padding:11px 12px}i{color:#c3dcf5}
p{max-width:76ch;color:#bfd5ec}footer{padding:26px 0 36px}
@media(max-width:950px){main{display:block}nav{grid-template-columns:repeat(auto-fit,minmax(164px,1fr));margin-top:12px}section button{grid-template-columns:46px 1fr}i{grid-column:2}}
</style>"""
body=f'''<header><h1>Rô’nabūor &nbsp;·&nbsp; My Sky</h1><div><a href="../{quote(master.name)}">Open film</a><a href="{quote(poster.name)}">Video card</a><a href="Timed%20lyrics.tsv">Timed sheet</a></div></header>
<main><video controls playsinline preload="metadata" poster="{quote(poster.name)}" src="../{quote(master.name)}"></video><nav aria-label="Scenes">{links}</nav></main>
<h2>The sung words</h2><p>An apple seed hears thunder on its journey across the sea. The sound stays with it on dry land. Choose a line to hear the moment in the recording.</p>
<section>{''.join(rows)}</section><footer>Naraphim · Song Engine &nbsp; / &nbsp; Lunar map from the <a href="https://science.nasa.gov/svs/cgi-moon-kit/">NASA CGI Moon Kit</a> · NASA GSFC, Arizona State University and Ernie Wright</footer>'''
js="""<script>
const player=document.querySelector('video'),lines=Array.from(document.querySelectorAll('section button'))
for(const b of document.querySelectorAll('[data-time]'))b.addEventListener('click',()=>{
 player.currentTime=Math.max(0,Number(b.dataset.time)-(b.closest('nav')?.tagName==='NAV' ? 0.65:0.38))
 player.play()
 const rect=player.getBoundingClientRect()
 if(rect.top<0||rect.bottom>window.innerHeight)player.scrollIntoView({block:'start',behavior:'instant'})
})
function draw(){for(const b of lines)b.classList.toggle('active',player.currentTime>=Number(b.dataset.time)&&player.currentTime<Number(b.dataset.end))}
player.addEventListener('timeupdate',draw)
player.addEventListener('seeked',draw)
</script></html>"""
(base/'Play My Sky.html').write_text(head+body+js,encoding='utf8')
print(master,master.stat().st_size,len(rows),'lines,',len(navigation),'navigation entries')
