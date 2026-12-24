"""Assemble the checked files locally. Existing releases are never overwritten."""
from take import *
from movements import palettes
import csv,shutil
from urllib.parse import quote
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def deliver(a,b):
    if b.exists():
        if digest(a)!=digest(b):raise FileExistsError('Archive the existing edition first: '+str(b))
    else:
        with a.open('rb') as fin,b.open('xb') as fout:shutil.copyfileobj(fin,fout)
    assert digest(a)==digest(b)
def readout(row,c):
    return (' · ' if c==2 else ' ').join(t for t,_ in R.tokens_for(row,c))
def stamp(t):
    m,d=divmod(round(t*1000),60000)
    return '00:%02d:%02d.%03d'%(m,d//1000,d%1000)
def install():
    tracks=[]
    for n in sorted(editions,key=lambda n:editions[n][0]):
        data=sub(n);release=D/'Performances'/n
        release.mkdir(parents=True,exist_ok=True)
        s=read(data/'performance.json')
        check=read(data/'check.json')
        assert check['sha256']==digest(data/'master.mp4') and not check['problems']
        assert digest(paths[n])==s['audioHash']
        original=compile_song(n)
        for row,reference in zip(s['rows'],original['rows'],strict=True):
            assert all((w['cols'],w['a'],w['b'])==(v['cols'],v['a'],v['b']) for w,v in zip(row['words'],reference['words'],strict=True))
        title=s['title']
        deliver(data/'master.mp4',engine/check['file'])
        for filename in ['check.json','performance.json','card.png']:
            deliver(data/filename,release/filename)
        save(release/'submitted.json',scores[n])
        cues=[];vtt='WEBVTT\n\n'
        with (release/'lyrics.tsv').open('w',encoding='utf-8-sig',newline='') as f:
            out=csv.writer(f,delimiter='\t',lineterminator='\n')
            out.writerow(['Start','Release','Native (Thimfora 79)','Reading','Construction gloss','English','Submission','Cue'])
            for row in s['rows']:
                cols=[readout(row,c) for c in range(4)]
                key=row['key'].partition('/')[0]
                if not key.isdigit():key={'chase':'5','drop':'5','call':'16'}.get(key,'')
                subm=catalog(n)[int(key)]['sung'] if key else ''
                out.writerow([row['a'],row['b'],*cols,subm,row['key']])
                vtt+=stamp(row['a'])+' --> '+stamp(row['b'])+'\n'+cols[1]+'\n'+cols[3]+'\n\n'
                cues.append([row['a'],row['b'],cols[1],cols[3]])
        (release/'lyrics.vtt').write_text(vtt.rstrip()+'\n','utf8',newline='\n')
        tracks.append(dict(title=title,english=s['design']['subtitle'],video=quote('../'+check['file']),id=n,seconds=s['length'],theme=s['movement'],color='#'+palettes[s['visual']].split()[3],rows=cues))
        print(title,len(cues),check['uniqueCuesChecked'],check['columnChecks'])
    (D/'tracks.js').write_text('const tracks = '+json.dumps(tracks,ensure_ascii=False,indent=1)+';\n','utf8',newline='\n')
if __name__=='__main__':install()
