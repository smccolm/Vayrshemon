"""Build a performance from the heard cues against a deduplicated lyric ledger."""
from analyse import *
from copy import deepcopy
import render as R
import library as lib
from functools import lru_cache
import re
@lru_cache
def ledger(n):
    return list({r['reading']:r for sec in score(n)['sections']for r in sec['rows']}.values())

# English in *sung* word order. The ordinal before @ selects a different
# English position. Other rows have a straightforward word correspondence.
phrases={
'09':{2:'the sail|sleeps.',5:'Bird,|teach us.',6:'How|do we|go?',14:'the ship|flies.',15:'The bird|listens,',16:'the bird|learns.'},
'14':{2:'1@the thread.|0@follow',8:'Where|does it end?',9:'In|a hand,',10:'in|a hand.',12:'In|the bride’s|hand.',14:'needle|through|the bridal cloth.',15:'Bridal cloth|for|the sea?',16:'A sail|for|the bride?',17:'When|the wind|comes,',18:'the bride|flies.'},
'19':{2:'Give|your hand.',5:'where|is a hand?',6:'1@an apple.|0@Eat',8:'1@a rose.|0@Wear',9:'An apple|falls,',10:'an apple|runs.',11:'Apples|through|the street.',12:'Rose|on|the ear,',13:'rose|in|the hair.'}}
def terms(n,key):
    if not key[0].isdigit():
        return [dict(cols=[v,v,'vocalise',v],order=j,kind='sound',shared=[2]) for j,v in enumerate(key.split('-'))]
    i,_,which=key.partition('/')
    i=int(i)
    row=ledger(n)[i]
    native,reading,english=map(R.cut,[row['native'],row['reading'],row['meaning']])
    gloss=R.gloss(row['gloss'])
    sound=gloss==['Sung sound']
    if sound:gloss=['vocalise']*len(native)
    en=phrases[n].get(i,'|'.join(english)).split('|')
    words=[]
    for j,(a,b,c,d) in enumerate(zip(native,reading,gloss,en,strict=True)):
        order=int(d[0]) if '@' in d else j
        words.append(dict(cols=[a,b,c,d.split('@')[-1]],order=order,kind='sound' if sound else 'word',shared=[2] if sound else []))
    assert ' '.join(w['cols'][3] for w in sorted(words,key=lambda w:w['order']))==' '.join(english)
    if which:
        words=[deepcopy(words[int(q)]) for q in which]
        for j,w in enumerate(words):w['order']=j
        if key=='15/001':words[1]['cols'][3]='not'
        if key=='19/1':
            words[0].update(kind='likely',nearest='plesten’mū',confidence=68,why='Faint clipped reprise under the beat at 120 s. The ending matches the repeated full-hands refrain.')
            words[0]['cols'][0]='sten’mç'; words[0]['cols'][1]='sten’mū'
    return words
def compile_take(n):
    m=score(n);info=read(cache/n/'facts.json')
    season,take=seasons[n]
    assert lib.sha(audio(n))==info['hash']
    design=dict(title=m['title'],artist='Naraphim',language='Vayrshemon',scriptTitle=m['native'],subtitle=m['english'])
    s=dict(design=design,number=n,title=m['title'],length=info['seconds'],audioHash=info['hash'],roman='AB'[take],
           movement=season,visual=10+list(seasons).index(n),source=info['link'],pages=[],rows=[])
    for group in (D/(n+'.txt')).read_text('utf8').strip().split('\n\n'):
        start=len(s['rows'])
        for line in group.splitlines():
            key,*timing=line.split()
            ts=list(map(float,timing))
            words=terms(n,key)
            assert len(ts)==len(words)+1 and min(np.diff(ts))>.07,line
            for w,a,b in zip(words,ts,ts[1:]):
                assert not set(w['cols'][0])-R.glyphs,(n,w)
                w.update(a=a,b=b)
            s['rows'].append(dict(key=key,a=ts[0],b=ts[-1],words=words))
        rows=s['rows'][start:]
        label=' '.join(x for x,_ in lib.order(next((r for r in rows if r['key'][0].isdigit()),rows[0]),3))
        s['pages'].append(dict(name=label.strip('.,'),rows=list(range(start,len(s['rows']))),a=rows[0]['a'],b=max(r['b'] for r in rows)))
    s['outro']=min(s['length'],s['pages'][-1]['b']+.49)
    lib.validate(s)
    s['scenes']=R.shotlist(s)
    R.dissolves(s)
    list(R.events(s))
    return s
if __name__=='__main__':
    for n in seasons:
        try:
            s=compile_take(n)
            print(n,len(s['rows']),len(s['pages']))
        except Exception:
            import traceback
            traceback.print_exc(limit=2)
