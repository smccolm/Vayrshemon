from pathlib import Path
import sys, subprocess as sp
import numpy as np
from scipy.io import wavfile
base=Path(__file__).resolve().parent
engine=base.parent
root=engine.parent
work=root/'.local/MySky'
work.mkdir(exist_ok=True,parents=True)
mix=engine/'mp3s'/'Naraphim - Rô’nabūor.mp3'
sys.path.insert(0,str(engine/'Source'))
import acoustics
if __name__=='__main__':
    print(acoustics.analyse(mix,0,work),flush=True)
    sys.path.insert(0,str(root/'Special Projects/Three Suno recordings'))
    import isolate
    x=acoustics.pcm(mix,44100)
    v=isolate.separate(x)
    for k,y in [('v',v),('b',x-v)]:
        wavfile.write(work/(k+'.wav'),44100,y)
    print(len(v),np.max(abs(v)))
