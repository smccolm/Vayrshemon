"""Cue-local pitch editing. Times in both splines are relative to the cue start."""
from copy import deepcopy

import numpy as np

from ..native import require
from ..voice import RATE
from .ranges import guides
from .sound import MIN_STEP, _shape, contour, measure, pack, unpack_wav


def reference(store, info, pcm, index):
    """Always resynthesise from the dry source, even after saving a second edit."""
    cue = info["cues"][index]
    saved = cue.get("intonation")
    if saved:
        original, raw = store.take(saved["baseTake"])
        require(original["audioSha256"] == saved["baseAudioSha256"] and
                original["cues"][index]["native"] == cue["native"], "Pitch source changed")
        start, end = original["cues"][index]["sampleRange"]
        require(end-start == np.diff(cue["sampleRange"])[0], "Pitch timing changed")
        return unpack_wav(raw)[start:end]
    return pcm[slice(*cue["sampleRange"])]


def layout(frames, slots, start, size):
    # Endpoints sit on the real sample edges. Place the interior handles in
    # speech, not in any long quiet tail left by the model.
    voiced = np.array([n-start for n,hz,*_ in frames if hz is not None],dtype=int)
    first,last = (int(voiced[0]),int(voiced[-1])) if len(voiced)>1 else (0,size)
    sentence = [0]
    for part in (.12,.39,.65,.87):
        n = round(first + part*(last-first))
        if sentence[-1]+MIN_STEP <= n <= size-MIN_STEP:
            sentence.append(n)
    sentence.append(size)
    words = []
    for row in slots:
        a,b = (n-start for n in row["sampleRange"])
        words.append(a)
        pitch = voiced[(voiced>=a) & (voiced<b)]
        positions = (.24,.76) if len(pitch)>=70 else (.5,)
        for part in positions:
            n = int(pitch[round(part*(len(pitch)-1))]) if len(pitch) else (a+b)//2
            if words[-1]+MIN_STEP <= n <= b-MIN_STEP:
                words.append(n)
    if words:
        words.append(size)
    return {name:[[n,0.] for n in nodes] for name,nodes in
            (("sentence",sentence),("words",words))}, [first,last]


def validate(layers, expected):
    require(isinstance(layers,dict) and layers.keys()==expected.keys(), "Expected sentence and words")
    for lane,points in layers.items():
        require(isinstance(points,list) and len(points)==len(expected[lane]) and
                all(isinstance(p,list) and len(p)==2 and type(p[0]) is int and p[0]==n
                    and type(p[1]) in (int,float) and -3<=p[1]<=3
                    for p,(n,_) in zip(points,expected[lane])),
                "Keep the "+lane+" sample positions and use offsets from −3 to +3 semitones")


def study(store, info, pcm, index, words=None):
    require(type(index) is int and 0<=index<len(info["cues"]), "Unknown cue")
    cue = info["cues"][index]
    a,b = cue["sampleRange"]
    saved = cue.get("intonation",{})
    dry = reference(store,info,pcm,index)
    frames = contour(dry,a,5)["frames"]
    if saved:
        slots = [dict(word=w["word"],sampleRange=[a+n for n in w["offsets"]],estimated=True)
                 for w in saved["slots"]]
    else:
        if words is None:
            words = guides(info,store,pcm)
        slots = [{k:w[k] for k in ("word","sampleRange","estimated")} for w in words if w["cue"]==index]
    grid, voice = layout(frames,slots,a,b-a)
    layers = saved.get("layers",grid)
    validate(layers,grid)
    return dict(take=info["take"],cue=index,audioSha256=info["audioSha256"],
                baseTake=saved.get("baseTake",info["take"]),
                baseAudioSha256=saved.get("baseAudioSha256",info["audioSha256"]),
                reason=saved.get("reason",cue.get("intent","")),sampleRange=[a,b],
                wordEstimates=slots,voiceOffsets=voice,layers=deepcopy(layers),
                rateHz=RATE,stepMs=5,measured=[[n,hz] for n,hz,*_ in frames])


def curve(points, samples, voice):
    """Cubic easing with a horizontal tangent on both sides of every join."""
    if not points:
        return np.zeros_like(samples,dtype=float)
    x,y = np.asarray(points,dtype=float).T
    # Carry the edge values through lead-in and tail silence. Keep every
    # interior handle fixed even if the first or last word is unvoiced.
    x[0] = min(voice[0],x[1]-1)
    x[-1] = max(voice[1],x[-2]+1)
    i = np.searchsorted(x,samples).clip(1,len(x)-1)
    t = ((samples-x[i-1])/(x[i]-x[i-1])).clip(0,1)
    return y[i-1]+(y[i]-y[i-1])*t*t*(3-2*t)


def render(dry, plan, layers):
    validate(layers,plan["layers"])
    if not any(st for points in layers.values() for _,st in points):
        return dry
    def pitch(n):
        return sum(curve(points,n,plan["voiceOffsets"]) for points in layers.values())
    left = plan["sampleRange"][0]
    samples = np.array([n-left for n,hz in plan["measured"] if hz])
    require(len(samples)>2 and np.max(np.abs(pitch(samples)))>.001,
            "No pitch change in voiced speech. Adjust a point nearer a vowel.")
    # Do not let overlap-add replace breaths, silences or untouched words.
    # Keep each continuous voiced run intact and ease to dry PCM at its edges.
    mask = np.zeros(len(dry))
    for run in np.split(samples,np.flatnonzero(np.diff(samples)>MIN_STEP)+1):
        if np.max(np.abs(pitch(run)))<.001:
            continue
        a,b = max(0,run[0]-MIN_STEP),min(len(dry),run[-1]+MIN_STEP)
        n = np.arange(b-a)
        mask[a:b] = np.sin(np.minimum(1,np.minimum(n,b-a-1-n)/(2*MIN_STEP))*np.pi/2)**2
    changed = _shape(dry.astype(float)/32768,0,0,1,spline=pitch)*32768
    require(np.isfinite(changed).all(),"Invalid pitch resynthesis")
    changed *= min(1,32000/max(1,np.max(abs(changed))))
    result = np.rint(dry+mask*(changed-dry)).astype("<i2")
    measure(result)
    return result


def revision(store, info, raw, index, layers, reason):
    """Create one reversible change without modifying the library or source."""
    pcm = unpack_wav(raw)
    plan = study(store,info,pcm,index)
    a,b = plan["sampleRange"]
    out = pcm.copy()
    out[a:b] = render(reference(store,info,pcm,index),plan,layers)
    require(not np.array_equal(out[a:b],pcm[a:b]),"No audible change available")
    slots = [dict(word=w["word"],offsets=[n-a for n in w["sampleRange"]]) for w in plan["wordEstimates"]]
    cues = deepcopy(info["cues"])
    cues[index]["intonation"] = dict(baseTake=plan["baseTake"],baseAudioSha256=plan["baseAudioSha256"],
                                    layers=deepcopy(layers),slots=slots,reason=reason)
    change = dict(cue=index,reason=reason,scope="intonation",
                  measurements=dict(before=measure(pcm[a:b]),after=measure(out[a:b]),
                                    shiftSamples=0,preservedExterior=True))
    result = {k:info[k] for k in ("bookSha256","layout","revision","assets","voiceMix","engine",
                                 "progressive","sourceTitle","pronunciation","phrasing") if k in info}
    result.update(format="speech.revision.1",status="Provisional performance",parent=info["take"],
                  parentAudioSha256=info["audioSha256"],change=change,cues=cues)
    return result,pack(out)
