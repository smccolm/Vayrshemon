"""Compare the decoded intro with the previous film and test all seven opening fades."""
from film import Film, R, D, engine, sub, paths, editions, read, save, Image
from install import digest
from session import movie_name
import numpy as np
import cv2
import subprocess as sp
import sys

N='12'
stage=sub(N)/'Pole'
original=D/'Previous'/N
current=D/'Performances'/N
proof=D/'North'
name=paths[N].with_suffix('.mp4').name
old_hash='5abea44ec49a36d25d49f693a8dfddbb981c0d92ad655e7ca61712ff899f4fd0'

def crop(frame):
    return frame[510:950:5,::5].mean()

def intros():
    results={}
    for n in editions:
        f=Film(n)
        try:
            start,duration=R.opening(f.s)
            stop=f.timeline[1]
            # The lyric page should remain fully visible until the opening word.
            lo=int(np.ceil((start+duration)*30))
            hi=int(np.ceil(stop*30))+3
            samples=[round(float(crop(f.compose(k/30))),2) for k in range(lo,hi)]
            print(n,lo,hi,samples,flush=True)
            assert len(samples)>2 and min(samples)>210 and np.ptp(samples)<4
            results[n]={'startFrame':lo,'pageBrightness':samples}
        finally:
            f.close()
    return results

def opening(path):
    cap=cv2.VideoCapture(str(path))
    try:
        cap.set(cv2.CAP_PROP_POS_FRAMES,210)
        means=[]
        for k in range(210,316):
            ok,frame=cap.read()
            assert ok
            means.append(round(float(crop(frame)),3))
    finally:
        cap.release()
    return np.array(means)

def audio(path):
    return sp.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:a','-c:a','copy',
                            '-f','hash','-hash','sha256','-'],text=True).strip()

def render():
    import verify
    stage.mkdir(exist_ok=True,parents=True)
    f=Film(N)
    s=f.s
    assert s==read(current/'performance.json')
    R.encode(f,paths[N],stage/'master.mp4',stage)
    assert not verify.inspect_film(s,stage/'master.mp4',paths[N],stage/'check.json',N,movie_name(N))

def check():
    previous=original/name if (original/name).exists() else engine/name
    new=stage/'master.mp4'
    receipt=read(stage/'check.json')
    assert digest(previous)==old_hash and digest(new)==receipt['sha256'] and not receipt['problems']
    assert read(current/'performance.json')['audioHash']==digest(paths[N])
    old,now=opening(previous),opening(new)
    restored=np.flatnonzero((now-old)>100)+210
    print('Repaired frames (zero based)',restored,'Worst drop',min(np.diff(now)))
    assert restored.tolist()==[278,279,280]
    # After the attack the green highlight itself darkens the text region.
    onset=round(read(current/'performance.json')['pages'][0]['a']*30)
    assert min(np.diff(now[:onset-210]))>-.2 and now[68:].min()>210
    h=audio(previous)
    assert h==audio(new)
    print('Unchanged AAC',h,flush=True)
    proof.mkdir(exist_ok=True)
    cap=cv2.VideoCapture(str(new))
    try:
        for k,path,rows in [(150,stage/'card.png',1080),(280,stage/'fade.png',1080),
                            (2186,proof/'Waveform.png',444),(5938,stage/'pole.png',444)]:
            cap.set(cv2.CAP_PROP_POS_FRAMES,k)
            ok,bgr=cap.read()
            assert ok
            Image.fromarray(bgr[:rows,:,::-1]).save(path)
    finally:
        cap.release()
    tests=intros()
    save(proof/'Opening check.json',dict(previous=old_hash,revised=receipt['sha256'],audio=h,
        firstFrame=210,lastFrame=315,oldMean=old.tolist(),newMean=now.tolist(),
        recoveredFrames=restored.tolist(),renderTests=tests))

if __name__=='__main__':
    if 'render' in sys.argv:render()
    check()
