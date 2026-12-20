"""Prepare the singing sheets, preserving the first-person texts and exact posted variants."""
import re, sys, json, base64, html
from pathlib import Path
D=Path(__file__).resolve().parent
R=D.parents[1]
sys.path.insert(0,str(R))
from tools.dictionary_lexicon import language_set
from tools.astronomical_register import load_into
from tools.bacon_register import load_into as bacon
L,H=language_set()
L.lexicon={**H.lexicon,**L.lexicon}
load_into(L)
bacon(L)
def read(path): return path.read_text(encoding='utf8').strip()
def put(path,txt):
    if not path.exists() or read(path)!=txt.strip():path.write_text(txt.strip()+'\n',encoding='utf8',newline='\n')
def perform(line):
    cues={'Tūle':'Tyoo-leh','tūle':'tyoo-leh','Melomi':'Meh-lo-mee','melomi':'meh-lo-mee','Valene':'Va-leh-neh','valene':'va-leh-neh','Lile':'Lee-leh','lile':'lee-leh','Lym':'Lim','lym':'lim','rô':'rô','Nabyems':'Nab-yems','nabyems':'nab-yems','Būorin':'Byoo-orin','būorin':'byoo-orin','Vīlôwe':'Vai-law-weh','vīlôwe':'vai-law-weh'}
    line=re.sub(r'[^\W\d_]+',lambda m:cues.get(m[0],m[0]),line)
    for a,b in [('ėr','er'),('jzh','zh'),('ŧh','dh'),('Jzh','Zh'),('Ŧh','Dh'),('Ėr','Er')]:
        line=line.replace(a,b)
    line = line.translate(str.maketrans(dict(zip('āūēōīĀŪĒŌĪ','ay yoo ee oh ai Ay Yoo Ee Oh Ai'.split()))))
    return line.replace('nabyooor','nabyoo-or').replace('byooor','byoo-or').replace('Byooor','Byoo-or')
def song(path):
    n=path.stem
    head,*content=read(path).split('\n\n')
    key,en,genre,source,aim,style=head.splitlines()
    title=L.compile(key,initial=True)['text']
    assert len(style)<=1000
    sections=[]
    for block in content:
        label,*text=block.splitlines()
        assert label.startswith('[') and label.endswith(']'), label
        rows=[]
        initial=True
        for line in text:
            if line.startswith('@'):
                rows.extend(sections[int(line[1:])-1]['rows'])
                continue
            a,translation,*custom=line.split('|')
            echo=a.startswith('(')
            a=a.strip('()')
            if a.startswith('~'): native=a[1:]; gloss='Sung sound'
            else:
                try:x=L.compile(a.replace('…','.'),initial=initial)
                except Exception as err:raise RuntimeError((n,a,err)) from err
                native=x['text']; gloss=x['gloss']
                if a.endswith('…'):native=native.rstrip('.')+'…'
            if echo:native='('+native+')';translation='('+translation+')'
            initial=native.strip('()').endswith(('.','?','!','…'))
            roman=L.reading(native)
            sung=custom[0] if custom else perform(roman)
            rows.append(dict(analysis=a,native=native,reading=roman,meaning=translation,gloss=gloss,sung=sung,echo=echo))
        sections.append(dict(cue=label,rows=rows))
    def sheet(kind):
        return '\n\n'.join('\n'.join([s['cue']]+[r[kind] for r in s['rows']]) for s in sections)
    folder=D/n
    folder.mkdir(exist_ok=True)
    fields=dict(title=L.reading(title),style=style,lyrics=sheet('sung'))
    for f,t in [('Suno lyrics',fields['lyrics']),('Style',style),('Title',fields['title']),('English',sheet('meaning')),('Lyrics - Transliteration 7',sheet('reading'))]:
        put(folder/(f+'.txt'),t)
    put(folder/'Song ledger.json',json.dumps(sections,ensure_ascii=False,indent=2))
    print(n,fields['title'],en,len(fields['lyrics']),len(style))
    if n in sys.argv:
        print('\n'.join(s['cue']+'\n'+'\n'.join(r['sung'] for r in s['rows']) for s in sections if s['rows'] and not any(r is prev for early in sections[:sections.index(s)] for prev in early['rows'] for r in s['rows'])))
    return dict(n=n,native=title,english=en,genre=genre,source=source,aim=aim,sections=sections,**fields)
def main():
    songs=[song(p) for p in sorted(D.glob('[0-9][0-9].song'))]
    e=html.escape
    page=['<!doctype html><html lang="en"><meta charset="utf-8"><title>Vayrshemon · Session sheets</title><style>body{margin:3em auto;max-width:58em}pre{white-space:pre-wrap}</style>']
    for s in songs:
        page.append('<article id="take'+s['n']+'"><h1>'+e(s['english'])+'</h1>')
        for k in ('title','style','lyrics'):
            page.append('<pre id="'+k+s['n']+'">'+e(s[k])+'</pre>')
        page.append('</article>')
    put(D/'Session.html','\n'.join(page+['</html>']))
    if (D/'book.py').exists():
        from book import publish
        publish(songs)
if __name__=='__main__':main()
