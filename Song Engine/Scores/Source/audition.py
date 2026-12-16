"""Local A/B proof. Hear an excerpt of the studio mix, then a plain synthesized reading of the MIDI."""
from perform import *
import subprocess
rate=24000
def audition(i,start,span,expressive=False):
    sr=rate;N=int(span*sr)
    y=np.zeros(N)
    t=0;active={}
    fn=out/(name(i)+(' - Performance' if expressive else '')+'.mid')
    for m in mido.MidiFile(fn,charset='utf8'):
        t+=m.time
        if t>start+span+10:break
        if m.type not in ('note_on','note_off'):continue
        k=m.channel;p=m.note
        if m.type=='note_on' and m.velocity:
            active[(k,p)]=(t,m.velocity)
            continue
        a,v=active.pop((k,p))
        if t<start or a>start+span:continue
        low=int(round((a-start)*sr));high=min(N,round((t-start+.055)*sr))
        if low>=high:continue
        u=np.arange(high-low)/sr
        w=2*np.pi*440*2**((p-69)/12)*u
        if k==9:
            tone=np.sin(2*np.pi*(70+110*np.exp(-u*80))*u) if p==36 else np.random.default_rng(1).normal(0,.15 if p>=42 else .36,len(u))
            tone*=np.exp(-u*22)
        else:
            tone=np.sin(w)+.28*np.sin(w*2)+.13*np.sin(w*3)
            if k in (3,5):tone*=np.exp(-u*3)
        tone*=np.clip(u*120,0,1)*np.clip((t-a+.055-u)/.055,0,1)*v/100*[1,.46,.30,.29,.19,.85,.25,.3,.3,.65][k]
        y[max(0,low):high]+=tone[max(0,-low):]
    src=study/'Media'/f'{i}mix.mp3'
    x=np.frombuffer(subprocess.check_output(['ffmpeg','-loglevel','error','-ss',str(start),'-t',str(span),'-i',str(src),'-vn','-ac','1','-ar',str(sr),'-f','f32le','-']),'<f4')
    def norm(x):return x/max(.01,abs(x).max())
    wavfile.write(cache/'ab.wav',sr,(np.r_[norm(x),np.zeros(8000),norm(y)]*30000).astype('int16'))
if __name__=='__main__':audition(int(sys.argv[1]),float(sys.argv[2]),float(sys.argv[3]))
