from prepare import *
from scipy import signal, ndimage, fft
sr,v=wavfile.read(work/'v.wav',mmap=True)
a=signal.resample_poly(v.mean(1),16000,sr)
frames=np.lib.stride_tricks.sliding_window_view(np.pad(a,320),640)[::160]
amp=np.sqrt((frames**2).mean(1));db=20*np.log10(amp+1e-8)
m=abs(fft.rfft(frames*np.hanning(640).astype('f'),axis=1))
high=20*np.log10(np.linalg.norm(m[:,130:],axis=1)/320+1e-7)
diff=ndimage.gaussian_filter1d(np.maximum(0,np.diff(np.log(m+.05),n=1,axis=0)).mean(1),1.8)
starts=signal.find_peaks(diff,distance=12,prominence=.025)[0]
hh=signal.find_peaks(ndimage.gaussian_filter1d(high,2.1),distance=14,prominence=7,height=-48)[0]
trough=signal.find_peaks(-ndimage.gaussian_filter1d(db,1.3),distance=12,prominence=6)[0]
for i,j in [(7,22),(26,33),(33,40),(40,47),(47,54),(54,61),(61,69),(69,76),(76,84),(84,91),(91,97),(97,105),(105,112),(112,119),(119,127),(127,134),(134,141),(141,148),(148,158)]:
 print(i,' '.join(f'{t/100:g}'+('s' if t in hh else 'v' if t in trough else '') for t in sorted(set([*starts,*hh,*trough])) if i<=t/100<j and (t in trough or db[t]>-47) and (t in hh or t in trough or diff[t]>.065)))
b=np.load(work/'0.npz')['band']
z=np.maximum(0,np.diff(np.log(b+1e-6),axis=1)).mean(0);z-=z.mean()
t=(.5+np.arange(len(z)))*.01
bpms=np.arange(130,134,.005)
scores=[abs(z@np.exp(2j*np.pi*(bpm/60)*t)) for bpm in bpms]
print('rate',bpms[np.argmax(scores)])
