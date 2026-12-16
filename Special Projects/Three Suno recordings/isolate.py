from measure import *
import os,sys
from scipy.io import wavfile
local=cache.parents[1]/"Speech"/".local"
sys.path.insert(0,str(local/"gpu"))
dirs=[local/"gpu-libs"/"nvidia"/f for f in ("cu13/bin/x86_64","cudnn/bin")]
dlls=[os.add_dll_directory(str(d)) for d in dirs]
os.environ['PATH']=os.pathsep.join([*map(str,dirs),os.environ['PATH']])
import onnxruntime as ort
model=cache/"UVR-MDX-NET-Voc_FT.onnx"
assert hashlib.sha256(model.read_bytes()).hexdigest()=="534b2070fcc7df514b13ef660dc8cbb328679c2374d04354a5c42bb14ecce111"
so=ort.SessionOptions()
so.intra_op_num_threads=5
so.log_severity_level=3
session=ort.InferenceSession(str(model),so,providers=[("CUDAExecutionProvider",{"cudnn_conv_algo_search":"HEURISTIC","use_tf32":0}),"CPUExecutionProvider"])
inp=session.get_inputs()[0]
print(inp.name,inp.shape,session.get_providers())
N=7680
H=1024
K=256
win=signal.windows.hann(N,sym=False).astype('f')
def separate(x):
    v=frames(np.pad(x.T,((0,0),(N//2+H*64,N//2+H*K)),mode='reflect'),N,axis=-1)[:,::H,:]
    out=np.zeros_like(x.T,order='C')
    norm=np.zeros(len(x),'f')
    fade=np.sin(np.pi*np.clip(np.minimum(np.arange(K),K-1-np.arange(K))/64,0,1)/2)**2
    block=192
    for start in range(0,(len(x)+H-1)//H+64,block):
        if start+K>v.shape[1]:break
        a=fft.rfft(v[:,start:start+K]*win,axis=-1)[:,:,:3072]
        a[:,:,:3]=0
        data=np.stack([a.real,a.imag],axis=1).reshape(1,4,K,3072).transpose(0,1,3,2).copy()
        # Symmetric inference to reduce artifacts
        def run(sign):return session.run(None,{inp.name:sign*data})[0]
        b=(run(1)-run(-1))*.5
        b=b[0].transpose(0,2,1)
        vals=fft.irfft(b[::2]+1j*b[1::2],n=N,axis=-1)*win
        for j in range(K):
            first=(start+j-64)*H-N//2
            left=max(0,-first);right=min(N,len(x)-first)
            if left>=right:continue
            out[:,first+left:first+right]+=vals[:,j,left:right]*fade[j]
            norm[first+left:first+right]+=win[left:right]**2*fade[j]
    assert norm.min()>.001
    return out.T/norm[:,None]*1.021
if __name__=='__main__':
    for n,path in enumerate(paths):
        raw=pcm(path,44100)
        voice=separate(raw)
        print(n,voice.shape,abs(voice).max(),abs(raw-voice).max())
        for stem,y in [('v',voice),('b',raw-voice)]:
            assert np.isfinite(y).all()
            wavfile.write(cache/f'{n}{stem}.wav',44100,y)
