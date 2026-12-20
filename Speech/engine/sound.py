"""Bounded, reversible edits on one dry mono cue. Keep the exterior PCM intact."""
from hashlib import sha256
from io import BytesIO
import math
import sys
import wave

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.signal import butter, sosfiltfilt

from ..native import require
from ..render import _PRAAT
from ..voice import RATE, LOCAL

ACTIONS = {
    "softer": ("Lower this phrase by 2.5 dB.", {"gainDb": -2.5}),
    "louder": ("Lift this phrase by 2 dB.", {"gainDb": 2.}),
    "slow": ("Give this phrase 12% more time.", {"duration": 1.12}),
    "brisk": ("Shorten this phrase by 10%.", {"duration": .90}),
    "lower": ("Lower the voiced pitch by a semitone.", {"pitch": -1.}),
    "higher": ("Raise the voiced pitch by a semitone.", {"pitch": 1.}),
    "linger": ("Wait another 180 ms afterwards.", {"gapDeltaMs": 180}),
    "closer": ("Bring the next entry up to 135 ms closer.", {"gapDeltaMs": -135}),
    "gentle": ("Ease back, linger and let the pitch settle.",
               {"gainDb": -1.4, "duration": 1.06, "pitch": -.35, "arc": .65}),
    "alive": ("Move the pitch up and back within this phrase.", {"arc": 1.9}),
}
LIMITS = {"gainDb": (-8, 6), "pitch": (-4, 4), "arc": (-3, 3), "trimStartMs": (0, 350),
          "duration": (.75, 1.35), "gapDeltaMs": (-1200, 2000)}
CURVE_DB = (-15,6)
MIN_STEP = RATE//200


def unpack_wav(raw):
    with wave.open(BytesIO(raw)) as f:
        require((f.getframerate(), f.getnchannels(), f.getsampwidth()) == (RATE, 1, 2)
                and 0 < f.getnframes() <= 300*RATE, "Unexpected WAV format or duration")
        pcm = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2")
        require(pcm.size == f.getnframes(), "Incomplete WAV")
        return pcm


def pack(pcm):
    require(pcm.dtype == np.dtype("<i2") and pcm.ndim == 1 and 0 < pcm.size <= RATE*300,
            "Recording must be 1–300 seconds or a shorter cue")
    stream = BytesIO()
    with wave.open(stream, "wb") as f:
        f.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        f.writeframes(pcm.tobytes())
    return stream.getvalue()


