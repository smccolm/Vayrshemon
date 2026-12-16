"""Build the two performance transcripts from heard events, independent of ID3 ordering."""
from pathlib import Path
import sys, json, re, math, gzip, unicodedata, functools
from fontTools.ttLib import TTFont
here=Path(__file__).resolve().parent
engine=here.parent
root=engine.parent
project=root/'Special Projects'/'Palila fawe'
study=project/'Listening study'
media=study/'Media'
cache=root/'.local'/'palila-audio'
script=root/'data/runtime-fonts/Thimfora_79.ttf'
glyphs=set(map(chr,TTFont(script).getBestCmap()))
def load(f):return json.loads(f.read_text(encoding='utf8'))
@functools.cache
def lyric_ledger():return {i+1:r for i,r in enumerate(r for s in load(project/'Song ledger.json') for r in s['rows'])}
def cut(s):return s.strip('()').replace('…','...').split()
def gloss(s):
    if s.startswith('(') and s.endswith(')'):s=s[1:-1]
    return [x.strip('.,') for x in s.split(' · ')]
# Segment delimiters in the fourth column carry the index of the sung word.
# The written net compound has two independently sung parts and a shared meaning.
maps={
4:'Where@0|the net@1|the net@1|shade,@3|casts@2',5:'my hand|in|hers.',6:'On|my mother’s|thumb,',7:'of a fish.@1|the silver@0',
8:'the thumb,@1|Borrow@0',9:'of the@2|net.@3|the eye@1|Give back@0',
10:'here.@1|One@0',11:'there.@1|One@0',12:'Between|two|knots,',13:'an eye.',
14:'of the@1|net.@2|The eye@0',15:'of the sky.@1|The eye@0',
17:'The star@0|that@1|sets…@2',18:'a sister!@1|Give her@0',19:'Ah,|sister.',
22:'here,@1|One@0|there.@3|one@2',23:'In|each|eye,|one|star.',
26:'Beyond|the headland,',27:'a chart|on|my knee.',28:'Our chart@0|here.@2|ends@1',29:'Here|our passage|begins.',
30:'one@1|eye.@2|Close@0',31:'Two|fingers|above|the water.',32:'Her thumb|between|two|stars.',
34:'By|the space|between|the stars',35:'sail.@1|we@0',36:'Mother,|I|them both.@3|see@2',
47:'One|island.',49:'the islands@1|places.@3|trade@2|Let@0',50:'Two|islands.',51:'Between|the two|islands…',
53:'In|my eye,|her boat.',54:'In|her eye,|our ship.',55:'On|her thumb…',
57:'for@2|the stranger.@3|a star@1|Keep@0',59:'For|us.',60:'Her finger,|our passage.',
62:'One|night|in|two|skies.',78:'my hand away.@2|I@0|draw@1',79:'Daughter,|ah|daughter.'}
# Both halves of thiril thirav point at the shared English noun.
def translate(n):
    row=lyric_ledger()[n]
    native=cut(row['native']);reading=cut(row['reading']);gl=gloss(row['gloss'])
    if n in (9,14):gl=['net (gen.)', 'net (gen.)']+gl[1:]
    if n==4:gl=['where','net','net','shadow','cast (prs.)']
    entries=maps[n].split('|')
    assert len(native)==len(reading)==len(gl)==len(entries),(n,native,reading,gl,entries)
    out=[]
    for i,(a,b,c,d) in enumerate(zip(native,reading,gl,entries)):
        eng,_,index=d.partition('@')
        c=c.replace('ourpl','our (pl.)').replace('(',' (').replace('  ',' ')
        out.append([a,b,c,eng,int(index) if index else i])
    return out

