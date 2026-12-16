"""Stereo measurements used in the three-song study, on the original mix timeline."""
import json, re, subprocess as sp, sys
from pathlib import Path
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from PIL import Image
from scipy import fft,signal

def pcm(path,rate=48000):
    cmd=['ffmpeg','-v','error','-i',str(path),'-map','0:a:0','-ac','2','-ar',str(rate),'-f','f32le','-']
    return np.frombuffer(sp.check_output(cmd),'<f4').reshape(-1,2)

def probe(path):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))

def loudness(path):
    run=sp.run(['ffmpeg','-nostats','-hide_banner','-i',str(path),'-map','0:a:0','-af','ebur128=peak=true',
        '-f','null','-'],capture_output=True,check=True)
    summary=run.stderr.decode(errors='ignore').split('Summary:')[-1]
    result={}
    for key,field in [('integrated','I'),('lra','LRA'),('tp','Peak')]:
        match=re.search(field+r':\s+(-?[\d.]+)',summary)
        if not match:raise ValueError('Unable to measure '+field+' for '+str(path))
        result[key]=float(match[1])
    return result

def windows(ch,n,hop):
    return sliding_window_view(np.pad(ch,n//2),n)[::hop]

def analyse(path,i,work):
    audio=pcm(path)
    seconds=len(audio)/48000
    if seconds<3 or not np.isfinite(audio).all() or not np.any(audio):raise ValueError('Check sound in '+str(path))
    left,right=audio.T
    mid=(left+right)*.5
    def frames(ch):return ch[:len(ch)//480*480].reshape(-1,480)
    power=np.array([(frames(ch)**2).mean(1)for ch in [mid,(left-right)*.5]])
    peaks=np.maximum(abs(frames(left)).max(1),abs(frames(right)).max(1))
    # Keep 10 ms attacks separate from the slower, higher resolution spectrum.
    view=windows(signal.resample_poly(mid,1,2),1536,240)
    wind=np.hanning(1536).astype('f');freq=fft.rfftfreq(1536,1/24000)
    bands=[];edges=[0,120,400,1800,4500,11000]
    for start in range(0,len(view),1024):
        mag=abs(fft.rfft(view[start:start+1024]*wind,axis=1))/wind.sum()
        bands.append([(mag[:,(freq>=a)&(freq<b)]**2).sum(1)for a,b in zip(edges,edges[1:])])
    np.savez(work/f'{i}.npz',peaks=peaks,power=power,band=np.hstack(bands))
    wind=np.hanning(8192).astype('f')
    bins=np.rint(np.geomspace(45,16000,321)*8192/48000).astype(int)
    mags=[]
    for ch in audio.T:
        view=windows(ch,8192,1920);tiles=[]
        for start in range(0,len(view),256):
            power=(abs(fft.rfft(view[start:start+256]*wind,axis=1))/wind.sum())**2
            tiles.append(np.maximum.reduceat(power,bins,axis=1)[:,:-1])
        mags.append(np.vstack(tiles))
    z=(mags[0]+mags[1])*.5
    if len(z)>8100:z=z[:len(z)//2*2].reshape(-1,2,320).max(1)
    db=10*np.log10(np.maximum(z.T[::-1],1e-15))
    Image.fromarray(np.clip((db+91)*255/76,0,255).astype('uint8')).save(work/f'{i}mix.png')
    return seconds

def separate(path,work,take):
    # Reuse the local, hash-checked UVR inference and complementary residual.
    study=Path(__file__).resolve().parents[2]/'Special Projects/Three Suno recordings'
    sys.path.insert(0,str(study))
    try:import isolate
    finally:sys.path.pop(0)
    x=pcm(path,44100);v=isolate.separate(x)
    assert np.isfinite(v).all() and v.shape==x.shape
    for key,samples in [('voices',v),('backing',x-v)]:
        dest=work/(take['id']+'-'+key+'.mp3')
        sp.run(['ffmpeg','-v','error','-f','f32le','-ac','2','-ar','44100','-i','-',
                '-c:a','libmp3lame','-b:a','192k',str(dest)],input=np.ascontiguousarray(samples,dtype='<f4').tobytes(),check=True)
        take[key]=str(dest)
