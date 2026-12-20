"""Mix the solo and a cappella versions. Keep the comparison level-matched."""
import re
import hashlib
import subprocess
import numpy as np
from scipy import signal
from scipy.io import wavfile
from scipy.ndimage import gaussian_filter1d
from sing import CACHE, HERE, RATE, START, BEAT, LINES, PARTS, curve, ease


def db(gain):
    return 10 ** (gain / 20)


def meter(x):
    proc = subprocess.run([
        "ffmpeg", "-nostats", "-hide_banner", "-f", "f32le", "-ar", str(RATE),
        "-ac", "2", "-i", "-", "-filter:a", "ebur128=peak=true", "-f", "null", "-"],
        input=x.astype("<f4").tobytes(), check=True, capture_output=True)
    summary = proc.stderr.decode(errors="replace").split("Summary:")[-1]
    loudness, peak = [float(re.search(pattern, summary).group(1)) for pattern in
                      (r"I:\s+(-?[\d.]+) LUFS",r"Peak:\s+(-?[\d.]+) dBFS")]
    return loudness, peak


def fit(x, loudness=-17):
    level, peak = meter(x)
    return x * db(min(loudness-level, -1.5-peak))


def filter_audio(x, freq, kind="highpass"):
    return signal.sosfilt(signal.butter(2, freq, kind, fs=RATE, output="sos"), x)


def source(line, n=0):
    sr,x = wavfile.read(CACHE / f"{line}{n}.wav")
    assert sr == RATE and x.ndim == 1 and np.isfinite(x).all()
    beats, _ = PARTS[line][n-1] if n else LINES[line]
    at = START + np.array(beats)*BEAT
    t = np.arange(len(x))/RATE
    x = filter_audio(x, 78)
    # Reduce the inhale and leave the attack intact. No breath before the inner parts.
    if not n:
        breath = (.30,.44) if line!="apple" else (.245,.33)
        x *= db(-8*(1-ease((t-breath[0])/(breath[1]-breath[0]))))
    else:
        x *= ease((t-at[0]+.054)/.295)*ease((at[-1]-t+.04)/.403)
        x = filter_audio(x, 6800, "lowpass")
    # Gentle level control on a 40 ms window.
    times = np.arange(0,len(x),128)
    rms = np.sqrt(gaussian_filter1d(np.mean(x[:len(x)//128*128].reshape(-1,128)**2,axis=1), 13))
    typical = np.percentile(rms, 92)
    envelope = np.interp(t, times[:len(rms)]/RATE, rms)
    x *= (.128 / typical) * np.maximum(envelope/typical, .46)**(-.36)
    # A small swell through the held vowel, tapering to the end.
    if not n:
        first = at[-3] if line=="half" else at[-2]
        span = at[-1] - first
        shape = curve(t,[(first,-.6),(first+span*.44,1.8),(first+span*.7,.6),(at[-1],-4.9)])
        x *= db(shape)
        if line=="moon":
            x *= db(curve(t,[(at[2],0),(at[3],-1.5),(at[4],.2),(at[6],-.6),
                             (at[7],1),(at[8]-.135,-1.2),(at[8],1.1),(at[-1],.85)]))
        if line=="half":
            x *= db(curve(t,[(at[1],0),(at[2],-1.55),(at[2]+.7,.65),(at[3],-1.35),
                             (at[4],-.5),(at[6],.4)]))
        if line=="apple":
            x *= db(curve(t,[(at[0]-.15,-1.4),(at[0]+.12,-.6),(at[1],1),(at[2],0)]))
    x *= ease(t/.08)*ease((t[-1]-t)/.20)
    return x


def add(stereo, samples, pos, pan, gain):
    i = int(round(RATE*pos))
    amp = np.sqrt(np.array([1-pan,1+pan])) * db(gain)
    stereo[i:i+len(samples)] += samples[:,None] * amp


def room(x, volume):
    # Early reflections followed by a diffuse tail that darkens over time.
    y = np.zeros_like(x)
    for ch in [0,1]:
        rng = np.random.default_rng(820+ch)
        t = np.arange(int(2.23*RATE))/RATE
        impulse = rng.normal(size=len(t))
        impulse = (filter_audio(impulse,[200,7600],"bandpass")*np.exp(-t*6.2)
                   + filter_audio(impulse,[240,2400],"bandpass")*np.exp(-t*3.7))
        impulse *= ease((t-.034)/.054)
        impulse /= np.linalg.norm(impulse)
        for delay, amount in [(.017,.29),(.026,-.19),(.042,.21),(.059,.145)]:
            impulse[int((delay+rng.uniform(0,.006))*RATE)] += amount
        y[:,ch] = signal.fftconvolve(.72*x[:,ch]+.28*x[:,1-ch],impulse)[:len(x)]
    return x + db(volume)*y


def arrange(lines, harmonies=True, reverb=True):
    length = sum(dur for _,dur in lines)*BEAT+1.50
    lead = np.zeros((int(RATE*length),2))
    backing = np.zeros_like(lead)
    pos = 0.
    for line, beats in lines:
        add(lead,source(line),pos,0,{"moon":.35,"apple":-1,"half":-.6,"la":0}[line])
        if harmonies:
            for n in range(1,len(PARTS.get(line,[]))+1):
                pan, delta, level = [(-.55,.019,-12.5),(.32,.038,-12),(.65,.011,-15.8)][n-1]
                add(backing,source(line,n),pos+delta,pan,level)
        pos += beats*BEAT
    if reverb:
        music = room(lead,-16.3)+room(backing,-10)
    else:
        music = lead+backing
    t = np.arange(len(music))/RATE
    return music * ease((t[-1]-t[:,None])/.36)


def save(name, x):
    assert x.shape[1]==2 and np.abs(x).max()<1 and np.isfinite(x).all()
    # Integer 24-bit PCM with triangular dither. No compressor or limiter on the master.
    rng = np.random.default_rng(2048)
    q = np.rint(x*8388608 + rng.random(x.shape) - rng.random(x.shape)).astype("<i4")
    import wave
    path = HERE/(name+".wav")
    with wave.open(str(path),"wb") as w:
        w.setparams((2,3,RATE,0,"NONE","NONE"))
        w.writeframes(q.view("u1").reshape(-1,4)[:,:3].tobytes())
    sr,a = wavfile.read(path)
    assert sr==RATE and x.shape==a.shape and np.array_equal(a >> 8,q)
    print(name, round(len(x)/RATE,3), "seconds, LUFS and true peak", meter(a/2147483648.))


if __name__=="__main__":
    song = [("moon",18),("apple",12),("half",21)]
    save("Half for You", fit(arrange(song)))
    save("Half for You - Solo", fit(arrange(song,False,False)))
    original = CACHE / "Original.wav"
    if hashlib.sha256(original.read_bytes()).hexdigest() != "3fd5ec5e9e9f595880a4700648fa46a57b448ae2462b5051437c87e093e495b8":
        raise ValueError("Expected the first An Answer in D recording")
    sr, orig = wavfile.read(original)
    orig = signal.resample_poly(orig.astype(float)/32768, RATE, sr)
    la = arrange([("la",18)], False)
    target = min(-17,*(meter(y)[0]-meter(y)[1]-1.5 for y in [orig,la]))
    old, new = fit(orig,target), fit(la,target)
    print("Comparison, before and after",meter(old),meter(new))
    save("An Answer in D - Before and After",np.vstack([old, np.zeros((int(.25*RATE),2)), new]))