def measure(x):
    f = x.astype(float) / 32768
    peak = np.max(np.abs(f))
    rms = np.sqrt(np.mean(f*f))
    require(peak < .99995 and rms > .00008, "Clipped or silent cue")
    flags = []
    # A detached attack may be an artefact or a real consonant. Flag for listening only.
    n = min(len(x)//240, 32)
    energy = np.sqrt(np.mean(f[:n*240].reshape(-1,240)**2, axis=1))
    for i in range(5,n-6):
        if max(energy[:i]) > .01 and max(energy[i:i+3]) < .002 and max(energy[i+3:]) > .04:
            flags.append({"check":"detached onset","listenMs":10*i})
            break
    return dict(seconds=round(len(x)/RATE, 4), peakDb=round(20*math.log10(peak), 2), flags=flags,
                rmsDb=round(20*math.log10(rms), 2), pcmSha256=sha256(x.tobytes()).hexdigest())


def de_ess(raw, sampleRange, cutoffHz, reductionDb):
    """Reduce a localized sibilant without delaying the remaining speech."""
    pcm = unpack_wav(raw)
    a,b = sampleRange
    fade = RATE//200
    require(type(a) is int and type(b) is int and 0<=a<b<=len(pcm)
            and 2*fade<=b-a<=RATE//2, "Choose a burst of 10–500 ms")
    # Filter with real context on both sides. Only blend within the marked
    # burst, reaching exactly the original sample at both ends.
    start = max(0,a-RATE//25)
    sos = butter(5,cutoffHz,fs=RATE,output="sos")
    low = sosfiltfilt(sos,pcm[start:b+RATE//25])[a-start:b-start]
    t = np.arange(b-a)
    envelope = np.sin(np.minimum(1,np.minimum(t,b-a-1-t)/fade)*np.pi/2)**2
    x = pcm[a:b]
    filtered = np.rint(x + envelope*(1-10**(-reductionDb/20))*(low-x))
    require(np.max(np.abs(filtered))<32766 and np.any(filtered!=x), "Clipping or no audible edit")
    out = pcm.copy()
    out[a:b] = filtered
    return pack(out), dict(sampleRange=[a,b],before=measure(x),after=measure(out[a:b]))


def replace_word(raw, span, synthesis, start, final):
    """Match the level in a fixed slot. Refuse cuts through strong sounds."""
    pcm = unpack_wav(raw)
    a,b = span
    width = b-a
    fade = RATE//250
    require(width>=4*fade and type(start) is int and 0<=start<len(synthesis),
            "Check word length and synthesisStart")
    missing = max(0,start+width-len(synthesis))
    require(not missing or final and missing<=min(width//5,RATE//10),
            "The replacement word is too short for this interval")
    old = pcm[a:b].astype(float)
    new = np.pad(synthesis[start:start+width].astype(float),(0,missing))
    rms = lambda x: np.sqrt(np.mean(x*x))
    require(np.isfinite(new).all() and rms(new)>1e-6,"Empty replacement")
    new *= min(rms(old)/rms(new),32000/np.max(abs(new)))
    for x in (old,new):
        require(max(rms(x[:fade]),rms(x[-fade:]))<32768*10**(-36/20),
                "A word boundary is too loud for a clean join. Try another score or a phrase preview.")
    ramp = np.sin(np.linspace(0,np.pi/2,fade))**2
    new[:fade] = ramp*new[:fade]+(1-ramp)*old[:fade]
    new[-fade:] = ramp*old[-fade:]+(1-ramp)*new[-fade:]
    out = pcm.copy()
    out[a:b] = np.rint(new).astype("<i2")
    require(not np.array_equal(pcm,out),"No audible change available")
    return pack(out),dict(wordRange=[a,b],synthesisStart=start,padSamples=missing,
                          fadeSamples=fade,shiftSamples=0,preservedExterior=True,
                          before=measure(pcm[a:b]),after=measure(out[a:b]))


def inspect_audio(pcm, cues):
    start = 0
    stats = []
    for cue in cues:
        a, b = cue["sampleRange"]
        require(start <= a < b <= len(pcm) and not pcm[start:a].any(), "Invalid cue or pause")
        stats.append(measure(pcm[a:b]))
        start = b
    require(stats and not pcm[start:].any(), "Unexpected tail")
    return stats


def _pitch_editor():
    location = str(LOCAL / "packages")
    if location not in sys.path:
        sys.path.append(location)
    import parselmouth as pm
    require(pm.__version__ == "0.4.7", "Check pitch editor version")
    return pm


def contour(pcm, start=0, step_ms=10):
    """Measure the finished audio. Never interpolate F0 across breath or silence."""
    require(step_ms in (5,10,20,40) and RATE//10<=len(pcm)<=RATE*60,
            "Choose 100 ms to 60 seconds of speech and a 5, 10, 20 or 40 ms step")
    pm = _pitch_editor()
    x = pcm.astype(float)/32768
    with _PRAAT:
        track = pm.Sound(x,sampling_frequency=RATE).to_pitch_ac(
            time_step=step_ms/1000,pitch_floor=65,pitch_ceiling=455)
        centers = np.rint(track.xs()*RATE).astype(int)
        values = track.selected_array.copy()
    # RMS over a 25 ms window around each pitch estimate.
    half = RATE//80
    power = np.concatenate(([0.],np.cumsum(x*x)))
    rms2 = (power[centers+half]-power[centers-half])/(2*half)
    db = 10*np.log10(np.maximum(rms2,1e-12))
    frames = []
    for n,level,hz,strength in zip(centers,db,values["frequency"],values["strength"],strict=True):
        reliable = hz>0 and strength>=.6 and level>-75
        frames.append([start+int(n),round(float(hz),1) if reliable else None,
                       round(float(level),2),round(float(strength),3)])
    return dict(columns=["sample","pitchHz","rmsDbFS","periodicity"],frames=frames,
                sampleRange=[start,start+len(x)],rateHz=RATE,stepMs=step_ms,rmsWindowMs=25)


def apply_gain_curve(x, points):
    """Smooth dB offsets at cue-relative samples after trim and time changes."""
    require(2<=len(points)<=128 and all(len(p)==2 and type(p[0]) is int and
            type(p[1]) in (int,float) and CURVE_DB[0]<=p[1]<=CURVE_DB[1] for p in points),
            "Expected 2–128 pairs of sample offset and gain in dB")
    times,levels = zip(*points)
    require(0<=times[0] and times[-1]<=len(x) and
            all(b-a>=MIN_STEP for a,b in zip(times,times[1:])),
            "Place gain points in the phrase, in order and at least 5 ms apart")
    envelope = PchipInterpolator(times,levels)
    t = np.arange(len(x)).clip(times[0],times[-1])
    return x*10**(envelope(t)/20)


def _shape(x, pitch, arc, duration, spline=None):
    pm = _pitch_editor()
    from parselmouth.praat import call
    with _PRAAT:
        pm.praat.run("random_initializeWithSeedUnsafelyButPredictably (1907)")
        try:
            sound = pm.Sound(x, sampling_frequency=RATE)
            manip = call(sound, "To Manipulation", .005, 90, 455)
            if pitch or arc or spline is not None:
                tier = call(manip, "Extract pitch tier")
                points = [(call(tier, "Get time from index", i), call(tier, "Get value at index", i))
                          for i in range(1, int(call(tier, "Get number of points")) + 1)]
                require(len(points) > 2, "No stable voiced region to adjust")
                call(tier, "Remove points between", 0, sound.duration)
                offsets = (spline(np.asarray([t*RATE for t,hz in points])) if spline is not None else
                           [pitch + arc*math.sin(math.pi*t/sound.duration)**2 for t,hz in points])
                for (time, hz), delta in zip(points,offsets,strict=True):
                    call(tier, "Add point", time, hz*2**(delta/12))
                call([tier, manip], "Replace pitch tier")
            if duration != 1:
                tier = call(manip, "Extract duration tier")
                call(tier, "Add point", sound.duration/2, duration)
                call([tier, manip], "Replace duration tier")
            changed = call(manip, "Get resynthesis (overlap-add)").values[0].copy()
        finally:
            pm.praat.run("random_initializeSafelyAndUnpredictably ()")
    require(abs(len(changed) - len(x)*duration) < RATE*.01, "Timing outside tolerance")
    if duration == 1:
        changed = np.pad(changed[:len(x)], (0, max(0, len(x)-len(changed))))
    return changed


def revise(raw, cues, index, patch, fresh=None):
    """Cues are a detached copy. Absolute sample coordinates always refer to the current take."""
    require(set(patch) <= LIMITS.keys() | {"gainCurve"} and (patch or fresh is not None), "Invalid change")
    for name, value in patch.items():
        if name=="gainCurve":
            continue
        low, high = LIMITS[name]
        require(type(value) in (int, float) and low <= value <= high, "Invalid " + name)
    pcm = unpack_wav(raw)
    inspect_audio(pcm, cues)
    require(type(index) is int and 0 <= index < len(cues), "Select an existing cue")
    cue = cues[index]
    a, b = cue["sampleRange"]
    next_start = cues[index+1]["sampleRange"][0] if index+1 < len(cues) else len(pcm)
    gap = next_start-b
    gap_delta = round(patch.get("gapDeltaMs", 0)*RATE/1000)
    new_gap = max(min(gap, RATE//25), gap + gap_delta)
    require(new_gap <= 5*RATE, "Pause exceeds five seconds")
    x = (pcm[a:b] if fresh is None else fresh).astype(float)
    if patch.get("trimStartMs"):
        x = trim(x, patch["trimStartMs"])
    if patch.get("pitch") or patch.get("arc") or patch.get("duration", 1) != 1:
        x = _shape(x/32768, patch.get("pitch", 0), patch.get("arc", 0),
                   patch.get("duration", 1))*32768
        x[:96] *= np.linspace(0, 1, 96)
        x[-96:] *= np.linspace(1, 0, 96)
    if "gainCurve" in patch:
        x = apply_gain_curve(x,patch["gainCurve"])
    requested = patch.get("gainDb", 0)
    peak = float(np.max(abs(x)))
    require(peak > 1 and np.isfinite(x).all(), "Empty repair")
    actual = min(requested, 20*math.log10(32000/peak))
    y = np.rint(x*10**(actual/20)).astype("<i2")
    require(not np.array_equal(y, pcm[a:b]) or gap != new_gap, "No audible change available")
    end = a + len(y)
    delta = end + new_gap - next_start
    changed = np.concatenate([pcm[:a], y, np.zeros(new_gap, "<i2"), pcm[next_start:]])
    cue["sampleRange"] = [a, end]
    for later in cues[index+1:]:
        later["sampleRange"] = [n + delta for n in later["sampleRange"]]
    inspect_audio(changed, cues)
    require(np.array_equal(changed[:a], pcm[:a]) and
            np.array_equal(changed[end+new_gap:], pcm[next_start:]), "Outside edit changed")
    return pack(changed), dict(appliedGainDb=round(actual, 3), shiftSamples=delta,
                               gapDeltaSamples=new_gap-gap, preservedExterior=True,
                               before=measure(pcm[a:b]), after=measure(y))


def trim(x, ms):
    result = x[round(ms*RATE/1000):].copy()
    require(0 <= ms <= 350 and len(result) >= RATE//8, "Check onset trim")
    result[:96] *= np.linspace(0, 1, 96)
    return result
