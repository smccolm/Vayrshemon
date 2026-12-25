"""Install only checked masters, preserving any different file already in use."""
import csv
import shutil
import sys
from performance import E,cache,folder,seasons,read,write,audio,lib,ledger,compile_take

def stamp(t):
    m,d=divmod(round(t*1000),60000)
    return '00:%02d:%02d.%03d'%(m,d//1000,d%1000)

def sheets(n,work,s):
    vtt=['WEBVTT','']
    with (work/'lyrics.tsv').open('w',encoding='utf-8-sig',newline='') as out:
        t=csv.writer(out,delimiter='\t',lineterminator='\n')
        t.writerow(['Start','Release','Native (Thimfora 79)','Reading','Construction gloss','English','Submission','Cue'])
        for row in s['rows']:
            cols=[(' · ' if c==2 else ' ').join(x for x,_ in lib.order(row,c)) for c in range(4)]
            key=row['key'].partition('/')[0]
            given=ledger(n)[int(key)]['sung'] if key.isdigit() else ''
            t.writerow([row['a'],row['b'],*cols,given,row['key']])
            vtt.extend([stamp(row['a'])+' --> '+stamp(row['b']),cols[1],cols[3],''])
    (work/'lyrics.vtt').write_text('\n'.join(vtt),'utf8',newline='\n')
    take=dict(id=s['roman'],audio='../../../mp3s/'+audio(n).name,transcript='performance.json',
              movement=s['movement'],cardFrame=150,outro=s['outro'])
    write(work/'Song.json',dict(**s['design'],fileTitle=audio(n).stem,takes=[take]))

def install(n):
    work=cache/n
    s=read(work/'performance.json')
    ref=compile_take(n)
    check=read(work/'check.json')
    assert not check['problems'] and check['file']==audio(n).with_suffix('.mp4').name
    assert check['sha256']==lib.sha(work/'master.mp4') and s['audioHash']==lib.sha(audio(n))
    assert all(s[k]==ref[k] for k in ['design','movement','outro','pages','length'])
    for row,r in zip(s['rows'],ref['rows'],strict=True):
        assert row['key']==r['key']
        for w,v in zip(row['words'],r['words'],strict=True):
            assert all(w[k]==v[k] for k in v)
    sheets(n,work,s)
    files={work/'master.mp4':E/check['file']}
    for name in ['check.json','performance.json','card.png','lyrics.tsv','lyrics.vtt','Song.json']:
        files[work/name]=folder(n)/name
    for src,dest in files.items():
        if dest.exists() and lib.sha(dest)!=lib.sha(src):
            raise FileExistsError('Archive the previous release first '+str(dest))
    for src,dest in files.items():
        if not dest.exists():
            with src.open('rb') as i,dest.open('xb') as o:shutil.copyfileobj(i,o)
        assert lib.sha(src)==lib.sha(dest)
    print(check['file'],check['uniqueCuesChecked'],'cues,',check['columnChecks'],'highlight checks')

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Run with assertions enabled')
    for number in sys.argv[1:] or seasons:install(number)
