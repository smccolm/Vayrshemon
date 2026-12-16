"""Repeatable, offline listening comparisons for both Palila fāwe recordings."""
from prepare import *
from measure import db,fft,ndimage
import re,base64

title=['I','II']
hooks=[[83.1,153.63,244.44],[71.48,131.69,201.91]]
windows=[[(79.5,82.85),(83.1,86.45),(82.95,90),(153.5,160.5),(244.36,251.36),(192.2,200.2),(202.5,209.5),(261.3,264.3),(316,322),(327,331)],
[(69.78,71.35),(71.5,73.07),(71.5,78.55),(131.7,138.75),(201.93,208.98),(170.5,176.5),(177.2,181.1),(181.4,183.8),(228.9,231.2),(259.6,262.6),(264.9,269.3)]]
tones=[[(188.45,191.55,987.77,'merjongun · B4'),(261.45,264.55,1174.66,'open vowel · D5')],[(228.85,231.45,1244.51,'open vowel · E♭5')]]
def peakcurve(raw,a,b,f0,label):
    v=signal.resample_poly(raw[round(44100*a):round(44100*b)].mean(1),1,7)
    p=abs(fft.rfft(m.frames(v,630)[::63]*np.hanning(630),6300,axis=1))/315
    f=round(f0);idx=np.arange(len(p))
    hz=p[:,f-48:f+49].argmax(1)+f-48
    l,md,r=p[idx,hz-1],p[idx,hz],p[idx,hz+1]
    cents=1200*np.log2((hz+.5*(l-r)/(l+r-2*md-1e-12))/f0)
    def spread(x):
        return round(float(np.diff(np.percentile(x,[10,90]))[0]),1)
    return dict(start=a,end=b,reference_Hz=f0,focus=label,step_s=.01,center_offset_s=.05,
                first_800ms_cents=spread(cents[:80]),last_800ms_cents=spread(cents[-80:]),
                deviations_cents=np.round(cents,1).tolist())
