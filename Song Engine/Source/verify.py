"""Inspect the encoded streams, decoded audio and all on-screen word correspondences."""
from align import *
from render import rate,events,tm,compose_cells,dissolves
import math, subprocess as sp, hashlib, numpy as np, scipy.signal as signal
from PIL import Image
def readpcm(path):
    data=sp.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:a:0','-ac','1','-ar','12000','-f','f32le','-'])
    return np.frombuffer(data,dtype='<f4')
def audio(path,s,original):
    a=readpcm(original);b=readpcm(path)
    assert abs(len(a)-len(b))<500,(len(a),len(b))
    scores=[];offsets=[]
    for k in range(0,int(s['length']),4):
        start=12000*k;end=min(len(a),start+48000,len(b))
        x=a[start:end];y=b[start:end]
        if max(float(x@x),float(y@y))<1.e-8:continue
        c=signal.correlate(y,x,method='fft');idx=int(c.argmax())
        offsets.append(idx+1-len(x))
        scores.append(float(c[idx]/np.sqrt((x@x)*(y@y))))
    assert max(abs(n) for n in offsets)<=1 and min(scores)>.96,(offsets,min(scores))
    return dict(tests=len(scores),worstLagSamplesAt12kHz=max(abs(n) for n in offsets),minimumCorrelation=min(scores))
def verify(n):
    s=load(here/f'{n}.json')
    published='Palila Fāwe '+s['roman']+'.mp4'
    movie=cache/f'dusk-{n}.mp4' if '--stage' in sys.argv else engine/published
    return inspect_film(s,movie,media/f'{n}mix.mp3',here/f'checks-{n}.json',n,published)
def check_opening(movie,s):
    """Compare every decoded frame in the opening handoff with the first fully lit page."""
    attack=s['pages'][0]['a']
    if attack<=.5:return  # No opening card scene.
    first=max(0,math.ceil((attack-.60)*rate-1e-6))
    last=math.ceil((attack-.50)*rate-1e-6)+2
    raw=sp.check_output(['ffmpeg','-v','error','-ss',str(first/rate),'-i',str(movie),'-an',
        '-frames:v',str(last-first+1),'-vf','crop=1920:456:0:500,scale=320:76',
        '-pix_fmt','gray','-f','rawvideo','-'])
    frames=np.frombuffer(raw,np.uint8).reshape(last-first+1,76,320).astype('f')
    changes=np.abs(frames-frames[-1]).mean(axis=(1,2))
    if changes.max()>3:
        raise ValueError(f'{movie.name}: opening page changed at frame {first+changes.argmax()}')

def inspect_film(s,movie,original,receipt,n,published):
    check_opening(movie,s)
    info=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,width,height,nb_frames,duration,avg_frame_rate,sample_rate,channels','-of','json',str(movie)]))
    video,track=info['streams']
    assert video['width']==1920 and video['height']==1080 and video['codec_name']=='h264'
    assert track['codec_name']=='aac' and track['channels']==2 and track['sample_rate']=='48000'
    assert abs(float(video['duration'])-s['screenEnd'])<=1/rate and abs(float(track['duration'])-s['length'])<.01
    with movie.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    info.update(file=published,sha256=digest,audioCheck=audio(movie,s,original))
    print(info['file'],info['audioCheck'],flush=True)
    # Sample at 10 Hz unless a shorter attack requires a frame-by-frame check.
    step=3 if min(w['b']-w['a'] for r in s['rows'] for w in r['words'])>=.1 else 1
    proc=sp.Popen(['ffmpeg','-v','error','-xerror','-i',str(movie),'-an','-vf',rf'select=not(mod(n\,{step})),crop=1920:512:0:476,scale=960:256:flags=bilinear','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1'],stdout=sp.PIPE)
    seen=set();samples=checks=0;wrong=[];eventsIter=iter(events(s));ev=next(eventsIter)
    while True:
        raw=proc.stdout.read(960*256*3)
        if not raw:break
        arr=np.frombuffer(raw,np.uint8).reshape(256,960,3)
        sec=samples*step/rate
        while sec>=ev[3]-1e-6:ev=next(eventsIter)
        for j,(rid,wid) in enumerate(ev[1]):
            token=s['rows'][rid]['words'][wid]
            assert token['a']-1e-6<=sec<token['b']+1e-6
            seen.add((rid,wid))
            for col,(x,y,x1,y1) in enumerate(token['boxes']):
                r,g,b=arr[(y-476)//2:(y1-476)//2,x//2:x1//2].transpose(2,0,1)
                okay=(r<180)&(g>158)&(b>118) if j==0 else (r>190)&(g>130)&(b<174)
                checks+=1
                if okay.mean()<.13:wrong.append([n,sec,rid,wid,col,j,token['cols'][1],round(float(okay.mean()),3)])
        samples+=1
    assert not proc.wait()
    assert len(seen)==sum(len(a['words']) for a in s['rows'])
    # Check the line underlay and the full-opacity window separately from the encoded color tests.
    transitions=dissolves(s);lead=[]
    assert s['scenes'][0]['page']==-1 and s['scenes'][-1]['page']==-2
    for sc in s['scenes'][1:-1]:
        assert sc['page']>=0
        pg=s['pages'][sc['page']];cells=compose_cells(pg,s)
        for j,r in enumerate(pg['rows']):
            group=[item for item in cells if item[0]==r]
            assert len({min(item[5] for item in group if item[2]==c)for c in range(4)})==1
            for rid,ids,col,txt,x,base,face,size,rect,bullet in group:
                for uid in ids:assert s['rows'][rid]['words'][uid]['boxes'][col]==rect
            lead.append(s['rows'][r]['a']-sc['arrive'][j]-.285 if sc.get('arrive') else s['rows'][r]['a']-pg['a']+.6)
    assert min(lead)>=.199 and len(lead)==len(s['rows'])
    info.update(sampleFrames=samples,uniqueCuesChecked=len(seen),columnChecks=checks,problems=wrong,alignedRows=len(lead),minimumFullOpacityBeforeAttackSeconds=round(min(lead),3),transitions=len(transitions),outroStart=s['scenes'][-1]['start'])
    print(len(seen),'words and vocal gestures,',checks,'highlight checks,',len(wrong),'flags',wrong[:5],flush=True)
    receipt.write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8',newline='\n')
    return wrong
if __name__=='__main__':
    flags=[verify(i) for i in ([int(k) for k in sys.argv[1:]if k.isdigit()]or [0,1])]
    assert not any(flags)
