"""GPU transcription with local Dettato weights, stored as evidence for all three signals."""
from common import *
import time,gc
os.environ['DETTATO_WEIGHTS']=str(cache/'weights')
import dettato,torch
torch.set_num_threads(5)
t0=time.time()
model=dettato.Dettato.from_pretrained('cuda')
for layer in ('b','v','mix'):
    for i in range(2):
        dst=cache/f'n{i}{layer}.json'
        if dst.exists():continue
        x=get_audio(i,layer) if layer!='mix' else get_audio(i,'b')+get_audio(i,'v')
        print(layer,i,len(x),flush=True)
        tr=model.transcribe(x,44100)
        print(round(time.time()-t0,1),tr.summary(),flush=True)
        write(dst,[dict(name=t.name,program=int(t.program),perc=t.is_drum,notes=t.notes.round(5).tolist())for t in tr.tracks])
        del x,tr
        gc.collect();torch.cuda.empty_cache()
