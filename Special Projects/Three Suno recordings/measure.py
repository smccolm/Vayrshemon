from pathlib import Path
import subprocess as sp, json, re, hashlib
FOLDER=Path("D:/Music/Suno/Favorites")
names=["Naraphim - I am Meant to Rise!.mp3","Naraphim - It’s Good to Be Bad II.mp3","Naraphim - Free In The Fire.mp3"]
paths=[FOLDER/n for n in names]
def tags(p):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','format_tags','-of','json',str(p)]))['format']['tags']

import numpy as np
from scipy import signal,fft,ndimage
from numpy.lib.stride_tricks import sliding_window_view as frames
from PIL import Image
import io
cache=Path(__file__).resolve().parents[2]/'.local'/'listening-3'
cache.mkdir(exist_ok=True)
def pcm(p,rate=48000):
    return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(p),'-map','0:a:0','-ac','2','-ar',str(rate),'-f','f32le','-']),'<f4').reshape(-1,2)
def ebur(p):
    o=sp.run(['ffmpeg','-hide_banner','-nostats','-i',str(p),'-map','0:a:0','-af','ebur128=peak=true','-f','null','-'],capture_output=True,check=True).stderr.decode(errors='ignore')
    tail=o.split('Summary:')[-1]
    numbers=[float(re.search(rx,tail)[1]) for rx in [r'I:\s+(-?[\d.]+) LUFS',r'LRA:\s+(-?[\d.]+) LU',r'Peak:\s+(-?[\d.]+) dBFS']]
    loud=np.array(re.findall(r't:\s*([\d.]+).*?M:\s*(-?[\d.]+)\s+S:\s*(-?[\d.]+)',o),dtype='f')
    return numbers,loud
def db(x):
    return 10*np.log10(np.maximum(x,1e-15))
def analyse(n,p):
    x=pcm(p)
    seconds=len(x)/48000
    lv,curve=ebur(p)
    l,r=x.T
    mid=(l+r)*.5
    side=(l-r)*.5
    sums=[np.mean(y*y,dtype=float) for y in [mid,side]]
    sdb=float(db(sums[1]/sums[0]))
    rho=float(np.mean(l*r,dtype=float)/(np.mean(l*l,dtype=float)*np.mean(r*r,dtype=float))**.5)
    print(n,seconds,lv,curve.shape, 'S/M dB',sdb,'corr',rho)
    summary=dict(length=seconds,integrated=lv[0],lra=lv[1],tp=lv[2],sideDb=sdb,corr=rho,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),tags=tags(p))
    (cache/f'{n}.json').write_text(json.dumps(summary,ensure_ascii=False),encoding='utf-8')
    sample=lambda y: y[:len(y)//480*480].reshape(-1,480)
    power=np.array([(sample(y)**2).mean(1) for y in [mid,side]])
    peaks=np.maximum(abs(sample(l)).max(1),abs(sample(r)).max(1))
    del x,l,r,side
    # 10 ms time steps for attack detection
    y=signal.resample_poly(mid,1,2)
    s=24000
    win=1536
    view=frames(np.pad(y,(win//2,win//2)),win)[::240]
    flux=[];powerbands=[]
    edges=[0,120,400,1800,4500,11000]
    f=fft.rfftfreq(win,1/s)
    wind=np.hanning(win).astype('f')
    for start in range(0,len(view),1024):
        spec=abs(fft.rfft(view[max(0,start-2):start+1024]*wind,axis=1))/wind.sum()
        diff=np.maximum(0,np.diff(np.log1p(1100*spec),n=1,axis=0,prepend=0))
        flux.append(np.array([diff[:,(f>=a)&(f<b)].mean(1) for a,b in zip(edges,edges[1:])])[:,int(start>0)*2:])
        powerbands.append(np.array([(spec[:,(f>=a)&(f<b)]**2).sum(1) for a,b in zip(edges,edges[1:])])[:,int(start>0)*2:])
    flux=np.hstack(flux);powerbands=np.hstack(powerbands)
    # Stereo spectrogram 170.7 ms window, 40 ms step.
    win=8192
    wind=np.hanning(win).astype('f')
    freq=fft.rfftfreq(win,1/48000)
    bins=np.geomspace(45,16000,321)
    m=np.maximum(1,np.rint(bins/(48000/win))).astype(int)
    mags=[]
    x=pcm(p)
    for ch in x.T:
        view=frames(np.pad(ch,(win//2,win//2)),win)[::1920]
        tiles=[]
        for st in range(0,len(view),256):
            spec=(abs(fft.rfft(view[st:st+256]*wind,axis=1))/wind.sum())**2
            tiles.append(np.maximum.reduceat(spec, np.minimum(m,len(freq)-1),axis=1)[:,:-1])
        mags.append(np.vstack(tiles))
    z=(mags[0]+mags[1])*.5
    # Tonal estimates from fine-grained local peaks with parabolic interpolation.
    sr=12000
    win=4096
    wind=np.hanning(win).astype('f')
    y=signal.resample_poly(y,1,2)
    view=frames(np.pad(y,(win//2,win//2)),win)[::600]
    fine=[];pc=[]
    for st in range(0,len(view),192):
        a=abs(fft.rfft(view[st:st+192]*wind,16384,axis=1))[:,:3400]/wind.sum()
        i,j=np.where((a[:,1:-1]>a[:,:-2])&(a[:,1:-1]>a[:,2:])&(a[:,1:-1]>.00025))
        j+=1
        v=a[i,j]
        k=(j+.5*(a[i,j-1]-a[i,j+1])/(a[i,j-1]+a[i,j+1]-2*v))*sr/16384
        pitch=69+12*np.log2(k/440)
        near=np.rint(pitch).astype(int)
        w=v**.85*np.exp(-.5*((pitch-near)/.25)**2)
        mat=np.zeros((len(a),100),'f')
        np.add.at(mat,(i,np.clip(near,0,99)),w)
        fine.append(mat)
    notes=np.vstack(fine)
    np.savez(cache/f'{n}.npz',peaks=peaks,power=power,flux=flux,band=powerbands,notes=notes,loud=curve)
    np.save(cache/f'{n}-spec.npy',z)
if __name__=="__main__":
    for n,p in enumerate(paths):analyse(n,p)
