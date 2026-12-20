"""Listen against the measured clock. A short marker separates beats or chosen intervals."""
from prepare import *
import base64,json
from scipy import signal
def play(times,kind='v',speed=.79):
    sr,x=wavfile.read(work/(kind+'.wav'),mmap=True)
    sig=[]
    for i,(a,b) in enumerate(zip(times,times[1:])):
        y=x[round(sr*a):round(sr*b)].mean(1)
        sig.append(y)
        t=np.arange(round(sr*.145))/sr
        sig.append(.064*np.sin(2*np.pi*(1450 if i%5==4 else 710)*t)*np.exp(-((t-.07)/.023)**2))
    r=sp.check_output(['ffmpeg','-v','error','-f','f32le','-ar',str(sr),'-i','-','-af',f'atempo={speed}','-ar','24000','-c:a','libmp3lame','-b:a','72k','-f','mp3','-'],input=np.concatenate(sig).astype('f').tobytes())
    print(base64.b64encode(r).decode())
if __name__=='__main__':play(json.loads(sys.argv[1]),speed=float(sys.argv[2]))
