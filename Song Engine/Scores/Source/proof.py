"""Read the published scores back and prove the shared timing, tie and lyric invariants."""
from interchange import *
from perform import *
import unicodedata as uni
import pymupdf as pdf
import zipfile
def norm(s):return ' '.join(uni.normalize('NFKC',s).split())
def paper(i,vocal,d):
    ed='Vocal score' if vocal else 'Full score'
    doc=pdf.open(cache/f'proof{i+2*vocal}.pdf');index={}
    for pg in doc:
        assert (pg.rect.width,pg.rect.height)==((612,792) if vocal else (842,1191))
        for z in pg.get_text('dict')['blocks']:
            for l in z.get('lines',[]):
                for sp in l['spans']:
                    if 'Bold' in sp['font']:index[norm(sp['text'])]=(pg.number+1,max(sp['bbox'][1]-35,0))
        pix=pg.get_pixmap(colorspace=pdf.csGRAY)
        mask=np.frombuffer(pix.samples,'u1').reshape(pix.height,pix.width)<195
        y,x=np.where(mask)
        assert x.min()>14 and y.min()>14 and x.max()<pix.width-14 and y.max()<pix.height-14
    toc=[]
    for j,key in d['sections'].items():
        pg,y=index[norm(key)];bar=int(j)
        when=sec(d['grid'][d['bars'][bar]])
        toc.append([1,f'{norm(key)}   ·   {bar+1}   ·   {when}',pg,y])
    doc.set_toc(toc)
    doc.set_metadata({'title':name(i)+' · '+ed,'author':'Naraphim','subject':'Vayrshemon · Transcription from the Suno recording','creator':'Song Engine · LilyPond'})
    path=out/(name(i)+(' - Voices' if vocal else '')+'.pdf')
    doc.save(path,garbage=3,deflate=True)
    pages=len(doc);doc.close()
    with pdf.open(path)as f:
        assert len(f)==pages and len(f.get_toc())==len(toc)
    return pages
def check_xml(i,d):
    path=out/(name(i)+'.musicxml')
    validate(path)
    parts=X.parse(str(path)).findall('part')
    assert len(parts)==7
    result=[];syllables=[]
    for k,part in enumerate(parts):
        events_=[];text=[]
        assert len(part)==len(d['bars'])-1
        unfinished={}
        for j,m in enumerate(part):
            now=d['bars'][j]
            for n in m.findall('note'):
                if n.find('chord') is None:
                    start=now;now+=int(n.findtext('duration'))
                if n.find('rest') is not None:continue
                lyr=n.findtext('lyric/text')
                if lyr:text.append(lyr)
                if k==6:p=int(n.find('instrument').get('id').split('-I')[-1])
                else:
                    a=n.find('pitch')
                    p='C D EF G A B'.index(a.findtext('step'))+int(a.findtext('alter','0'))+(int(a.findtext('octave'))+1)*12
                ties=[x.attrib['type']for x in n.findall('tie')]
                onset=unfinished.pop(p) if 'stop' in ties else start
                if 'start'in ties:unfinished[p]=onset
                else:events_.append((onset,now,p))
            assert now==d['bars'][j+1],(k,j)
        assert not unfinished
        assert sorted(events_)==sorted((n['t'],n['end'],p) for n in d['parts'][k] for p in n['p'])
        assert text==[n['lyric']for n in d['parts'][k]if 'lyric'in n]
        assert norm(''.join(text))==norm(''.join(n.get('word','')for n in d['parts'][k]))
        result.append(len(events_));syllables+=text
    return dict(noteCountByStaff=dict(zip(names,result)),totalNotes=sum(result),syllables=len(syllables),validMusicXML40=True)
def check_midi(i,d,perf):
    path=out/(name(i)+(' - Performance' if perf else '')+'.mid')
    mid=mido.MidiFile(path,charset='utf8')
    assert mid.type==1 and mid.ticks_per_beat==960
    assert abs(mid.length-d['grid'][-1])<.000005
    vc=0;nc=0;bends=0
    boundaries=[];labels=[]
    for k,tr in enumerate(mid.tracks):
        active={};events_=[];tick=0
        for m in tr:
            tick+=m.time
            if m.type=='lyrics':
                labels.append(norm(m.text));vc+=1
            if m.type=='pitchwheel':bends+=1
            if m.type=='set_tempo':boundaries.append(m.tempo)
            if m.type=='note_on'and m.velocity:
                assert (m.channel,m.note)not in active
                active[m.channel,m.note]=tick;nc+=1
            if m.type=='note_off':
                st=active.pop((m.channel,m.note))
                assert tick>st
                events_.append((st,tick,m.note))
        assert tick==d['bars'][-1]*U and not active
        if k and not perf:
            assert sorted(events_)==sorted((n['t']*U,n['end']*U,p)for n in d['parts'][k-1]for p in n['p'])
    assert np.max(abs(np.cumsum(boundaries)/1e6-d['grid'][4::4]))<.000001
    original=[norm(w['cols'][1])for r in lyrics[i]['rows']for w in r['words']]
    assert collections.Counter(labels)==collections.Counter(original)
    return dict(tracks=len(mid.tracks),seconds=round(mid.length,6),noteOns=nc,words=vc,bends=bends,tempoEvents=len(boundaries))
def check(i):
    d=data(i)
    u=dict(take=takes[i],bars=len(d['bars'])-1,sections=len(d['sections']),pagesFull=paper(i,False,d),pagesVoices=paper(i,True,d))
    u.update(check_xml(i,d),midi=check_midi(i,d,False),performance=check_midi(i,d,True))
    print(u,flush=True)
    return u
def bundle():
    f=out/'Palila Fāwe - Scores and MIDI.zip'
    files=sorted(p for p in out.iterdir() if p.suffix in ('.md','.mid','.pdf','.musicxml','.json'))+sorted(here.glob('*.ly'))+sorted(here.glob('score-*.json'))
    with zipfile.ZipFile(f,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
        for p in files:z.write(p,p.relative_to(out))
    with zipfile.ZipFile(f)as z:assert z.testzip()is None
    print(f,len(files),f.stat().st_size)
if __name__=='__main__':
    write(out/'Verification.json',[check(i)for i in range(2)])
    bundle()