# One-to-one glosses for clipped, repeated, displaced and imitated fragments.
def special(name):
    data={
    'm1':[('Mela','mother','Mother,'),('ai','oh','ah'),('la…','mother','mother…','mela',58)],
    'm2':[('Mela','mother','Mother,'),('ai','oh','ah'),('ma…','mother','mother…','mela',76)],
    'm3':[('Ai','oh','Ah,'),('mela','mother','mother,'),('ai','oh','ah'),('mela.','mother','mother.')],
    'palina':[('Palina','daughter','Daughter.','Pelena',66)],
    'sky':[('Nabūo…','sky (gen.)','Of the sky…','Nabūor’i',86,'Nabço...')],
    'turn':[('Ai,','oh','Ah,'),('palalila.','sister','sister.','palila',96)],
    'pani':[('Ai,','oh','Ah,'),('panila.','sister','sister.','palila',88)],
    'star':[('Būorin','star','A star.','Būorin',100,'Bçorin')],
    'for':[('Tē','for','For…','Tē',100,'T×')],
    'finger':[('Za’jel,','her-finger','Her finger,')],
    'way':[('Lym’marjong.','our (pl.)-way','Our passage.','Lym’marjong',100,'Lym’marjoÙ.')],
    'ne':[('Ne…','one','One…','Neksus',72)],
    'both':[('Thātusol','both','both…','thātusol',68,'ÒÅtusol'),('o…','see (prs.)','see','ojzhowya',56)],
    'hand':[('Rô’tembā…','my-hand','My hand…','Rô’trembār',75,'Rá’tembÅ...')],
    'withdraw':[('Rô','I (sg.)','I','Rô',77,'Rá'),('tarzheowya','withdraw (prs.)','withdraw.','tarjzhėrowya',74,'tarÃeowya')],
    'daughter':[('Pelena.','daughter','Daughter.')],
    'chop':[('Palya','sister','Sister','Palila',76)]*3,
    'chop2':[('Palya','sister','Sister','Palila',76)]*2+[('Pal…','sister','sister…','Palila',73)],
    'me':[('Rô','I (sg.)','I…','Rô',100,'Rá')],
    'again':[('La…','mother','Mother,','Mela',67),('rô','I (sg.)','I','rô',100,'rá'),('thātusol','both','them both.','thātusol',100,'ÓÅtusol'),('ojzhowya.','see (prs.)','see','ojzhowya',100,'oÃowya.')],
    'kino':[('Kino','there','there.','Kinos',89),('neksus.','one','One')]
    }
    if name=='str':return translate(57)[:3]
    if name=='starKeep':return [['Bçorin','Būorin','star','a star.',1],['jemãe.','jemoie.','keep (imp.)','Keep',0]]
    rows=[]
    for j,w in enumerate(data[name]):
        a,g,e=w[:3]
        base,confidence=(w[3],w[4]) if len(w)>3 else (a,100)
        native=w[5] if len(w)>5 else a.replace('…','...')
        order=j
        if name=='kino' or name=='both':order=1-j
        if name=='again':order=[0,1,3,2][j]
        rows.append([native,a,g,e,order,base,confidence])

    return rows
