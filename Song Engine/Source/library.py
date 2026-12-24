"""Package an offline performance from reviewed rows, real sound and optional notation."""
from pathlib import Path
from copy import deepcopy
import json,re,shutil,subprocess as sp,hashlib,math
from PIL import Image
BASE=Path(__file__).resolve().parents[1]
def read(path):return json.loads(path.read_text(encoding='utf8'))
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def encoded(value):return json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def tofile(p,text):
    if p.is_file() and p.read_bytes()==text.encode('utf8'):return
    tmp=p.with_suffix(p.suffix+'.new');tmp.write_bytes(text.encode('utf8'));tmp.replace(p)
def copyfile(src,dst):
    if src.resolve()==dst.resolve():
        if not src.is_file():raise FileNotFoundError(src)
        return
    if dst.is_file() and sha(src)==sha(dst):return
    dst.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(src,dst)
def project(config):
    cfg=read(config)
    ids=set()
    for key in ['artist','title','fileTitle','language','takes']:
        if not cfg.get(key):raise ValueError('Missing '+key)
    if re.search(r'[/\\:\x00*?"<>|]',cfg['fileTitle']) or cfg['fileTitle'] in ('.','..'):raise ValueError('Invalid output name')
    for c in cfg['takes']:
        if not re.fullmatch('[a-zA-Z0-9_-]{1,20}',c['id']) or c['id'].lower() in ids:raise ValueError('Take IDs must be unique and filename-safe')
        ids.add(c['id'].lower())
    return cfg
def validate(s):
    # Fail before producing a video that hides a word, changes the ordering or invents a translation.
    if not s['rows'] or not s['pages']:raise ValueError('A reviewed, timed transcript is required')
    seen=[];last=-1
    for pg in s['pages']:
        assert pg['name'] and 1<=len(pg['rows'])<=6,pg
        seen.extend(pg['rows'])
        assert 0<=pg['a']<pg['b']<=s['length'] and last<=pg['a'],pg
        last=pg['b']
        for r in pg['rows']:
            row=s['rows'][r]
            assert row['words'] and pg['a']<=row['a']<row['b']<=pg['b']
            assert row['a']==row['words'][0]['a'] and row['b']==row['words'][-1]['b']
            t=row['a']
            for w in row['words']:
                assert t<=w['a']<w['b']<=row['b'] and w['b']-w['a']>=1/30,(r,w)
                assert len(w['cols'])==4 and all(isinstance(x,str) and x.strip() and '\u2248'not in x for x in w['cols']),(r,w)
                if w.get('kind')=='likely':
                    assert w.get('nearest') and 50<w['confidence']<=100 and w.get('why'),w
                assert isinstance(w['order'],int)
                t=w['b']
    assert seen==list(range(len(s['rows'])))
    assert all(x['a']<=y['a']for x,y in zip(s['rows'],s['rows'][1:]))
def frame(movie,n,dest):
    # A card is a decoded frame. Do not place a UI, logo or transport over it.
    if not isinstance(n,int) or n<0:raise ValueError('Frame must be a non-negative integer')
    draft=dest.with_suffix('.pending.png')
    sp.run(['ffmpeg','-v','error','-y','-i',str(movie),'-an','-vf',f'select=eq(n\\,{n})',
            '-frames:v','1','-pix_fmt','rgb24','-compression_level','9','-update','1',str(draft)],check=True)
    with Image.open(draft)as img:assert img.size==(1920,1080)
    draft.replace(dest)
def order(row,c):
    ws=row['words'];indices=list(range(len(ws)))
    if c==3:indices.sort(key=lambda k:ws[k]['order'])
    result=[]
    for j in indices:
        text=ws[j]['cols'][c]
        if result and c in ws[j].get('shared',[])and result[-1][0]==text:result[-1][1].append(j)
        else:result.append((text,[j]))
    return result
def transcript(song,dst):
    def clock(t):
        mins,ms=divmod(round(t*1000),60000);h,m=divmod(mins,60)
        return f'{h:02d}:{m:02d}:{ms//1000:02d}.{ms%1000:03d}'
    tsv=['Start\tEnd\tSection\t'+song['language']+'\tTransliteration\tConstruction gloss\tEnglish']
    vtt=['WEBVTT','']
    for pg in song['pages']:
        for k in pg['rows']:
            row=song['rows'][k];a,b=clock(row['a']),clock(row['b'])
            fields=[' '.join(txt for txt,_ in order(row,c))for c in range(4)]
            tsv.append('\t'.join([a,b,pg['name']]+fields));vtt.extend([a+' --> '+b,fields[1],fields[3],''])
    for ext,lines in [('tsv',tsv),('vtt',vtt)]:
        path='Performances/'+song['roman']+'.'+ext
        tofile(dst/path,('\ufeff' if ext=='tsv' else '')+'\n'.join(lines)+'\n')
        song['files']['sheet' if ext=='tsv' else 'subs']=path
