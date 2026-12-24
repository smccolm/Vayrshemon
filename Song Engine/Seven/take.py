"""A cue line gives a score row or vocalise, each attack in seconds, then release.
A suffix after / selects sung words. Blank lines turn a page. Map digits count
English words per highlight. Digits after : put them in sung order."""
from lines import *
import render as R
from copy import deepcopy
from collections import Counter
import re
maps={
'15':'112 112 2 22 11:10 11 12:10 11 11 12:10 212 11 113 113 2 22 11 1111:2301',
'20':'12 112:201 12 112:201 112 22:10 1111 22:10 112:201 1112:2301 112 112 22:10 12 12 111:120 12 2',
'16':'111 212 11 21 212 211 11 21 111:120 212 212:021 2121 21 112:201 1 211 221 11',
'12':'11 21 1 21 21 21 121 1 12 112:201 11 212 211 12 1111:2301 12 111 111 111 22 22 1',
'10':'11 22 22 1 122 21 212 1 11 22 22 2 111 11 112:120 1 1 112:201 11 112:201 1 112:201 22 2 2',
'09':'11:10 11 1111 111:120 111:120 1112:2301 112:201 22 112 212 21 21 21 112 212 112 2112:2301 1 11 11 11',
'19':'212 211 2111:3021 11 12 12 222 111 111 12 211 2 2 2 1112:3402 1211 111 2'}
# Explicit overrides for clauses whose English syntax crosses a word boundary.
special={('19',2):['for?@3','Who@0','are you@1','waiting@2'],
         ('19',14):['in@2','the morning?@3','Is he@0','coming@1']}
def words(n,i):
    r=catalog(n)[i]
    native,reading,english=map(R.cut,[r['native'],r['reading'],r['meaning']])
    gloss=R.gloss(r['gloss'])
    if r['gloss']=='Sung sound':gloss=['vocalise']*len(reading)
    sizes,_,order=maps[n].split()[i].partition(':')
    order=list(map(int,order)) if order else list(range(len(sizes)))
    points=np.cumsum([0]+list(map(int,sizes)))
    en=[' '.join(english[a:b]) for a,b in zip(points,points[1:])]
    if (n,i) in special:
        tuples=[u.split('@') for u in special[n,i]]
        en=[s for s,_ in sorted(tuples,key=lambda t:t[1])]
        order=[int(idx) for _,idx in tuples]
    assert len(order)==len(reading)==len(native)==len(gloss) and ' '.join(en)==' '.join(english) and sorted(order)==list(range(len(order))), (n,i,reading,en,english,order)
    return [dict(cols=[a,b,c,en[o]],order=o,shared=[2] if c=='vocalise' else []) for a,b,c,o in zip(native,reading,gloss,order)]
def sung(n,key):
    if n=='16' and key in ('chase','drop','call'):
        ws=words(n,16)[1:] if key=='call' else words(n,5)
        tail='ibe' if key=='chase' else 'ebe'
        for c in (0,1):ws[0]['cols'][c]+=tail
        return ws
    if key[0].isdigit():
        i,_,seq=key.partition('/')
        ws=words(n,int(i))
        if seq:
            ws=[deepcopy(ws[int(j)]) for j in seq]
            if (n,key)==('15','17/012'):
                for j,w in enumerate(ws):w['cols'][3]=['With','you','I…'][j];w['order']=j
            if (n,key)==('15','17/01'):ws[0]['cols'][3]='With'
            if (n,key)==('09','0/1'):ws[0]['cols'][3]='Wake!'
            if (n,key)==('09','3/2'):ws[0]['cols'][3]='Dance!'
            if (n,key)==('12','20/0111'):
                for w in ws[1:-1]:
                    for c in (0,1,3):w['cols'][c]=w['cols'][c].rstrip('?')+','
        ranks=sorted(range(len(ws)),key=lambda j:ws[j]['order'])
        for j,w in enumerate(ws):w['order']=ranks.index(j)
        return ws
    return [dict(cols=[a,a,'vocalise',a],order=j,shared=[2]) for j,a in enumerate(key.split('-'))]
def compile_song(n):
    fact=read(sub(n)/'facts.json')
    assert hashlib.sha256(paths[n].read_bytes()).hexdigest()==fact['hash']
    score=scores[n];vis,take,name=editions[n]
    meta=dict(artist='Naraphim',title=score['title'],scriptTitle=score['native'],subtitle=score['english'],language='Vayrshemon')
    s=dict(title=score['title'],roman='AB'[take],design=meta,visual=vis,movement=name,number=n,audioHash=fact['hash'],source=fact['link'],length=fact['seconds'],pages=[],rows=[])
    parts=(D/(n+'.txt')).read_text('utf8').strip().split('\n\n')
    for part in parts:
        first=len(s['rows'])
        for cue in part.splitlines():
            if cue.startswith('#'):continue
            src,*timing=cue.split()
            terms=sung(n,src)
            t=list(map(float,timing))
            assert len(terms)+1==len(t) and min(np.diff(t))>.065 and t[-1]<=s['length']+.1,(n,cue)
            for w,a,b in zip(terms,t,t[1:]):
                w.update(a=a,b=b)
                assert not (set(w['cols'][0])-R.glyphs),(n,src,w)
            s['rows'].append(dict(key=src,a=t[0],b=t[-1],words=terms))
        rows=list(range(first,len(s['rows'])))
        assert 1<=len(rows)<=6
        group=s['rows'][first:]
        a=min(r['a'] for r in group);b=max(r['b'] for r in group)
        if s['pages']:assert s['pages'][-1]['b']<=a,(n,group[0]['key'],a,s['pages'][-1]['b'])
        label=' '.join(t for t,_ in R.tokens_for(group[0],3)).strip('.,')
        s['pages'].append(dict(rows=rows,a=a,b=b,name=label))
    s['outro']=min(s['length'],s['pages'][-1]['b']+.45)
    return s
if __name__=='__main__':
    for n in editions:
        for i in range(len(catalog(n))):
            try:words(n,i)
            except Exception as e:print(e)
        if (D/(n+'.txt')).exists():
            s=compile_song(n)
            print(n,len(s['pages']),len(s['rows']))
