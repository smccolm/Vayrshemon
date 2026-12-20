"""Editorial transcript for this recording only. No inference from scheduled line order."""
from prepare import *
import re,json,hashlib,math
from align import glyphs
score=root/'Special Projects/Beyond Ragume/02'
raw=[r for s in json.loads((score/'Song ledger.json').read_text(encoding='utf8')) for r in s['rows']]
english=[
'I am|an apple|seed.', 'Where is|my sky?', 'In|your pocket,|night.', 'Above|me,|cloth.',
'You|through@2|a storm.@3|pass@1', 'I|with@2|you.@3|go@1',
'thunder.@2|I@0|hear@1','Where is|the lightning?', 'warm@2|rain.@3|I@0|feel@1','Where is|the cloud?',
'My sky,|oh|my sky,', 'your hand|above|me.', 'My sea,|your breath.', 'me.@1|Carry@0',
'Through|night|to|a new|land,','in@2|your song.@3|I@0|sleep@1',
'The ship|on|sand.','Wind|behind|the hills.', 'In|your palm@1|I@2|tremble.@3',
'The thunder|is still|here.', 'What|in@2|your breast?@3|beats@1',
'My heart.', 'Oh,|your heart.',None]
english += english[10:16]+['your hand.@2|You@0|open@1','What|can you|see?','My sky…']
assert len(english)==len(raw)==33
variations={
 (1,0):('Há','Hô','Rô',81,'The exposed beginning is aspirated, with no clear rolled onset. The seed is introducing itself.'),
 (7,0):('Ambçorson','Ambūorson','Nabūorson',84,'Compressed nasal entrance under the preceding release. The later sand verse restores the full word.'),
 (16,3):('Ûowya.','showya.','seshowya',91,'The high held rô runs into a sibilant followed directly by owya. There is no distinct opening se.'),
 (18,1):('ëtsen','ütsen','hüthin',77,'The wind line has a short ü and a distinct ts sound followed by en. The hills follow it immediately.'),
 (30,3):('Ûuya.','shuya.','seshowya',85,'In the shorter return the consonant opens directly into a rounded vowel and ya.'),
 (32,2):('oÃoi?','ojzhoi?','ojzhowya',83,'The whisper sounds like o-zhoy. Its delayed open vowels follow separately in the echo.')}
def version(n):
    r=raw[n-1]
    roman=r['reading'].strip('()').split()
    native=r['native'].strip('()').replace('…','...').split()
    gloss=[re.sub(r'\s*\(', ' (',w.strip('.,?')).replace('you (fam.sg.)','you (fam.)').replace('I (sg.) (acc.)','I (acc.)') for w in r['gloss'].split(' · ')]
    eng=english[n-1].split('|')
    assert len(roman)==len(native)==len(gloss)==len(eng),r
    result=[]
    for j,(nat,rom,gl,en) in enumerate(zip(native,roman,gloss,eng)):
        meaning,_,ix=en.partition('@')
        w=dict(order=int(ix) if ix else j)
        if (n,j) in variations:
            nat,rom,near,confidence,why=variations[n,j]
            w.update(kind='likely',nearest=near,confidence=confidence,why=why)
        w['cols']=[nat,rom,gl,meaning]
        result.append(w)
    return result
def row_words(key):
    if key.isnumeric():return version(int(key))
    if key=='echo':
        return [dict(cols=[w.replace('…','...'),w,'here (echo)',m],order=j,kind='likely',confidence=c,nearest='kin',why='The initial consonant recedes into a sequence of shorter delayed nasal tails.',shared=[2]) for j,(w,m,c) in enumerate([('Kin…','Here…',94),('in…','here…',81),('n…','here…',66)])]
    vals={'oh':['Oh'], 'air':['Ya…','a…','a…']}[key]
    return [dict(cols=[w.replace('…','...'),w,'vocalise',w],order=j,shared=[2],kind='sound') for j,w in enumerate(vals)]
def compose():
    pages=[];rows=[]
    for line in (base/'timing.txt').read_text(encoding='utf8').splitlines():
        if not line or line.startswith('#'):continue
        if line.startswith('['):
            pages.append(dict(name=line[1:-1],rows=[]));continue
        k,*tim=line.split();ts=list(map(float,tim))
        ws=row_words(k)
        assert len(ws)+1==len(ts) and ts==sorted(ts),line
        for a,b,w in zip(ts,ts[1:],ws):
            assert b-a>.095 and set(w['cols'][0])<=glyphs,(w,set(w['cols'][0])-glyphs)
            w.update(a=a,b=b)
        pages[-1]['rows'].append(len(rows))
        rows.append(dict(key=k,words=ws,a=ts[0],b=ts[-1]))
    for p in pages:
        p.update(a=rows[p['rows'][0]]['a'],b=max(rows[i]['b'] for i in p['rows']))
    assert set(str(i) for i in range(1,34))-{w['key'] for w in rows}=={'24'}
    meta=dict(title='Rô’nabūor',scriptTitle='Rá’nabçor',subtitle='My Sky',artist='Naraphim',language='Vayrshemon',takes=[])
    return dict(title=meta['title'],design=meta,roman='I',pages=pages,rows=rows,length=173.16,outro=165.55,audioHash=hashlib.sha256(mix.read_bytes()).hexdigest())
if __name__=='__main__':
    s=compose()
    print(len(s['rows']),sum(len(w['words']) for w in s['rows']))
