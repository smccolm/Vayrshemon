"""Stereo, beat timing, spectral/rhythm evidence and line-level data."""
from signal_map import *
from reading import rows,score
import csv
from collections import Counter
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
def write(f,o):
    (home/f).write_text(json.dumps(o,ensure_ascii=False,indent=1,allow_nan=False)+'\n',encoding='utf8')
def tsv(f,rs):
    with (home/f).open('w',newline='',encoding='utf-8-sig') as stream:
        w=csv.DictWriter(stream,fieldnames=list(rs[0]),delimiter='\t')
        w.writeheader();w.writerows(rs)
def cut(x,a,b):
    return x[int(round(44100*a)):int(round(44100*b))]
def energy(x):
    return db(np.mean(x**2,dtype='float64'))
def report(x):
    l,r=x.T
    m=(l+r)/2;s=(l-r)/2
    return [round(float(z),2) for z in [energy(x),energy(s)-energy(m),np.dot(l,r)/np.sqrt(np.dot(l,l)*np.dot(r,r))]]
def peaktrack(x,a,b,midi):
    # Follow a named partial, without treating it as an isolated singer.
    freq=440*2**((midi-69)/12)
    rate=11025
    y=signal.resample_poly(cut(x,a-.10,b+.10).mean(1),1,4)
    length=1001
    frames=sliding_window_view(y,length)[int(.1*rate)-length//2::55][:round((b-a)*rate/55)]
    win=np.hanning(length)
    n=8192
    h=np.abs(fft.rfft(frames*win,n,axis=1))*4/length
    lo,hi=np.round(freq*np.array([.959,1.043])*n/rate).astype(int)
    c=h[:,lo:hi].argmax(1)+lo
    ix=np.arange(len(c))
    A,B,C=[np.log(h[ix,c+d]+1e-9) for d in (-1,0,1)]
    hz=(c+.5*(A-C)/(A+C-2*B-1e-10))*rate/n
    cents=1200*np.log2(hz/freq)
    level=db(h[ix,c]**2)
    drift=gaussian_filter1d(cents,22)
    z=cents-drift
    f,p=signal.periodogram(z,rate/55,nfft=4096,window='hann')
    keep=(f>=4)&(f<9)
    k=np.argmax(p*keep)
    return dict(medianHz=round(float(np.median(hz)),2),p10to90Cents=round(float(np.ptp(np.quantile(cents,[.1,.9]))),1),strongest4to9Hz=round(float(f[k]),2),fraction4to9=round(float(np.sum(p[keep])/max(np.sum(p),1e-9)),2),medianDb=round(float(np.median(level)),1)),hz,level
def read_det(k):
    return json.loads((cache/('det-'+k+'.json')).read_text())
def pitchlist(x,a,b,n=4):
    y=cut(x,a,b).mean(1)
    z=np.abs(fft.rfft(y*np.hanning(len(y)),2**17))*4/len(y)
    peak=signal.find_peaks(z[:3200],distance=36)[0]
    ids=sorted([i for i in peak if i>175],key=lambda i:-z[i])[:n]
    return [round(float(i*44100/2**17),1) for i in ids if z[i]>max(.0005,z[ids[0]]*.18)]
# Accented attacks in the recording. Zero is a pickup convention for the opening grid.
anchors=np.array([(0,.16),(4,2.26),(8,4.345),(12,6.44),(16,8.56),(24,12.78),(32,17.0),(40,21.2),(48,25.39),(52,27.50),(56,29.62),(60,31.72),(68,35.93),(76,40.14),(84,44.34),(92,48.56),(100,52.77),(108,56.97),(112,59.07),(120,63.25),(128,67.44),(136,71.63),(144,75.82),(152,80.01),(160,84.2),(168,88.38),(176,92.56),(184,96.74),(192,100.89),(200,105.05),(208,109.21),(216,113.37),(224,117.52),(232,121.67),(240,125.83),(248,129.98),(256,134.13),(264,138.28),(272,142.43),(276,144.5),(284,148.65),(292,152.81),(300,156.96),(308,161.1),(316,165.34),(320,167.45),(328,171.62),(336,175.9),(344,180.08),(352,184.24),(360,188.39),(368,192.54),(376,196.69),(384,200.86),(392,205.0),(400,209.15),(408,213.29),(416,217.46),(424,221.62),(432,225.76),(440,229.91),(448,234.06),(452,236.14),(456,238.23),(464,242.38),(472,246.53),(480,250.68),(484,252.78),(488,254.88),(492,256.99),(496,259.09),(500,261.24),(504,263.38),(508,265.51),(512,267.65),(516,269.93)])
pulse=PchipInterpolator(*anchors.T)(np.arange(517))
def metric(t):
    if t<pulse[0] or t>=pulse[-1]:return 'free'
    num=np.interp(t,pulse,np.arange(len(pulse)))
    return f'{int(num//4)+1}.{int(num%4)+1}+{num%1:.2f}'
def det_events(k):
    for track in read_det(k):
        for a,b,n,vel in track['notes']:
            yield dict(onset=round(a,3),release=round(b,3),grid=metric(a),midi=int(n),pitch='drum' if track['perc'] else chroma_notation(n),velocity=int(vel),detectorFamily=track['name'])
def analyze():
    sigs={k:sig(k) for k in ['v','b','mix']}
    bp={k:dict(np.load(cache/f'bp{k}.npz')) for k in sigs}
    E={k:dict(np.load(cache/f'sig-{k}.npz')) for k in sigs}
    mix,v,b=[sigs[k] for k in ('mix','v','b')]
    def metrics(a,end):
        m=report(cut(mix,a,end))
        return dict(mixDb=m[0],voiceDb=round(float(energy(cut(v,a,end))),2),backDb=round(float(energy(cut(b,a,end))),2),sideMid=m[1],lr=m[2])
    def likely(k,a,b,limit=4):
        p=bp[k]
        q=p['note'][(p['t']>=a)&(p['t']<b)].mean(0)
        return [chroma_notation(j+21) for j in q.argsort()[::-1][:limit] if q[j]>.20]
    for k in sigs:
        events=sorted(list(det_events(k)),key=lambda z:z['onset'])
        tsv(k+'-candidates.tsv',events)
    detail=[]
    for r in rows:
        r.update(metrics(r['a'],r['b']))
        r['grid']=metric(r['a'])
        for w in r['words']:
            a,end=w['a'],w['b']
            w['p']=likely('v',a,end,3)
            detail.append(dict(event=r['id'],writtenLine=r['source'],onset=a,until=end,position=metric(a),token=w['text'],voiceNotes=' '.join(w['p']),**metrics(a,end)))
    tsv('Words.tsv',detail)
    write('Reading.json',rows)
    checks=[]
    for i,s in enumerate(score[1:],1):
        rs=[r for r in rows if r['source']==i]
        checks.append(dict(writtenLine=i,submitted=s,writtenCalls=s.lower().count('wake the day'),heardCalls=sum(r['calls'] for r in rs),onset=rs[0]['a'] if rs else '',until=rs[-1]['b'] if rs else '',heard=rs[0]['text'] if rs else '',note=rs[0]['comment'] if rs else 'No distinct words here. Closed humming carries this position.'))
    for r in rows:
        if not r['source']:checks.append(dict(writtenLine='',submitted='',writtenCalls=0,heardCalls=r['calls'],onset=r['a'],until=r['b'],heard=r['text'],note=r['comment']))
    tsv('Line audit.tsv',checks)
    beats=[]
    d=np.array([n for tr in read_det('b') if tr['perc'] for n in tr['notes'] if n[2]==36 and n[3]>=48])
    for j,(a,end) in enumerate(zip(pulse,pulse[1:])):
        spread=pulse[min(j+5,516)]-pulse[max(0,j-3)]
        bpm=60*(min(j+5,516)-max(0,j-3))/spread
        dist=d[:,0]-a;delta=dist[np.argmin(abs(dist))]
        beats.append(dict(bar=j//4+1,beat=j%4+1,time=round(a,3),next=round(end,3),localBPM=round(bpm,2),nearestKickMs=round(1000*delta) if abs(delta)<.10 else '',vocals=' '.join(likely('v',a,end)),backing=' '.join(likely('b',a,end)),**metrics(a,end)))
    tsv('Beat grid.tsv',beats)
    scores=[]
    for k in ['v','b','mix']:
        bf=bp[k]; p=bf['note']
        idx=np.arange(21,109)[None,:]+np.zeros((len(p),1))
        est=np.bincount(idx.astype(int).ravel()%12,weights=np.maximum(p-.22,0).ravel())
        scores.append(dict(layer=k,pc=[round(float(c*100/est.sum()),2) for c in est]))
    print(scores)
    points=[];traces=[]
    for a,end,n in [(96.89,98.19,75),(117.79,120.22,75),(121.9,124.23,77),(165.44,166.83,75),(234.32,235.8,70),(236.32,237.58,75),(238.53,240.43,77),(240.61,242.63,77),(243.45,245.45,75),(246.91,248.60,77),(248.7,250.52,77)]:
        for k in ['v','mix']:
            st,hz,dbs=peaktrack(sigs[k],a,end,n)
            points.append(dict(start=a,end=end,target=chroma_notation(n),layer=k,**st))
            for j,(freq,amp) in enumerate(zip(hz,dbs)):
                traces.append(dict(start=a,sec=round(a+j*55/11025,5),layer=k,target=chroma_notation(n),partialHz=round(float(freq),3),dBFS=round(float(amp),2)))
    tsv('Holds.tsv',points);tsv('Partial tracks.tsv',traces)
    print(*[p for p in points if p['layer']=='v'],sep='\n')
    win=[]
    for a,end in [(0,12.23),(12.23,15.56),(12.23,29.7),(31.42,47.97),(48,52.13),(52.22,56.41),(56.46,62.69),(60.2,62.27),(62.71,66.04),(62.71,79.65),(79.7,96.2),(96.24,105.5),(116.99,124.29),(124.28,144),(144,160.52),(160.6,165.13),(165.4,167.01),(168.5,172.97),(173.2,180.04),(180.08,188.39),(188.62,196.18),(196.18,212.67),(213,219),(221.02,224.35),(221,233.52),(233.55,237.63),(238.51,242.8),(246.44,250.65),(251.35,258.44),(258.56,259.89),(262.80,264.13),(267.08,268.41),(269.93,276.84)]:
        win.append(dict(a=a,b=end,**metrics(a,end)))
    tsv('Windows.tsv',win)
    peaks=[]
    for t in [12.9,13.95,15.15,50.88,51.25,54.53,55.05,55.39,55.96,59.56,60.45,61.13,62.16,97.48,109.8,111.98,120,122,124.9,125.4,165.85,168.8,170.55,172,189.5,194.9,235.1,236.8,238.6,241.6,243.6,245.7,247.9,250,259.3,263.5,267.9,273.75]:
        for k in ['v','mix','b']:
            peaks.append(dict(time=t,layer=k,peakHz=' '.join(map(str,pitchlist(sigs[k],t-.105,t+.105,6))),bp=' '.join(likely(k,t-.105,t+.105))))
    tsv('Spectrum checks.tsv',peaks)
    # Independent periodicity estimate. Local 8-beat lag, search bounded by half/double conventions.
    periods=[]
    for a in np.arange(0,259,2):
        for k in ['mix','b']:
            f=E[k]['flux'][2:,a*200:a*200+3300].sum(0);f=f-f.mean()
            ac=signal.correlate(f,f)[len(f)-1:]/(f@f)
            p=760+ac[760:920].argmax()
            periods.append(dict(start=int(a),layer=k,bpm=round(96000/p,2),lagMs=int(p*5),strength=round(float(ac[p]),3)))
    tsv('Pulse check.tsv',periods)
    kk=[abs(z['nearestKickMs']) for z in beats if z['nearestKickMs']!='']
    mid,sd,cc=report(mix)
    times={k:0 for k in sigs}
    for k in sigs:
        times[k]=sum(1 for _ in det_events(k))
    overall=dict(source=mp3.name,sha256=hashid,duration=len(mix)/44100,originalHz=48000,sampleFrames=round(len(mix)*48000/44100),ebur128=json.loads((cache/'ebu.json').read_text()),rms=mid,sideMid=sd,corr=cc,beats=len(beats),bpm=round(516*60/(pulse[-1]-pulse[0]),3),matchedKicks=len(kk),medianOffset=float(np.median(kk)),pitchMass=scores,candidates=times,wordsAndSounds=len(detail),heardCalls=sum(r['calls'] for r in rows),writtenCalls=sum(s.lower().count('wake the day') for s in score))
    print(overall)
    write('Recording.json',overall)
if __name__=='__main__':analyze()
