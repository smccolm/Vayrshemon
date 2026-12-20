"""Listening-guide data. Compare six held syllables and two returns of the dance chorus."""
from measure import *
from scipy.io import wavfile
from checks import section
# The band is chosen from the strong harmonics visible in these specific holds.
def hold(audio,start,end,harmonic):
    sr=6300
    center=440*2**(1/12)*harmonic
    sig=signal.resample_poly(audio[round(start*44100):round(end*44100)].mean(1),1,7)
    win=630
    spec=abs(fft.rfft(frames(sig,win)[::126]*np.hanning(win),sr,axis=1))/315
    low=int(center*.96)
    k=spec[:,low:int(center*1.04)].argmax(1)+low
    j=np.arange(len(k))
    l,m,r=spec[j,k-1],spec[j,k],spec[j,k+1]
    hz=k+.5*(l-r)/(l+r-2*m-1e-12)
    cents=1200*np.log2(hz/center)
    print(start,end,harmonic, 'center',round(float(np.median(hz)),1),'cents p10/90',np.round(np.percentile(cents,[10,90])), 'min dB',round(float(db(m.min()**2))))
    return dict(fromSec=start,toSec=end,harmonic=harmonic,values=np.rint(cents).astype(int).tolist())
def build():
    songs=json.loads((cache/'songs.json').read_text(encoding='utf8'))
    data=json.loads(Path('Measurements.json').read_text())
    for i,spans in enumerate([[(68.7,73.1,2),(145,148.85,5),(221.8,224.95,2)],[(33,44.5,2),(333.65,345.8,2),(427.1,441.8,2)]]):
        sr,a=wavfile.read(cache/f'{i}v.wav',mmap=True)
        assert sr==44100
        songs[i]['holds']=[hold(a,*w) for w in spans]
    stems=np.load(cache/'2-voice.npz')
    songs[2]['levels']={k:[section(stems['rms'+k],i/10,(i+4)/10) for i in range(2350,2660)] for k in 'vb'}
    for song,d in zip(songs,data):
        assert song['sha256']==d['sha256']
        song['bpm']=round(d['pulse_bpm'])
        song['loudest']=d['strongest_3s_end_and_lufs']
    Path('Media/audio.js').write_text('const tracks = '+json.dumps(songs,ensure_ascii=False)+';\n',encoding='utf-8')
if __name__=='__main__':build()
