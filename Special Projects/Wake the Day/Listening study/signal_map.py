from prepare import *
from scipy import fft, ndimage
from numpy.lib.stride_tricks import sliding_window_view
def db(y):
    return 10*np.log10(np.maximum(1e-14,y))
def sig(k):
    return measure.pcm(mp3,44100) if k=='mix' else load(k)
def chroma_notation(n):
    return 'C C# D Eb E F F# G Ab A Bb B'.split()[round(n)%12]+str(round(n)//12-1)
if __name__=='__main__':
    for k in ['mix','v','b']:
        x=sig(k)
        y=signal.resample_poly(x.mean(1),80,147)
        frames=sliding_window_view(np.pad(y,(600,600)),1200)[::120]
        f=fft.rfftfreq(1200,1/24000)
        bins=[0,80,160,320,700,1500,3200,6000,10000,13000]
        win=signal.windows.hann(1200,sym=False).astype('f')
        mat=np.concatenate([np.abs(fft.rfft(block*win))/300 for block in np.array_split(frames,50)])
        energies=np.array([(mat[:,(f>=a)&(f<b)]**2).sum(1)/3 for a,b in zip(bins,bins[1:])])
        changes=np.maximum(0,np.diff(np.log1p(250*mat),axis=0,prepend=0))
        flux=np.array([changes[:,(f>=a)&(f<b)].sum(1) for a,b in zip(bins,bins[1:])])
        del mat,changes
        # local correlation, centre and side energy per 10 ms bin
        z=x.reshape(-1,441,2)
        l,r=z[:,:,0],z[:,:,1]
        spec={'energy':energies,'flux':flux,'bins':bins}
        for lab,d in [('mid',(l+r)/2),('side',(l-r)/2),('l',l),('r',r)]:
            spec[lab]=(d*d).mean(1)
        np.savez(cache/('sig-'+k+'.npz'),**spec)
        print(k,'RMS',db((x*x).mean()),'corr',np.corrcoef(x.T)[0,1],'width',db(spec['side'].mean()/spec['mid'].mean()))
        if k=='v':continue
        for t in [0,12,32,47,63,80,96,112,124,144,162,179,196,212,221,238,252]:
            s=np.sum(flux[2:,t*200:t*200+3300],axis=0)
            s=s-s.mean()
            ac=signal.correlate(s,s)[len(s)-1:]/(s@s)
            def get(p,q):return p+np.argmax(ac[p:q])
            j=get(88,117);k2=get(187,231);k4=get(378,459);k8=get(760,920)
            print(t,'lags',j,k2,k4,k8,round(96000/k8,2),'strength', np.round(ac[[j,k2,k4,k8]],2))
