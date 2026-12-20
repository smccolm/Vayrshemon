"""Measure the sung waveform independently of the guide pitch and verify the published mixes."""
import hashlib
import json
import numpy as np
from scipy.io import wavfile
from scipy.signal import find_peaks
from sing import START, BEAT, LINES, RATE, HERE
from mix import meter


def pitch_midi(frame):
    """First highly periodic lag in 200–710 Hz, with fractional-sample interpolation."""
    x = frame - np.mean(frame)
    scale = np.dot(x,x)
    if scale < 1e-8:
        return None
    n = len(x)
    ac = np.correlate(x,x,"full")[n-1:n+int(RATE/200)+1]
    squares = np.r_[0.,np.cumsum(x*x)]
    k = np.arange(len(ac))
    ac /= np.sqrt(squares[n-k]*(squares[-1]-squares[k])).clip(min=1e-10)
    peaks, _ = find_peaks(ac,height=.74)
    peaks = peaks[peaks>=RATE/710.]
    if not len(peaks):
        return None
    k = peaks[ac[peaks]>.94*ac[peaks].max()][0]
    l,c,r = ac[k-1:k+2]
    offset = .5*(l-r)/(l-2*c+r)
    return 69+12*np.log2((RATE/(k+offset))/440)


def check_notes(line, y, shift):
    beats, melody = LINES[line]
    onset = np.array(beats)*BEAT+START+shift
    measured = []
    for note, start, end in zip(melody,onset,onset[1:]):
        ts = np.linspace(start+.24*(end-start),start+.72*(end-start),15)
        frames = [y[int(t*RATE)-1024:int(t*RATE)+1024] for t in ts]
        vals = [p for f in frames if (p:=pitch_midi(f)) is not None]
        if not vals:
            raise ValueError((line,note,start))
        cents = int(round(100*(np.median(vals)-note)))
        measured.append(dict(note=note, time_s=round(start,3), periodic_frames=len(vals),
                             median_cents=cents))
    print(line,[r["median_cents"] for r in measured])
    return measured


def read(name):
    p = HERE / (name+".wav")
    sr, pcm = wavfile.read(p)
    assert sr==RATE and pcm.shape[1]==2 and pcm.dtype==np.int32
    y = pcm/2147483648.
    lufs, peak = meter(y)
    assert peak < -1 and np.isfinite(y).all() and abs(lufs+17)<.25
    info = dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(), seconds=round(len(y)/RATE,3),
                LUFS=lufs, dBTP=peak)
    return y, info


if __name__=="__main__":
    ab = "An Answer in D - Before and After"
    dry = "Half for You - Solo"
    files = {name:read(name) for name in (ab, dry, "Half for You")}
    y = files[ab][0]
    split = round(8.2*RATE)
    levels = [meter(y[:round(7.95*RATE)])[0],meter(y[split:])[0]]
    assert abs(levels[0]-levels[1])<=.2
    results = {"la":check_notes("la", y[split:].mean(axis=1), 0)}
    for name,start in [("moon",0),("apple",18),("half",30)]:
        results[name] = check_notes(name, files[dry][0][:,0], start*BEAT)
    offsets = [abs(r["median_cents"]) for notes in results.values() for r in notes]
    if max(offsets) >= 50:
        raise ValueError("A measured note center is at least half a semitone off the score")
    print("Median absolute center error in cents",np.median(offsets),"largest",max(offsets))
    summary = dict(files={name:info for name,(_,info) in files.items()}, comparison_LUFS=levels,
                   sample_rate=RATE, bits=24, notes=results,
                   median_absolute_cents=float(np.median(offsets)), max_absolute_cents=max(offsets))
    (HERE/"Listening checks.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
