"""MusicXML 4.0 score-partwise, with explicit durations and an independent kit map."""
from engrave import *
from lxml import etree as X
import re
def add(parent,tag,value=None,**attrs):
    e=X.SubElement(parent,tag,**{k:str(v)for k,v in attrs.items()})
    if value is not None:e.text=str(value)
    return e
def xmlpitch(node,p,root=False):
    label=pitch(p)
    add(node,'root-step'if root else 'step',label[0])
    if label[1] in 'b#':add(node,'root-alter'if root else 'alter',-1 if label[1]=='b' else 1)
    if not root:add(node,'octave',p//12-1)
def direction(m,kind,text,**attrs):
    dr=add(m,'direction',placement='above')
    dt=add(dr,'direction-type')
    return add(dt,kind,text,**attrs)
def header(i):
    s=X.Element('score-partwise',version='4.0')
    add(add(s,'work'),'work-title','Palila fāwe')
    add(s,'movement-title','Palila fāwe   /   Take '+takes[i])
    who=add(s,'identification')
    add(who,'creator','Naraphim · Suno',type='composer')
    add(add(who,'encoding'),'software','Song Engine')
    defs=add(s,'defaults');sc=add(defs,'scaling')
    add(sc,'millimeters',5.5);add(sc,'tenths',40)
    layout=add(defs,'page-layout')
    add(layout,'page-height',3054.55);add(layout,'page-width',2160)
    mg=add(layout,'page-margins',type='both')
    for side in ['left','right','top','bottom']:add(mg,side+'-margin',110)
    ls=add(s,'part-list')
    gm={36:'Kick',38:'Snare',42:'Closed hi-hat',45:'Tom',46:'Open hi-hat',49:'Crash'}
    for k,title in enumerate(names):
        if k in [0,2]:
            gr=add(ls,'part-group',type='start',number=1 if k==0 else 2)
            add(gr,'group-symbol','bracket');add(gr,'group-barline','yes')
        pid='P'+str(k+1)
        z=add(ls,'score-part',id=pid)
        add(z,'part-name',title);add(z,'part-abbreviation',short[k])
        choices=gm if k==6 else {1:title}
        for num,item in choices.items():
            inst=add(z,'score-instrument',id=pid+'-I'+str(num))
            add(inst,'instrument-name',item)
        for num in choices:
            m=add(z,'midi-instrument',id=pid+'-I'+str(num))
            add(m,'midi-channel',channels[k]+1)
            add(m,'midi-program',programs[k]+1)
            if k==6:add(m,'midi-unpitched',num+1)
            add(m,'volume',round(volumes[k]*100/127,2))
            add(m,'pan',round((pans[k]-64)*90/64,2))
        if k in [1,6]:add(ls,'part-group',type='stop',number=1 if k==1 else 2)
    return s
def measure_head(d,m,k,j):
    i=d['take']
    if j==0 or (j==1 and i==0):
        attr=add(m,'attributes')
        if j==0:
            add(attr,'divisions',4)
            if k!=6:add(add(attr,'key'),'fifths',-2*i)
        tt=add(attr,'time')
        add(tt,'beats',(d['bars'][j+1]-d['bars'][j])//4);add(tt,'beat-type',4)
        if j==0:
            clef=add(attr,'clef')
            add(clef,'sign','percussion' if k==6 else 'F' if k==5 else 'G')
            add(clef,'line',3 if k==6 else 4 if k==5 else 2)
            if k in [3,5]:add(clef,'clef-octave-change',-1)
    if k==0:
        if str(j)in d['sections']:direction(m,'rehearsal',d['sections'][str(j)],enclosure='rectangle')
        if j in tempos(i):
            bpm=tempos(i)[j]
            metro=direction(m,'metronome',None)
            add(metro,'beat-unit','quarter');add(metro,'per-minute',bpm)
            add(metro.getparent().getparent(),'sound',tempo=bpm)
        for a,p,q in d['chords']:
            if d['bars'][j]<=a<d['bars'][j+1]:
                h=add(m,'harmony')
                xmlpitch(add(h,'root'),60+p,True)
                add(h,'kind',q,text={'minor':'m','major':'','power':'5'}[q])
                if a>d['bars'][j]:add(h,'offset',a-d['bars'][j])
def notes(m,k,fragment):
    a,size,n,stop,start,full=fragment
    if n and not stop and 'dyn'in n:
        direction_tag=add(m,'direction',placement='below')
        add(add(add(direction_tag,'direction-type'),'dynamics'),n['dyn'])
    for idx,p in enumerate(n['p'] if n else [None]):
        note=add(m,'note',**({'dynamics':round(n['v']*100/90,1)}if n else {}))
        if idx:add(note,'chord')
        if n:
            if k==6:
                un=add(note,'unpitched')
                step,oct={36:('F',4),38:('C',5),42:('G',5),45:('A',4),46:('G',5),49:('A',5)}[p]
                add(un,'display-step',step);add(un,'display-octave',oct)
            else:xmlpitch(add(note,'pitch'),p)
        elif full:add(note,'rest',measure='yes')
        else:add(note,'rest')
        add(note,'duration',size)
        if stop:add(note,'tie',type='stop')
        if start:add(note,'tie',type='start')
        if n and k==6:add(note,'instrument',id='P7-I'+str(p))
        add(note,'voice',1)
        if not full:
            add(note,'type',{1:'16th',2:'eighth',3:'eighth',4:'quarter',6:'quarter',8:'half',12:'half',16:'whole'}[size])
            if size in [3,6,12]:add(note,'dot')
        if n and k==6 and p in [42,46,49]:add(note,'notehead','circle-x'if p==46 else 'x')
        if start or stop:
            nots=add(note,'notations')
            if stop:add(nots,'tied',type='stop')
            if start:add(nots,'tied',type='start')
        if n and not idx and not stop and 'lyric' in n:
            lyr=add(note,'lyric',number=1)
            add(lyr,'syllabic',n['syl']);add(lyr,'text',n['lyric'])
def export(i):
    d=data(i);s=header(i)
    for k,part in enumerate(d['parts']):
        staff=add(s,'part',id='P'+str(k+1))
        for j,bar in enumerate(fragments(part,d['bars'])):
            m=add(staff,'measure',number=j+1)
            measure_head(d,m,k,j)
            for frag in bar:notes(m,k,frag)
            if j==len(d['bars'])-2:add(add(m,'barline',location='right'),'bar-style','light-heavy')
    path=out/(name(i)+'.musicxml')
    X.ElementTree(s).write(str(path),pretty_print=True,xml_declaration=True,encoding='UTF-8',
        doctype='<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN" "http://www.musicxml.org/dtds/partwise.dtd">')
    return path
def validate(file):
    raw=(cache/'musicxml.xsd').read_text(encoding='utf8')
    raw=re.sub(r'schemaLocation=".*?/(xlink|xml)\.xsd"',r'schemaLocation="\1.xsd"',raw)
    schema=X.XMLSchema(X.fromstring(raw.encode('utf8'),base_url=(cache/'musicxml.xsd').as_uri()))
    xml=X.parse(str(file))
    schema.assertValid(xml)
    print(file.name,'valid')
if __name__=='__main__':
    for i in range(2):validate(export(i))
