from measure import *
from scipy.io import wavfile
labels="C Db D Eb E F Gb G Ab A Bb B".split()
def pitch(k):return labels[k%12]+str(k//12-1)
def metr(y):
    # Harmonic support per pitch in 100 ms windows. Restrict range to the prominent treble vocal line.
    sr=11025
    y=signal.resample_poly(y.mean(1),1,4)
    size=1200
    view=frames(np.pad(y,(size//2,size//2)),size)[::220]
    win=np.hanning(size).astype('f')
    scale=np.arange(47,92,.1)
    freq=440*2**((scale-69)/12)
    idx=np.rint(freq[:,None]*np.arange(1,9)*4096/sr).astype(int).clip(0,2048)
    w=np.array([1,.87,.7,.59,.5,.46,.42,.38])
    f0=[]
    for st in range(0,len(view),192):
        z=view[st:st+192]*win
        p=abs(fft.rfft(z,4096,axis=-1))/win.sum()
        p[:,:40]=0
        h=(p[:,idx]**.69)
        score=h@w
        score-=.55*(p[:,np.rint(idx[:,0]*.5).astype(int)]**.69)
        score*=np.minimum(1,(h[:,:,0]+.015)/(np.max(h,axis=(1,2))[:,None]+1e-7)*2.8)**.25
        k=score.argmax(1)
        best=score[np.arange(len(z)),k]
        f0.append(np.stack((scale[k],best,np.sqrt((z**2).mean(1))),1))
    return np.concatenate(f0)
def part(n):
    out={}
    for stem in ['v','b']:
        sr,x=wavfile.read(cache/f'{n}{stem}.wav',mmap=True)
        assert sr==44100
        rms=(x[:len(x)//441*441].reshape(-1,441,2)**2).mean((1,2))
        out['rms'+stem]=rms
        if stem=='v':out['f0']=metr(x)
        y=signal.resample_poly(x.mean(1),1,4)
        win=4096
        window=np.hanning(win).astype('f')
        view=frames(np.pad(y,win//2),win)[::551]
        hist=[]
        for st in range(0,len(view),200):
            a=abs(fft.rfft(view[st:st+200]*window,16384,axis=1))[:,:3500]/window.sum()
            i,j=np.where((a[:,1:-1]>a[:,:-2])&(a[:,1:-1]>a[:,2:])&(a[:,1:-1]>.0004))
            j+=1
            v=a[i,j]
            k=(j+.5*(a[i,j-1]-a[i,j+1])/(a[i,j-1]+a[i,j+1]-2*v))*11025/16384
            sem=69+12*np.log2(k/440)
            near=np.rint(sem).astype(int)
            mat=np.zeros((len(a),100),'f')
            np.add.at(mat,(i,np.clip(near,0,99)),v**.88*np.exp(-.5*((sem-near)/.29)**2))
            hist.append(mat)
        out['harm'+stem]=np.vstack(hist)
    np.savez(cache/f'{n}-voice.npz',**out)
if __name__=='__main__':
    for n in range(3):
        part(n)
        print(n)