def publish(source,dst,cfg,songs):
    perf=dst/'Performances';perf.mkdir(exist_ok=True)
    for path in ['Song Engine.html','Source/controls.js','Source/player.css']:
        copyfile(BASE/path,dst/path)
    if dst!=BASE:tofile(perf/'catalog.js','const catalog=[];\n')
    copyfile(BASE.parent/'data/runtime-fonts/Thimfora_79.ttf',perf/'Thimfora_79.ttf')
    album={k:cfg[k] for k in ('title','language','artist','fileTitle')}
    if cfg.get('study'):
        path=source/cfg['study']
        measurements=read(path/'Measurements.json')['fullTracks']
    if cfg.get('listening'):
        notes=read(source/cfg['listening'])
        for field in ('ideas','lessons'):
            album[field]=notes.get(field,[])
            for name,times,text in album[field]:
                assert all(0<=t<s['length']for t,s in zip(times,songs,strict=True))
        album['pairs']=notes.get('pairs',[])
        for pair in album['pairs']:
            assert pair['layer'] in ('mix','voice','backing')
            for song,(a,b) in zip(songs,pair['ranges'],strict=True):
                assert 0<=a<b<=song['length']
    for key in ['source','canonical','style']:
        if cfg.get(key):album[key]=(source/cfg[key]).read_text(encoding='utf-8-sig').strip()
    for key in ['notes','bundle']:
        if cfg.get(key):
            f=source/cfg[key];url=('Scores/' if key=='bundle' else '')+f.name
            copyfile(f,dst/url);album[key]=url
    sent=[x.strip()for x in album.get('source','').splitlines() if x.strip() and not x.startswith('[')]
    library=[]
    for i,(take,source_song) in enumerate(zip(cfg['takes'],songs,strict=True)):
        s=deepcopy(source_song);validate(s)
        ident=take['id'];assert s['roman']==ident
        filename=cfg['fileTitle']+' '+ident+'.mp4'
        if not (dst/filename).is_file():raise FileNotFoundError(dst/filename)
        files={'movie':filename}
        s.update(files=files,movie=filename,language=album['language'])
        for key,code in [('voices','voice'),('backing','backing')]:
            if take.get(key):
                target='Performances/'+ident+'-'+code+'.mp3'
                copyfile(source/take[key],dst/target)
                s[code]=files[code]=target
        if take.get('score'):
            from follow import music
            s['score']=music(take,source,dst,ident,s)
            for key,ext in [('score','.pdf'),('vocals',' - Voices.pdf'),('midi','.mid'),('expression',' - Performance.mid'),('xml','.musicxml')]:
                file=source/(take['edition']+ext)
                files[key]='Scores/'+file.name;copyfile(file,dst/files[key])
            if take.get('rehearsal'):
                import rehearsal
                target='Performances/'+ident+'-rehearsal.mp3'
                rehearsal.render(dst/files['midi'],dst/target,s['length'])
                files['rehearsal']=target
        if cfg.get('listening'):
            s['commentary']=notes.get('commentary',[[] for _ in songs])[i]
            assert all(0<=t<s['length'] for t,heading,body in s['commentary'])
        if cfg.get('study'):
            meta=measurements[i];assert s['audioHash']==meta['sha256']
            s['measurements']={k:meta[k] for k in ['integrated','lra','tp','hookAnchors']}
            s['embedded']=(path/f'Take {i+1} - embedded lyrics.txt').read_text(encoding='utf8').strip()
        if take.get('card'):
            file=source/take['card'];files['card']=file.name;copyfile(file,dst/file.name)
        else:
            files['card']='Performances/'+ident+' - Video Card.png'
            frame(dst/filename,take['cardFrame'],dst/files['card'])
        s['cardFrame']=take['cardFrame']
        assert s['cardFrame']==0 or 0<s['cardFrame']/30<s['pages'][0]['a']-2.15
        transcript(s,dst)
        for row in s['rows']:
            key=str(row.get('key','')).rstrip('?')
            if key.isdigit() and 1<=int(key)<=len(sent):row['submitted']=sent[int(key)-1]
            # Confidence stays in the listening record. Keep the heard form and the resolved meaning.
            for w in row['words']:w.pop('confidence',None)
        library.append(s)
    tofile(perf/'cues.js','const album='+encoded(album)+';\nconst takes='+encoded(library)+';\n')
    return library