reasons={
'm1':'A second mother call contracts to a single syllable after ai. The following la sounds become a wordless run.',
'm2':'The same three-part response recurs three times. The last syllable sounds like ma, the beginning of a repeated mother call in this context.',
'palina':'Palila is a close spelling neighbor. The n, the preceding mother call and the final daughter reply favor Pelena here. Sister remains a plausible alternative.',
'sky':'The rising vowel preserves the beginning of the sky word. I cannot separate a second omi.',
'turn':'An extra la-like turn in the otherwise recognizable title response.',
'pani':'A nasal consonant in the recurring answer to the crew. Other replies have a clearer l.',
'star':'The beginning of the question resembles the star word. There is no clear falib following it.',
'finger':'The group answers with the passage, as in the following exchange.',
'60':'The returning exchange supports the finger and route. The initial syllable of za’jel is obscured.',
'way':'Only the opening part of the repeated route is distinct before the sustained vowel.',
'ne':'Short pickup echoed immediately by the full count word.',
'both':'The broken answer retains the outline of the earlier two final words. The last vowel is weak evidence for the verb by itself.',
'hand':'The beginning of the hand word is audible before the overlapping vocal.',
'withdraw':'The group ending resembles the verb of withdrawing, with a softened medial consonant.',
'34':'The opening consonants of the sailing line are obscured or altered. The later syllables agree with the earlier verse.',
'chop':'Rhythmic cuts of the recurring name after a third refrain. The nearest complete title word is palila.',
'chop2':'The final attack cuts off after pal. Its neighbors repeat the same title sound.',
'again':'The ensemble enters over the soloist with a shortened version of the preceding line.',
'kino':'Kino is closer to kinos than kin. The final s is indistinct before neksus.'}
def tokens(key,times):
    k=key.rstrip('?')
    if k.startswith('~'):
        raw=[]
        for j,val in enumerate(k[1:].split(',')):
            typ='hum' if val=='Mm' else 'sung note' if val.lower() in ['la','fa'] else 'vocalise'
            raw.append([val.replace('ē','×'),val,typ,val,j])
    elif k.isdigit():raw=translate(int(k))
    else:raw=special(k)
    if k=='str':
        raw[0][3:5]=['For',0];raw[1][3:5]=['the stranger,',1];raw[2][3:5]=['a star…',2]
    if k=='34' and key.endswith('?'):
        raw[0]=['Vers','Vers','by','By',0,'Hwers',72]
    if k=='way' and key.endswith('?'):raw[0]=['Lym’mar...','Lym’mar…','our (pl.)-way','Our passage…',0,'Lym’marjong',83]
    if k=='60' and key.endswith('?'):raw[0]=['Ijel','Ijel','her-finger','Her finger,',0,'Za’jel',64]
    if k=='star' and key.endswith('?'):raw[0]=['Bçorim','Būorim','star','A star…',0,'Būorin',86]
    if k=='finger' and key.endswith('?'):raw[0]=['Za’jel','Za’jel','her-finger','Her finger,',0,'Za’jel',82]
    assert len(times)==len(raw)+1,(key,raw,times)
    out=[]
    for j,(entry,a,b) in enumerate(zip(raw,times,times[1:])):
        f,r,g,e,o=entry[:5]
        sense,conf=entry[5:] if len(entry)==7 else (r,100)
        assert set(f)<=glyphs,(key,f,set(f)-glyphs)
        assert a<b,(key,a,b)
        obj=dict(a=a,b=b,cols=[f,r,g,e],order=o,kind='sound' if k.startswith('~') else 'likely' if conf<100 else 'word')
        if conf<100:
            assert conf>50
            obj.update(nearest=sense,confidence=conf,why=reasons[k])
        if k=='4' and j in (1,2):obj['shared']=[2,3]
        if k in ('9','14') and j<2:obj['shared']=[2]
        if k.startswith('~'):obj['shared']=[2]
        out.append(obj)
    return out
def compile_song(i):
    measure=load(study/'Measurements.json')['fullTracks']
    roman=['I','II'][i];title='Palila fāwe '+roman
    song=dict(roman=roman,title=title,length=measure[i]['length'],uid=measure[i]['id'],audioHash=measure[i]['sha256'],rows=[],pages=[])
    pages=song['pages'];rows=song['rows']
    for line in (here/(roman+'.heard')).read_text(encoding='utf8').splitlines():
        if not line.strip():continue
        if line.startswith('#'):
            pages.append(dict(name=line.lstrip('# '),rows=[]))
            continue
        k,*ts=line.split()
        words=tokens(k,list(map(float,ts)))
        first,last=words[0]['a'],words[-1]['b']
        if rows:assert first>=rows[-1]['a'],line
        pages[-1]['rows'].append(len(rows))
        rows.append(dict(a=first,b=last,key=k,words=words))
    for n,pg in enumerate(pages):
        lo=rows[pg['rows'][0]]['a']; hi=max(rows[j]['b'] for j in pg['rows'])
        if n:
            prev=pages[n-1]
            if prev['b']>lo:
                end=rows[prev['rows'][-1]]['words'][-1]
                assert end['a']<lo,(end,lo)
                end['b']=lo;rows[prev['rows'][-1]]['b']=lo;prev['b']=lo
        pg.update(a=lo,b=hi)
    for j,row in enumerate(rows[:-1]):
        after=rows[j+1]['a']
        if 0<row['b']-after<.11 and row['words'][-1]['a']<after:
            row['b']=after;row['words'][-1]['b']=after
    assert max(w['b'] for r in rows for w in r['words'])<song['length']
    (here/f'{i}.json').write_text(json.dumps(song,ensure_ascii=False,indent=1),encoding='utf8')
    return song
if __name__=='__main__':
    for i in range(2):
        s=compile_song(i)
        from collections import Counter
        print(s['title'],len(s['pages']),len(s['rows']),Counter(w['kind'] for r in s['rows'] for w in r['words']))
