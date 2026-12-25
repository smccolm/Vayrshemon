"""Measurements and local vocal estimates. Film sound always comes from the MP3."""
from pathlib import Path
import sys, json, hashlib
import numpy as np
from scipy.io import wavfile
from scipy import fft, signal, ndimage
D = Path(__file__).resolve().parent
E = D.parent
cache = E.parent/'.local/Mountains-25'
source = E.parent/'Special Projects/Across the Sound'
sys.path.insert(0,str(E/'Source'))
import acoustics

def read(p):return json.loads(p.read_text('utf8'))
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=1)+'\n','utf8',newline='\n')
seasons={'09':('summer',0),'14':('winter',1),'19':('spring',1)}
def folder(n):return D/'Performances'/n
def score(n):
    f=folder(n)/'submitted.json'
    if f.exists():return read(f)
    return next(s for s in read(source/'Scores.json') if s['n']==n)
def audio(n):return E/'mp3s'/('Naraphim - '+score(n)['title']+'.mp3')
def measure(n):
    work=cache/n
    work.mkdir(exist_ok=True,parents=True)
    p=audio(n)
    digest=hashlib.sha256(p.read_bytes()).hexdigest()
    folder(n).mkdir(exist_ok=True,parents=True)
    write(folder(n)/'submitted.json',score(n))
    length=acoustics.analyse(p,0,work)
    a=np.load(work/'0.npz')
    f=np.maximum(0,np.diff(np.log(a['band']+1e-6),axis=1)).mean(0)
    bpms=fft.rfftfreq(2**20,.01)*60
    bpm=float(bpms[np.argmax(abs(fft.rfft(f-f.mean(),2**20))*((bpms>91)&(bpms<175)))])
    season,take=seasons[n]
    uid,dur=read(source/'Takes.json')[n][take]
    assert abs(length-sum(a*int(b) for a,b in zip([60,1],dur.split(':'))))<=1
    fact=dict(seconds=length,hash=digest,tempoCandidate=bpm,link='https://suno.com/song/'+uid)
    write(work/'facts.json',fact)
    print(n,p.name,fact,flush=True)
    x=acoustics.pcm(p,44100)
    v=isolate.separate(x)
    assert x.shape==v.shape and np.isfinite(v).all()
    wavfile.write(work/'v.wav',44100,v)
    levels=np.sqrt((v[:len(v)//441*441].reshape(-1,441,2)**2).mean((1,2)))
    mask=ndimage.maximum_filter1d(levels,23)>np.percentile(levels,95)*.066
    runs=np.where(np.diff(np.r_[0,mask,0]))[0].reshape(-1,2)*.01
    print('Sung candidates',[(round(a,2),round(b,2)) for a,b in runs if b-a>.22],flush=True)
if __name__=='__main__':
    sys.path.insert(0,str(E.parent/'Special Projects/Three Suno recordings'))
    import isolate
    for n in sys.argv[1:] or seasons:measure(n)
