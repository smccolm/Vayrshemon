"""Look for the body and wings in decoded H.264 against a bird-free reference.

The landscape and feather pass both run on the film clock. A triangle pose
alone does not establish that the composited pixels survive video compression.
"""
from analyse import *
from alpine import Lake
from gulls import F,path
from flight import birds
import cv2
from library import sha

def check_assets(n):
    """Tie the editable scene and the standalone recipe to the issued film."""
    take=read(folder(n)/'Song.json')['takes'][0]
    song=read(folder(n)/'performance.json')
    record=read(D/'Card checks.json')[n]
    assert take['movement']==song['movement']==seasons[n][0]
    assert take['outro']==song['outro']
    assert (folder(n)/take['audio']).resolve()==audio(n).resolve()
    assert take['transcript']=='performance.json'
    assert record['filmHash']==read(folder(n)/'check.json')['sha256']
    assert record['transcriptSHA256']==sha(folder(n)/take['transcript'])
    assert record['posterHash']==sha(folder(n)/'card.png')
    scene=D/'Blender'/(song['movement'].title()+'.blend')
    assert sha(scene)==record['packedBlenderSHA256'],scene
    lake=D/'Lakes'/str(song['visual']-10)
    assert len(record['renderPasses'])==9
    for name,digest in record['renderPasses'].items():
        assert sha(lake/name)==digest,lake/name

def check(n,installed=False):
    s=read(folder(n)/'performance.json')
    k=s['visual']
    lake=Lake(k-10,s)
    source=E/audio(n).with_suffix('.mp4').name if installed else cache/n/'master.mp4'
    movie=cv2.VideoCapture(str(source))
    if not movie.isOpened():raise OSError(source)
    results=[]
    for end in [False,True]:
        start=s['outro'] if end else 0
        lo,hi=(1.55,min(5.4,s['screenEnd']-start-.91)) if end else (2.3,6.58)
        f0=int(np.ceil(30*(lo+start)))
        movie.set(cv2.CAP_PROP_POS_FRAMES,f0)
        observations=[]
        for f in range(f0,int(30*(hi+start))):
            ok,bgr=movie.read()
            assert ok
            t=f/30-start
            for state in path(t,k,end):
                d,g,i,loc=state[:4]
                if g!=1 or i!=0:continue
                x=round(960+F*loc[0]/d)
                y=round(439-(loc[2]-2.8)*F/d)
                if not 0<x<1000 or not 0<y<636:continue
                r=round(.84*F/d)
                ys=slice(max(y-r,0),min(y+r,636))
                xs=slice(max(x-r,0),x+r)
                background=lake.frame(t+(26.7 if end else 0),0.)
                bare=background[ys,xs].astype('f')
                birds(background,t,k,end,lake.masks)
                diff=background[ys,xs]-bare
                actual=bgr[444:, :,::-1][ys,xs]-bare
                mask=np.abs(diff.mean(axis=2))>30
                if mask.sum()<21:continue
                gain=np.sum(actual[mask]*diff[mask])/np.sum(diff[mask]**2)
                observations.append((f,x,y,float(gain)))
        kept=[o for o in observations if .60<o[3]<1.40]
        travel=int(np.ptp([o[1] for o in kept]))
        print(n,'outro' if end else 'intro',len(kept),'/',len(observations),'positions,',travel,'px',flush=True)
        results.append(dict(testable=len(observations),visible=len(kept),horizontalRange=travel,
                            sampledFrameXYGain=[[f,x,y,round(z,3)] for f,x,y,z in observations]))
        assert len(kept)>=25 and len(kept)>.88*len(observations) and travel>310
    movie.release();lake.close()
    return results

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Run with assertions enabled')
    if sys.argv[1:]==['--installed']:
        from check_flight import audit_all
        assert audit_all()==read(D/'Flight checks.json'),'Flight paths differ from the reviewed edition'
        for n in seasons:
            check_assets(n)
            check(n,installed=True)
        sys.exit(0)
    checked={n:check(n) for n in (sys.argv[1:] or seasons)}
    if len(checked)==3:write(D/'Decoded flights.json',checked)
