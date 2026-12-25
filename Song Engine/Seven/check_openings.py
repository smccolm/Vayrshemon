"""Regression check for the six opening fades, before or after a playlist install."""
from session import D,engine,movie_name,read,save,sub,sp,sys,np
from install import digest
from PIL import Image
import cv2

SIX=('15','16','09','19','20','10')
backup=D/'Previous'/'Before fade repair'

def packets(path):
    rows=sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_packets',
        '-show_entries','packet=pts,dts,duration,flags,data_hash','-show_data_hash','sha256',
        '-of','csv=p=0',str(path)],text=True).splitlines()
    parsed=sorted((int(pts),int(dts),int(length),flags,sha)
                  for pts,dts,length,flags,sha in (r.split(',') for r in rows))
    assert all(pts==i*512 and length==512 for i,(pts,_,length,_,_) in enumerate(parsed))
    return parsed

def aac(path):
    return sp.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:a:0',
        '-c:a','copy','-f','hash','-hash','sha256','-'],text=True).strip()

def opening(path,first,last,hold,still):
    cap=cv2.VideoCapture(str(path))
    try:
        assert cap.isOpened() and cap.get(cv2.CAP_PROP_FPS)==30
        cap.set(cv2.CAP_PROP_POS_FRAMES,first)
        samples=[]
        for k in range(first,last+1):
            ok,frame=cap.read()
            assert ok
            samples.append(round(float(frame[510:950:5,::5].mean()),3))
            if k==hold:Image.fromarray(frame[:,:,::-1]).save(still)
    finally:
        cap.release()
    return np.array(samples)

def finish(n):
    """Return to the released bitstream at the first independent frame after the fix."""
    import verify
    source=backup/n/movie_name(n)
    folder=sub(n)/'OpeningFix'
    final=folder/'final'
    final.mkdir(exist_ok=True)
    release=final/'master.mp4'
    s=read(D/'Performances'/n/'performance.json')
    assert digest(folder/'master.mp4')==read(folder/'check.json')['sha256']
    assert aac(source)==aac(folder/'master.mp4')
    # NVENC uses closed 45-frame groups for this set. Check the splice point.
    attack=s['pages'][0]['a']
    stop=next(k for k,row in enumerate(packets(source)) if 'K' in row[3] and k/30>=attack-.5)
    duration=str(stop/30)
    def ff(*args):
        sp.run(['ffmpeg','-v','error','-y',*args],cwd=folder,check=True)
    ff('-i','master.mp4','-map','0:v','-frames:v',str(stop),'-c','copy','head.mp4')
    ff('-ss',duration,'-i',source,'-map','0:v','-c','copy','tail.mp4')
    (folder/'join.ffconcat').write_text(
        f"ffconcat version 1.0\nfile head.mp4\nduration {duration}\nfile tail.mp4\n",encoding='ascii')
    ff('-f','concat','-auto_convert','0','-i','join.ffconcat','-i',source,
        '-map','0:v','-map','1:a','-map_metadata','1','-c','copy','-movflags','+faststart',release)
    assert not verify.inspect_film(s,release,engine/'mp3s'/source.with_suffix('.mp3').name,
                                   final/'check.json',n,source.name)

def check(n,installed=False):
    name=movie_name(n)
    folder=sub(n)/'OpeningFix'/'final'
    folder.mkdir(parents=True,exist_ok=True)
    older=backup/n/name
    old_report=read(backup/n/('snow-check.json' if n=='15' else 'check.json'))
    perf=D/'Performances'/n
    new=engine/name if installed else folder/'master.mp4'
    receipt=read((perf if installed else folder)/'check.json')
    assert digest(older)==old_report['sha256']
    assert digest(new)==receipt['sha256'] and receipt['file']==name
    assert receipt['streams']==old_report['streams'] and not receipt['problems']
    assert receipt['uniqueCuesChecked']==old_report['uniqueCuesChecked']
    assert receipt['columnChecks']==old_report['columnChecks']
    sound=aac(older)
    assert sound==aac(new)
    if installed and n in ('09','19'):
        # The new trackers change the whole film. Check the installed handoff
        # and timestamps, then run the original splice test on the saved cut.
        from verify import check_opening
        check_opening(new,read(perf/'performance.json'))
        repaired=D/'Previous'/'Before water and needle'/n/name
        assert digest(repaired)==read(perf/'opening-repair.json')['current']
        assert sound==aac(repaired)
        assert [p[:3] for p in packets(new)]==[p[:3] for p in packets(repaired)]
        print(n,'new tracker, opening, timestamps and audio verified')
        new=repaired
        receipt=read(repaired.parent/'check.json')
        assert digest(new)==receipt['sha256']
    before,after=packets(older),packets(new)
    assert len(before)==len(after)==int(receipt['streams'][0]['nb_frames'])
    assert all(x[:3]==y[:3] for x,y in zip(before,after))
    changes=[i for i,(x,y) in enumerate(zip(before,after)) if x!=y]
    attack=read(perf/'performance.json')['pages'][0]['a']
    t0=int(np.ceil((attack-.6)*30-1.e-6))
    first=max(0,t0-60)
    last=t0+24
    a=opening(older,first,last,t0+1,folder/'before.png')
    b=opening(new,first,last,t0+1,folder/'after.png')
    fixed=(np.flatnonzero((b-a)>100)+first).tolist()
    print(n,'recovered',fixed,'encoded changes',len(changes),min(changes),max(changes),flush=True)
    assert fixed==[t0,t0+1,t0+2]
    assert np.min(b[t0-first:])>215 and np.ptp(b[t0-first:t0-first+15])<1
    # A changed reference picture can alter compressed frames within its GOP.
    # Require identical packets before this group and after the next keyframe.
    keyframes=[i for i,p in enumerate(before) if 'K' in p[3]]
    assert min(changes)>=max(k for k in keyframes if k<=t0)
    assert max(changes)<min(k for k in keyframes if k>t0+2)
    row=dict(file=name,previous=old_report['sha256'],current=receipt['sha256'],
        audioSHA256=sound,frames=len(before),recovered=fixed,changedVideoPackets=changes,
        firstMeasuredFrame=first,oldMean=a.tolist(),newMean=b.tolist())
    save(folder/'opening.json',row)
    return row

if __name__=='__main__':
    ids=[a for a in sys.argv[1:] if a in SIX] or SIX
    for n in ids:
        if '--finish' in sys.argv:finish(n)
        check(n,'--installed' in sys.argv)
