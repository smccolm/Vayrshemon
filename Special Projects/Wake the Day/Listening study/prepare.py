from pathlib import Path
import sys, os, json, subprocess as sp, hashlib, shutil
import numpy as np
from scipy import signal
from scipy.io import wavfile
home=Path(__file__).resolve().parent
base=home.parents[2]
cache=base/'.local'/'wake-day-study'
cache.mkdir(exist_ok=True)
mp3=base/'Song Engine'/'mp3s'/'Naraphim - Wake the Day.mp3'
modeldir=base/'.local'/'palila-score'
sys.path.insert(0,str(base/'Special Projects'/'Three Suno recordings'))
import measure
hashid=hashlib.sha256(mp3.read_bytes()).hexdigest()
assert hashid=='355838f18bf1362e9c234d8c171269cca5d90806b0d187787344d727de289624'
def load(k):
    sr,x=wavfile.read(cache/(k+'.wav'),mmap=True)
    assert sr==44100
    return x
def prepare():
    import isolate
    x=measure.pcm(mp3,44100)
    v=isolate.separate(x)
    assert v.shape==x.shape and np.isfinite(v).all()
    for k,a in [('v',v),('b',x-v)]:
        wavfile.write(cache/(k+'.wav'),44100,a)
        sp.run(['ffmpeg','-v','error','-y','-i',str(cache/(k+'.wav')),'-b:a','192k',str(home/({'v':'Voices','b':'Backing'}[k]+'.mp3'))],check=True)
    print('UVR done',x.shape,np.max(np.abs(load('b')+load('v')-x)),flush=True)
    lv,curve=measure.ebur(mp3)
    np.save(cache/'loudness.npy',curve)
    print('EBU',lv,flush=True)
    (cache/'ebu.json').write_text(json.dumps(lv))
    sys.path.insert(0,str(base/'Speech'/'.local'/'gpu'))
    import onnxruntime as ort
    opt=ort.SessionOptions();opt.intra_op_num_threads=4;opt.log_severity_level=3
    sess=ort.InferenceSession(str(modeldir/'deps/basic_pitch/saved_models/icassp_2022/nmp.onnx'),sess_options=opt,providers=['CPUExecutionProvider'])
    for k in ['v','b','mix']:
        raw=load(k) if k!='mix' else x
        y=signal.resample_poly(raw.mean(1),1,2)
        size=43844; step=size-30*256
        padded=np.pad(y,(15*256,size))
        preds=[];ts=[]
        for a in range(0,len(y),step):
            r=sess.run(['StatefulPartitionedCall:1','StatefulPartitionedCall:2'],{'serving_default_input_2:0':padded[a:a+size].reshape(1,size,1)})
            preds.append(np.stack([f[0,15:-15] for f in r]))
            ts.extend((a+np.arange(preds[-1].shape[1])*256)/22050)
        note,onset=np.concatenate(preds,axis=1)
        print('Basic Pitch',k,note.shape,ts[-1],flush=True)
        np.savez(cache/('bp'+k+'.npz'),t=np.array(ts),note=note,onset=onset)
if __name__=='__main__':prepare()
