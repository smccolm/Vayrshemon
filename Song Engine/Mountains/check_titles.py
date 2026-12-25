"""Compare the two ends and the unchanged portions of each film with the original Cycles edition."""
from analyse import *
from check_ridges import trackhash, lib
from render import opening
import cv2

backup=cache/'before-flight'

def edition(k,n):
    orig=backup/folder(n).relative_to(E)
    work=cache/n
    old=read(orig/'check.json')
    q=read(work/'check.json')
    assert q['file']==old['file']==audio(n).with_suffix('.mp4').name
    source=backup/q['file']
    target=work/'master.mp4'
    assert not q['problems'] and q['sha256']==lib.sha(target) and q['sha256']!=old['sha256']
    assert old['sha256']==lib.sha(source) and q['streams']==old['streams']
    assert lib.sha(work/'performance.json')==lib.sha(orig/'performance.json')==lib.sha(folder(n)/'performance.json')
    s=read(work/'performance.json')
    assert s['audioHash']==lib.sha(audio(n))
    sound=trackhash(target)
    assert sound==trackhash(source)
    first,span=opening(s)
    out=s['outro']
    end=s['screenEnd']
    assert abs(end-int(q['streams'][0]['nb_frames'])/30)<1e-5
    assert abs(out-q['outroStart'])<1e-5
    times=dict(introHold=first,introWithFade=first+span,outroStart=out,
               outroHold=end-out-1.55-.90,outroWithFades=end-out,screenEnd=end,
               audioEnd=s['length'])
    times={a:round(b,5) for a,b in times.items()}
    movies=[cv2.VideoCapture(str(p)) for p in [source,target]]
    changes={}
    motion=[]
    for t in [0,3,3.4,5,first-.1,first+span*.5,first+span+.1,58,out-.1,out+.775,out+2,out+2.4,end-.98,end-.45,end-1/30]:
        both=[]
        for m in movies:
            m.set(cv2.CAP_PROP_POS_FRAMES,round(t*30))
            ok,frame=m.read()
            assert ok and frame.shape==(1080,1920,3)
            both.append(frame)
        delta=cv2.absdiff(*both)
        tracker,field=[round(float(p.mean()),3) for p in (delta[:444],delta[444:,:920])]
        assert tracker<5,(n,t,tracker)
        if first+span<t<out:assert field<5,(n,t,field)
        if t==5 or t==out+2:assert field>10,(n,t,field)
        changes[str(round(t,3))]=[tracker,field]
        if t==3 or t==out+2:base=both[1]
        if t==3.4 or t==out+2.4:
            pixels=cv2.absdiff(both[1],base)
            counts=[int((area.max(axis=2)>24).sum()) for area in
                    (pixels[444:752,335:990],pixels[930:1060,465:958],pixels[444:,0:333])]
            assert min(counts)>30,(n,t,counts)
            motion.append(counts)
        if t==5:
            poster=cv2.imread(str(work/'card.png'))
            assert cv2.absdiff(both[1],poster).mean()<2
    for m in movies:m.release()
    print(n,times,'motion',motion,'max tracker difference',max(v[0] for v in changes.values()),flush=True)
    return dict(previous=old['sha256'],filmHash=q['sha256'],posterHash=lib.sha(work/'card.png'),
                audioPacketsSHA256=sound,transcriptSHA256=lib.sha(work/'performance.json'),
                seconds=times,meanChannelChangeTopAndScene=changes,
                changedPixelsFlightWaterAndLeftIntroThenOutro=motion,
                renderPasses={p.name:lib.sha(p) for p in sorted((D/'Lakes'/str(k)).glob('*.png'))})

def production(k):
    root=cache/'cg'
    packed=D/'Blender'/(seasons[list(seasons)[k]][0].capitalize()+'.blend')
    result={}
    if packed.exists():result['packedBlenderSHA256']=lib.sha(packed)
    log=root/f'run-{k}-full.log'
    if log.exists():
        for row in log.read_text('utf8').splitlines():
            if row.startswith('Conifers '):result['conifers']=int(row.split()[-1])
            if row.startswith('Saplings '):result['saplings']=int(row.split()[-1])
    probes=root/str(k)/'flights-depth'/'estimates.json'
    if probes.exists():
        samples={a:{u:round(f['z'],1) for u,f in view['samples'].items()}
                 for a,view in read(probes)['views'].items()}
        assert all(z['summit']>z['mid']>z['near'] for z in samples.values())
        result['relativeDepth']=samples
    return result

if __name__=='__main__':
    checks={n:edition(k,n)|production(k) for k,n in enumerate(seasons)}
    write(cache/'cg'/'check.json',checks)
    write(D/'Card checks.json',checks)
