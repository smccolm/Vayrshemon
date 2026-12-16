"""Audition seconds or the boundaries of heard tokens. Uses the separated vocal for inspection only."""
from pathlib import Path
import sys, subprocess as sp,base64,json
import numpy as np
from scipy.io import wavfile
from scipy import signal,ndimage
root=Path(__file__).resolve().parents[2]
i=int(sys.argv[1])
p=root/'.local'/'palila-audio'/f'{i}v.wav'
sr,x=wavfile.read(p,mmap=True)
def samples(a,b):return x[round(a*sr):round(b*sr)].mean(1)
def tone(sec,hz):
    t=np.arange(round(sec*sr))/sr
    return np.sin(t*hz*2*np.pi)*np.exp(-((t-.066)/.019)**2)*.065
audio=[]
if sys.argv[2]=='cuts':
    low,high=map(float,sys.argv[3:5])
    for s in (Path(__file__).parent/('II.heard' if i else 'I.heard')).read_text(encoding='utf8').splitlines():
        if not s.strip() or s.startswith('#'):continue
        ts=list(map(float,s.split()[1:]))
        if low<=ts[0]<high:
            for a,b in zip(ts,ts[1:]):audio.extend([samples(a,b),tone(.17,630 if b!=ts[-1] else 1460)])
elif sys.argv[2]=='words':
    song=json.loads((Path(__file__).parent/f'{i}.json').read_text(encoding='utf8'))
    low,high=map(float,sys.argv[3:5])
    for row in song['rows']:
        for w in row['words']:
            if not low<=w['a']<high:continue
            audio.extend([samples(w['a'],w['b']),tone(.26,910)])
else:
    a,b,step=map(float,sys.argv[2:5])
    for t in np.arange(a,b,step):
        audio.extend([samples(t,min(t+step,b)),tone(.17,1400 if abs(t+step-round((t+step)/5)*5)<.01 else 750)])
cmd=['ffmpeg','-hide_banner','-loglevel','error','-f','f32le','-ar',str(sr),'-ac','1','-i','-','-af','atempo=0.88','-ar','24000','-b:a','96k','-f','mp3','-']
print(base64.b64encode(sp.check_output(cmd,input=np.concatenate(audio).astype('f').tobytes())).decode())
