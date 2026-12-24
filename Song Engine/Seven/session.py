"""The seven selected masters. Times are always relative to the decoded mix."""
from pathlib import Path
import sys,os,subprocess as sp,hashlib,json
import numpy as np
from scipy.io import wavfile
from scipy import signal,ndimage,fft
D=Path(__file__).resolve().parent
engine=D.parent
root=engine.parent
work=root/'.local/Seven-20261223'
read=lambda p:json.loads(Path(p).read_text('utf8'))
editions={'15':(3,1,'The ice break'),'20':(9,0,'The reed choir'),'16':(6,0,'Echo gorge'),'12':(1,0,'Answering stars'),'10':(5,0,'Wild honey'),'09':(8,0,'Rain on bronze'),'19':(2,0,'The loom')}
scores={n:read(D/'Performances'/n/'submitted.json') for n in editions}
paths={n:engine/'mp3s'/('Naraphim - '+scores[n]['title']+'.mp3') for n in editions}
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=1)+'\n','utf8',newline='\n')
sys.path.insert(0,str(engine/'Source'))
import acoustics
def sub(n):return work/n
def movie_name(n):
    return paths[n].with_suffix('.mp4').name
def prepare(n,layers=False):
    path=paths[n]
    folder=sub(n)
    folder.mkdir(parents=True,exist_ok=True)
    sha=hashlib.sha256(path.read_bytes()).hexdigest()
    reviewed=read(D/'Performances'/n/'performance.json')
    assert sha==reviewed['audioHash'], 'Recording differs from reviewed take'
    if layers:
        sys.path.insert(0,str(root/'Special Projects/Three Suno recordings'))
        import isolate
        x=acoustics.pcm(path,44100)
        v=isolate.separate(x)
        assert x.shape==v.shape and np.isfinite(v).all()
        for stem,y in [('v',v),('b',x-v)]:
            wavfile.write(folder/(stem+'.wav'),44100,y)
    if all((folder/f).exists() for f in ['facts.json','0.npz','0mix.png']):
        assert read(folder/'facts.json')['hash']==sha
        return
    length=acoustics.analyse(path,0,folder)
    a=np.load(folder/'0.npz')
    z=np.maximum(0,np.diff(np.log(a['band']+1e-6),axis=1)).mean(0)
    z-=z.mean()
    bpms=fft.rfftfreq(2**20,.01)*60
    bpm=float(bpms[np.argmax(abs(fft.rfft(z,2**20))*((bpms>93)&(bpms<184)))])
    assert abs(length-reviewed['length'])<.002
    print(n,path.name,length,bpm,flush=True)
    save(folder/'facts.json',dict(source=path.name,hash=sha,seconds=length,tempoCandidate=bpm,link=reviewed['source']))
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('numbers',nargs='*')
    parser.add_argument('--layers',action='store_true',help='Also run the optional local vocal separator')
    args=parser.parse_args()
    for n in args.numbers or editions:prepare(n,args.layers)
