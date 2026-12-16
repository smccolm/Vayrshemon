from pathlib import Path
import os,json,sys,math,collections,hashlib
import numpy as np
from scipy import signal,ndimage
from scipy.io import wavfile
here=Path(__file__).resolve().parent
out=here.parent
engine=out.parent
root=engine.parent
cache=root/'.local'/'palila-score'
wav=root/'.local'/'palila-audio'
study=root/'Special Projects'/'Palila fawe'/'Listening study'
sys.path.insert(0,str(cache/'deps'))
takes=['I','II']
def load(p):return json.loads(p.read_text(encoding='utf8'))
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
meta=load(study/'Measurements.json')['fullTracks']
lyrics=[load(engine/'Source'/f'{i}.json') for i in range(2)]
def pitch(n):return 'C Db D Eb E F F# G Ab A Bb B'.split()[int(n)%12]+str(int(n)//12-1)
def name(i):return 'Palila Fāwe '+takes[i]
def sec(t):return f'{int(t)//60}:{t%60:05.2f}'
def get_audio(i,k):
    sr,x=wavfile.read(wav/f'{i}{k}.wav',mmap=True)
    return x.mean(axis=1)
