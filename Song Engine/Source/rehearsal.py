"""Render the seven printed MIDI parts against the original tempo map for instant A/B listening."""
import sys,subprocess as sp
from pathlib import Path
import numpy as np
from scipy import signal
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/palila-score/deps'))
import mido

RATE=32000
# Gain, pan, attack, release, exponential decay and relative partial amplitudes.
VOICES={
  0:(.95,0,.014,.07,.35,[1,.27,.17,.08,.035]),
  1:(.51,-.24,.03,.13,.34,[1,.18,.22,.1,.05]),
  2:(.38,.29,.018,.075,.34,[1,.12,.04]),
  3:(.37,-.37,.003,.085,4,[1,.5,.18,.14,.03,.05]),
  4:(.22,.43,.065,.15,.17,[1,.54,.31,.19,.16,.08,.055]),
  5:(.78,0,.005,.065,1.75,[1,.38,.26,.07]),
  9:(.68,0,.001,.06,0,[])
}
def synthesise(path,length):
    audio=np.zeros((round(length*RATE),2),dtype='f')
    rng=np.random.default_rng(917)
    time=0;active={};count=0
    for event in mido.MidiFile(path,charset='utf8'):
        time+=event.time
        if event.type not in ('note_on','note_off'):continue
        k,p=event.channel,event.note
        if event.type=='note_on' and event.velocity:
            assert (k,p) not in active
            active[k,p]=(time,event.velocity);continue
        a,velocity=active.pop((k,p));count+=1
        gain,pan,attack,release,decay,harmonics=VOICES[k]
        lo=round(a*RATE);hi=min(len(audio),round((time+release)*RATE))
        if lo>=hi:continue
        u=np.arange(hi-lo,dtype='f')/RATE
        if k==9:
            if p in (35,36):
                y=np.sin(2*np.pi*(51*u+1.35*(1-np.exp(-90*u))))*np.exp(-16*u)
            else:
                noise=np.diff(rng.standard_normal(len(u)+1,dtype='f'))
                if p in (38,40):
                    y=(.4*np.sin(1194*u)+.17*noise)*np.exp(-24*u)
                else:
                    y=.082*noise*np.exp(-(44 if p==42 else 17)*u)
        else:
            freq=440*2**((p-69)/12)
            phase=(2*np.pi*freq)*u
            if k in (0,1,2,4):
                phase+=.26*np.sin(2*np.pi*5.3*u)*np.clip((u-.13)*4,0,1)
            y=sum(weight*np.sin(j*phase)for j,weight in enumerate(harmonics,1) if j*freq<RATE*.47)
            if k in (1,4):y=.80*y+.20*np.sin(phase*1.0045)
            y*=np.exp(-u*decay)
        env=np.minimum(np.clip(u/attack,0,1),np.clip((time-a+release-u)/release,0,1))
        y*=env*gain*(velocity/100)**1.25
        audio[lo:hi,0]+=y*(1-pan)**.5
        audio[lo:hi,1]+=y*(1+pan)**.5
    assert not active and abs(time-length)<.01 and count
    for delay,level in [(31,.092),(53,.066),(81,.05),(131,.032)]:
        lag=round(delay*.001*RATE)
        audio[lag:]+=level*audio[:-lag,::-1]
    audio=signal.sosfilt(signal.butter(2,28,'highpass',fs=RATE,output='sos'),audio,axis=0).astype('<f4')
    y=np.tanh(audio/max(.001,float(np.sqrt(np.mean(audio**2)))*4.5))
    y[-RATE//20:]*=np.linspace(1,0,RATE//20)[:,None]
    print(path.name,count,'score notes rendered',flush=True)
    return y*.93

def render(path,dest,length):
    audio=synthesise(path,length)
    tmp=dest.with_suffix('.pending.mp3')
    sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ac','2','-ar',str(RATE),'-i','-',
            '-c:a','libmp3lame','-b:a','192k',str(tmp)],input=audio.tobytes(),check=True)
    tmp.replace(dest)
