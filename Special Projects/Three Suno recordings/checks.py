"""Regenerate measurements cited in the listening guide from the cached analysis arrays."""
from measure import *
from scipy.io import wavfile

def section(power, start, stop):
    return round(float(db(power[round(start*100):round(stop*100)].mean())),2)

def chroma_match(track,rate,anchor,repeat,duration):
    chroma=track[:,36:84].reshape(-1,4,12).sum(1)
    chroma=ndimage.gaussian_filter1d(chroma,1.5,axis=0)
    chroma-=chroma.mean(1)[:,None]
    chroma/=np.linalg.norm(chroma,axis=1)[:,None]+1e-6
    size=round(duration*rate)
    s=round(rate*anchor)
    ref=chroma[s:s+size]
    best=[]
    for shift in range(12):
        A=np.roll(ref,shift,axis=1)
        scores=[(float(np.sum(A*chroma[t:t+size]))/size,t) for t in range(round((repeat-1.8)*rate),round((repeat+1.8)*rate))]
        val,ix=max(scores)
        best.append(dict(shift=shift,similarity=round(val,4),start=round(ix/rate,3),lag=round((ix-s)/rate,3)))
    return sorted(best,key=lambda x:-x['similarity'])

def partial(a,b):
    sr,x=wavfile.read(cache/'1v.wav',mmap=True)
    y=signal.resample_poly(x[round(sr*a):round(sr*b)].mean(1),1,7)
    spec=abs(fft.rfft(frames(y,630)[::63]*np.hanning(630),6300,axis=1))
    k=spec[:,880:984].argmax(1)+880
    j=np.arange(len(k))
    l,m,r=spec[j,k-1],spec[j,k],spec[j,k+1]
    hz=k+.5*(l-r)/(l+r-2*m-1e-12)
    return [round(float(i),1) for i in np.percentile(hz,[10,50,90])]

def run(n):
    mix=np.load(cache/f'{n}.npz')
    sides=np.load(cache/f'{n}-voice.npz')
    result=json.loads((cache/f'{n}.json').read_text(encoding='utf8'))
    result.pop('tags')
    # Spectrum of the attack envelope around the common beat family.
    flux=mix['flux'].mean(0)
    s=abs(fft.rfft(flux-ndimage.gaussian_filter1d(flux,12),600000))
    result['pulse_bpm']=round((s[12000:14000].argmax()+12000)*.01,2)
    result['strongest_3s_end_and_lufs']=np.round(mix['loud'][mix['loud'][:,2].argmax()][[0,2]].astype(float),2).tolist()
    a,b,c,d=[(74,150.3,226.65,21),(107,209.9,361.45,21),(77.5,164.1,250.7,25)][n]
    result['first_window']=[a,a+d]
    result['repeat_tests']={}
    for layer,data,fps in [('mix',mix['notes'],20),('voice',sides['harmv'],11025/551),('backing',sides['harmb'],11025/551)]:
        result['repeat_tests'][layer]=[chroma_match(data,fps,a,target,d) for target in (b,c)]
    result['windows']=[]
    for l,r in [[(42,64),(120,142),(196.3,218.3),(181,193),(194.5,198.5),(225,235),(300,310)],
                [(107,128),(209.9,230.9),(361.45,382.45),(242.7,258),(259.2,270),(427,439),(439.6,442)],
                [(77.5,102.5),(164.1,189.1),(250.7,275.7),(237.5,249),(251,263),(295,304)]][n]:
        level=lambda x: section(x,l,r)
        result['windows'].append(dict(times=[l,r],mix=level(mix['power'].sum(0)),vocals=level(sides['rmsv']),backing=level(sides['rmsb']),
                           side_over_mid=round(level(mix['power'][1])-level(mix['power'][0]),2)))
    if n==1:
        result['vocal_partial_hz_p10_p50_p90']={f'{a}-{b}':partial(a,b) for a,b in [(33,41),(334,342),(427,442)]}
    return result

if __name__=='__main__':
    summary=[run(i) for i in range(3)]
    for x in summary:
        print(x['pulse_bpm'],x['strongest_3s_end_and_lufs'],x.get('vocal_partial_hz_p10_p50_p90'))
        print([row[0] for row in x['repeat_tests']['mix']])
        print(x['windows'])
    Path('Measurements.json').write_text(json.dumps(summary,indent=2,default=float)+'\n')
