"""Independent English letter evidence on the mix and the vocal estimate, locally."""
from pathlib import Path
import os,torch,torchaudio as ta,numpy as np,subprocess as sp,itertools,json
cache=Path(__file__).resolve().parents[3]/'.local/wake-day-study'
weights=cache/'wav2vec2_fairseq_base_ls960_asr_ls960.pth'
torch.set_num_threads(4)
bundle=ta.pipelines.WAV2VEC2_ASR_BASE_960H
assert weights.is_file()
model=bundle.get_model(dl_kwargs={'model_dir':str(cache),'weights_only':True}).eval().cuda()
labels=bundle.get_labels()
for k in ['v','mix']:
    path=cache/'v.wav' if k=='v' else cache.parents[1]/'Song Engine/mp3s/Naraphim - Wake the Day.mp3'
    y=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(path),'-ar','16000','-ac','1','-f','f32le','-']),'<f4')
    logits=[]
    for a in range(0,len(y),16*16000):
        left,right=max(a-32000,0),a+18*16000
        block=y[left:right].copy()
        block=(block-block.mean())/max(block.std(),.0001)
        with torch.inference_mode():
            z=model(torch.from_numpy(block[None,:]).cuda())[0].log_softmax(-1)[0].cpu().numpy()
        ii=(a-left)//320
        logits.append(z[ii:ii+800])
    z=np.concatenate(logits)
    np.savez(cache/f'ctc-{k}.npz',logits=z,labels=np.array(labels))
    for j in range(0,len(z),800):
        print(k,j/50,''.join(labels[c] for c,_ in itertools.groupby(z[j:j+800].argmax(-1)) if c).replace('|',' '),flush=True)
