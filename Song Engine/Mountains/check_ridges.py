"""Audit the terrain release against the opening edition before replacing any file."""
from analyse import *
from ranges import terrain, W, H
import library as lib
import subprocess as sp
import cv2

backup=cache/'before-real-ranges'
def trackhash(p):
    return sp.check_output(['ffmpeg','-v','error','-i',str(p),'-map','0:a:0','-c','copy',
        '-f','hash','-hash','sha256','-']).decode().strip().split('=')[1]

def edition(k,n):
    orig=backup/folder(n).relative_to(E)
    work=cache/n
    old=read(orig/'check.json')
    q=read(work/'check.json')
    assert q['file']==old['file']==audio(n).with_suffix('.mp4').name
    assert not q['problems'] and q['sha256']==lib.sha(work/'master.mp4')
    assert old['sha256']==lib.sha(backup/q['file']) and q['sha256']!=old['sha256']
    assert q['streams']==old['streams']
    assert lib.sha(work/'performance.json')==lib.sha(orig/'performance.json')==lib.sha(folder(n)/'performance.json')
    assert read(work/'performance.json')['audioHash']==lib.sha(audio(n))
    sound=trackhash(work/'master.mp4')
    assert sound==trackhash(backup/q['file'])
    a=terrain(k)
    # An opacity sum measures the covered part of every column, including
    # partially visible pixels along the silhouette.
    expected=np.array(read(cache/'real'/f'profile{k}.json')['crest'])
    err=np.abs(a[:,:,3].sum(axis=0)-(expected[1:]+expected[:-1])*.5)
    assert err.max()<.01
    probes=read(cache/'real'/f'topo{k}'/'estimates.json')
    depths={plane:{u:round(f['z'],1) for u,f in p['samples'].items()} for plane,p in probes['views'].items()}
    assert all(p['peak']>p['mid']>p['shore'] for p in depths.values())
    # Compare frames outside the new plot and examine motion across the width.
    movies=[cv2.VideoCapture(str(p)) for p in [backup/q['file'],work/'master.mp4']]
    diffs={}
    for t in [3.,3.2,5.,14.,28.,53.,87.,102.,int(float(q['streams'][0]['duration']))-2]:
        frames=[]
        for m in movies:
            m.set(cv2.CAP_PROP_POS_FRAMES,round(t*30))
            ok,img=m.read()
            assert ok and img.shape==(1080,1920,3)
            frames.append(img)
        y=cv2.absdiff(*frames)
        diffs[str(t)]=[round(float(p.mean()),3) for p in (y[0:74],y[80:109],y[392:])]
        if t==3.:start=frames[1]
        if t==3.2:
            bright=(frames[1][166:220,48:1872].astype('f')-start[166:220,48:1872]).mean(axis=2)
            snow=[int(np.sum(z>48)) for z in np.split(bright,12,axis=1)]
            if k==1:assert min(snow)>0
    for m in movies:m.release()
    print(n,'same streams, AAC packets, transcript and timings. Peak projection residual',err.max(),
          'region differences',np.max(list(diffs.values()),axis=0),'snow',snow,flush=True)
    return dict(previous=old['sha256'],filmHash=q['sha256'],posterHash=lib.sha(work/'card.png'),
        audioPacketsSHA256=sound,transcriptSHA256=lib.sha(work/'performance.json'),
        sceneDepth=depths,maximumSilhouetteErrorPixels=round(float(err.max()),5),
        meanAbsoluteErrorHeaderUpperSkyBelowPlot=diffs,brightChangesAt3sPerTwelfth=snow)

if __name__=='__main__':
    checks={n:edition(k,n) for k,n in enumerate(seasons)}
    write(cache/'real'/'check.json',checks)
