"""Independent polyphonic note and onset evidence from the ICASSP model."""
from common import *
sys.path.insert(0,str(root/'Speech'/'.local'/'gpu'))
import onnxruntime as ort
opt=ort.SessionOptions();opt.intra_op_num_threads=3;opt.log_severity_level=3
m=ort.InferenceSession(str(cache/'deps/basic_pitch/saved_models/icassp_2022/nmp.onnx'),sess_options=opt,providers=['CPUExecutionProvider'])
for layer in ['v','b']:
 for i in range(2):
    x=signal.resample_poly(get_audio(i,layer),1,2)
    size=43844; step=size-30*256
    padded=np.pad(x,(15*256,size))
    preds=[];ts=[]
    for a in range(0,len(x),step):
        r=m.run(['StatefulPartitionedCall:1','StatefulPartitionedCall:2'],{'serving_default_input_2:0':padded[a:a+size].reshape(1,size,1)})
        preds.append(np.stack([f[0,15:-15] for f in r]))
        ts.extend((a+np.arange(preds[-1].shape[1])*256)/22050)
    note,onset=np.concatenate(preds,axis=1)
    print(i,layer,note.shape,ts[-1],flush=True)
    np.savez(cache/f'bp{i}{layer}.npz',t=np.array(ts),note=note,onset=onset)
