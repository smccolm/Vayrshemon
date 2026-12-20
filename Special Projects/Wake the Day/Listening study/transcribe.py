from pathlib import Path
import sys,os, json,gc
import numpy as np
from scipy.io import wavfile
base=Path(__file__).resolve().parents[3]
models=base/'.local'/'palila-score'
cache=base/'.local'/'wake-day-study'
sys.path.insert(0,str(models/'deps'))
os.environ['DETTATO_WEIGHTS']=str(models/'weights')
import torch,dettato
torch.set_num_threads(5)
print('Dettato',torch.__version__,torch.cuda.get_device_name(),flush=True)
d=dettato.Dettato.from_pretrained('cuda')
def get(k):
    sr,x=wavfile.read(cache/(k+'.wav'),mmap=True)
    assert sr==44100
    return x.mean(1)
for k in ['v','b','mix']:
    x=get(k) if k!='mix' else get('v')+get('b')
    tr=d.transcribe(x,44100)
    print(k,tr.summary(),flush=True)
    (cache/('det-'+k+'.json')).write_text(json.dumps([dict(name=t.name,program=int(t.program),perc=bool(t.is_drum),notes=t.notes.round(5).tolist()) for t in tr.tracks]))
    del x,tr
    gc.collect();torch.cuda.empty_cache()
