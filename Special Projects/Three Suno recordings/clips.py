"""Short listening comparisons. No pitch, timing or loudness normalization."""
from measure import *
from scipy.io import wavfile
def examples():
    for n,(name,segments) in enumerate([
        ('Rise - Core, me, own',[(66.54,73.37),(143.08,149.13),(219.31,225.36)]),
        ('Bad II - The choir reads the cues',[(88.01,95.46),(175.82,180.5),(293.12,300.0)]),
        ('Fire - The returning downbeat',[(241.8,256.46)])
    ]):
        if n<2:sr,x=wavfile.read(cache/f'{n}v.wav',mmap=True)
        else:sr,x=48000,pcm(paths[n])
        parts=[]
        for a,b in segments:
            y=x[round(a*sr):round(b*sr)].copy()
            if parts:parts.append(np.zeros((round(.39*sr),2),'f'))
            for side,d in [(y,.045),(y[::-1],.24 if n!=2 else .36)]:
                m=round(sr*d)
                side[:m]*=(.5-.5*np.cos(np.linspace(0,np.pi,m)))[:,None]
            parts.append(y)
        out=np.concatenate(parts)
        dest=Path(name+'.mp3')
        sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(sr),'-ac','2','-i','-','-b:a','224k','-metadata','title='+name,'-metadata','artist=Naraphim','-metadata','comment='+('Vocal estimate, edited excerpts' if n<2 else 'Original mix, excerpt'),str(dest)],input=out.tobytes(),check=True)
        decoded=pcm(dest,sr)
        assert decoded.shape==out.shape
        print(dest,round(len(decoded)/sr,2),'s',round(float(abs(decoded).max()),4),'peak')
if __name__=='__main__':examples()