def periodic(flux):
    out=[]
    # Resolve two attacks per beat, then verify against low-band pulse spacing.
    for start in range(0,len(flux)//100-15,8):
        s=flux[start*100:start*100+1600]
        ft=np.abs(fft.rfft(np.hanning(1600)*(s-s.mean()),60000))
        j=np.argmax(ft[2400:3001])+2400
        out.append([start+8,j/20])
    return out
def alignment(c,hs):
    chroma=ndimage.gaussian_filter1d(c[:,36:84].reshape(-1,4,12).sum(1),1,axis=0)
    chroma-=chroma.mean(1)[:,None]
    chroma/=np.linalg.norm(chroma,axis=1)[:,None]+1e-8
    fps=11025/551
    start=round(hs[0]*fps)
    t=np.arange(round(12*fps))
    ref=chroma[t+start]
    scores=[]
    for h in hs[1:]:
        loc=np.arange(round((h-.65)*fps),round((h+.65)*fps))
        best=np.full((12,3),-np.inf)
        for speed in np.arange(.963,1.026,.003):
            a=chroma[np.round(t*speed).astype(int)[:,None]+loc[None,:]]
            circ=fft.irfft(fft.rfft(a,axis=2)*np.conj(fft.rfft(ref,axis=1)[:,None,:]),n=12,axis=2).mean(0)
            for k in range(12):
                peak=circ[:,k].argmax()
                if circ[peak,k]>best[k,0]:best[k]=[circ[peak,k],loc[peak]/fps,speed]
        scores.append([dict(shift=int(k),similarity=round(s,3),start=round(pos,3),duration_ratio=round(rt,3)) for k,(s,pos,rt) in sorted(enumerate(best),key=lambda p:-p[1][0])])
    return scores
def profile(c,t):
    pitches='C D♭ D E♭ E F F♯ G A♭ A B♭ B'.split()
    arr=c[round(t*20):round((t+1.1)*20),48:84].reshape(-1,3,12).sum((0,1))
    return dict(start=t,main=[pitches[j] for j in arr.argsort()[::-1][:3]])
def analysis(i):
    z=np.load(cache/f'{i}.npz')
    q=np.load(cache/f'{i}-voice.npz')
    rec=json.loads((cache/f'{i}.json').read_text(encoding='utf8'))
    rec['id']=rec.pop('tags')['comment'].split('id=')[1]
    rec['widthUnit']='sideDb = 10 log10 (side power / mid power)'
    loud=z['loud']
    rec['max3sLUFS']=round(float(np.max(loud[:,2])),1)
    rec['max3s_end_seconds']=np.round(loud[loud[:,2]==loud[:,2].max(),0].astype(float),1).tolist()
    rec['time_and_BPM']=periodic(z['flux'].mean(0))
    rec['period_checks']=[]
    for a in [[83,154.8,244.4],[71.5,131.75,202]][i]:
        amp=z['band'][0]
        lo=round((a-.12)*100)
        hits=signal.find_peaks(amp[lo:lo+465],distance=32)[0]/100+lo/100
        hits=hits[:10]
        rec['period_checks'].append(dict(peaks_s=hits.round(2).tolist(),bpm=round(60/np.polyfit(range(len(hits)),hits,1)[0],1)))
    rec['hookAnchors']=hooks[i]
    rec['chroma_12s']={k:alignment(q[k],hooks[i]) for k in ('harmv','harmb')}
    rec['backingTones']= [profile(q['harmb'],a) for a in [[83.1,86.6,90,94,100.5],[71.5,75,79.5,83.5,86]][i]]
    rec['intervals']=[]
    for a,b in windows[i]:
        level=lambda u: round(float(db(u[round(a*100):round(b*100)].mean())),2)
        rec['intervals'].append(dict(times=[a,b],mix=level(z['power'].sum(0)),vocals=level(q['rmsv']),backing=level(q['rmsb']),side_over_mid=round(level(z['power'][1])-level(z['power'][0]),2)))
    sr,raw=wavfile.read(cache/f'{i}v.wav',mmap=True)
    rec['partials']=[peakcurve(raw,*spec) for spec in tones[i]]
    return rec
def reel(file,jobs):
    audio=[]
    for i,layer,a,b in jobs:
        x=m.pcm(paths[i],44100) if layer=='mix' else wavfile.read(cache/f'{i}{layer}.wav',mmap=True)[1]
        v=x[round(a*44100):round(b*44100)].copy()
        for y,sec in [(v,.04),(v[::-1],.145)]:
            count=round(sec*44100)
            y[:count]*=(.5-.5*np.cos(np.linspace(0,np.pi,count)))[:,None]
        if len(audio):audio.append(np.zeros((round(.55*44100),2),dtype='f'))
        audio.append(v)
    track=np.vstack(audio)
    sp.run(['ffmpeg','-y','-v','error','-f','f32le','-ar','44100','-ac','2','-i','-','-b:a','224k','-metadata','title='+file,'-metadata','artist=Naraphim',file+'.mp3'],input=track.tobytes(),check=True)
    assert len(m.pcm(file+'.mp3',44100))==len(track)
    return dict(file=file+'.mp3',order=jobs,length=round(len(track)/44100,3))
def make():
    songs=json.loads((cache/'songs.json').read_text(encoding='utf8'))
    raw=json.loads((home.parent/'Song ledger.json').read_text(encoding='utf8'))
    words=[line for line in original.splitlines() if line and not line.startswith('[')]
    lines=[r for s in raw for r in s['rows']]
    assert len(words)==len(lines)==81
    for j,r in enumerate(lines):
        r['sung']=words[j]
    report=[analysis(i) for i in range(2)]
    for r in report:
        print('pulse',r['time_and_BPM'][::2],[(k['bpm'],k['peaks_s'][:3]) for k in r['period_checks']])
        print('similarity',[(k,[s[0] for s in v]) for k,v in r['chroma_12s'].items()])
        print('spread',[(x['first_800ms_cents'],x['last_800ms_cents']) for x in r['partials']])
    reels=[reel('One refrain, two crews',[(0,'mix',79.08,89.94),(1,'mix',69.45,78.4)]),
           reel('Between the islands',[(0,'v',181.13,192.05),(1,'v',159.14,169.52)]),
           reel('A star for whom',[(0,'v',202.1,216.4),(1,'v',180.75,191.93)]),
           reel('The hand withdraws',[(0,'v',289.35,304.55),(1,'v',244.6,262.39)]),
           reel('Two performances of the high vowel',[(0,'v',257.1,268.6),(1,'v',223.8,232.6)])]
    (home/'Measurements.json').write_text(json.dumps(dict(fullTracks=report,clips=reels),indent=2,ensure_ascii=False),encoding='utf8')
    for i,s in enumerate(songs):
        s.update(report[i]);s['roman']='I' if i==0 else 'II'
    vals=dict(songs=songs,score=raw,request=original,style=(home.parent/'Style.txt').read_text(encoding='utf8').strip(),reels=reels)
    (media/'evidence.js').write_text('const study='+json.dumps(vals,ensure_ascii=False)+';\n',encoding='utf8')
if __name__=='__main__':make()
