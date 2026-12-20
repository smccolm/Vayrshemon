"""Recover word guides for the seven legacy studies without replacing any take."""
from hashlib import sha256
import json
from types import SimpleNamespace

import numpy as np
from scipy.signal import butter, sosfilt

from ..direction import GROUPS, groups
from ..expression import _cut, controls
from ..native import require
from ..render import MUSIC, _prepare
from ..score import CARDS
from ..voice import HERE, RATE
from .composition import voice
from .library import seed
from .sound import unpack_wav


def spaces(text, frames):
    # Centre of each inter-word space, including the model's initial token.
    ends = np.cumsum(frames)*(RATE//40)
    return [(int(ends[j])+int(ends[j+1]))//2 for j,c in enumerate(text) if c==" "]


def warp(sample, name):
    """Integrate the original piecewise-linear duration tier up to a word edge."""
    times,_,holds = MUSIC[name]
    x,y = [],[]
    for a,b,hold in zip(times,times[1:],holds):
        for fraction,value in ((.01,1),(.22,hold),(.72,hold),(.99,1)):
            x.append((a+(b-a)*fraction)*RATE)
            y.append(value)
    at = [round(times[0]*RATE),*(t for t in x if t<sample),sample]
    values = np.interp(at,x,y)
    return round(float(np.sum(np.diff(at)*(values[:-1]+values[1:])/2)))


def recover(card,cues):
    takes = [SimpleNamespace(phones=c["modelInput"],speed=c["speed"],trim=c["trimSeconds"],
                             gain_db=c["relativeGainDb"],contour=c["contour"]) for c in cues]
    if card in GROUPS:
        phrases = iter(takes)
        for group,text in groups(takes,card):
            wave,frames = voice().perform(text,group.speed,controls(len(text),group.knots))
            require(sha256(frames.astype("<i4").tobytes()).hexdigest()==group.timing_hash,
                    "Group timing differs from the study")
            raw = sosfilt(butter(2,65,btype="highpass",fs=RATE,output="sos"),wave)
            offsets = spaces(text,frames)
            for phrase in group.phrases:
                count = next(phrases).phones.count(" ")
                yield _cut(raw,phrase),[n-phrase.start_ms*(RATE//1000) for n in offsets[:count]]
                offsets = offsets[count+1:]
    else:
        for take in takes:
            text = take.phones
            wave,frames = voice().perform(text,take.speed,np.tile([1,0,0],(len(text)+2,1)))
            offsets = spaces(text,frames)
            trace = {}
            audio = _prepare(wave,take,trace=trace)
            if take.contour:
                offsets = [warp(n,take.contour) for n in offsets]
            else:
                offsets = [n-round(take.trim*RATE) for n in offsets]
            yield audio,[n-trace["trim"] for n in offsets]


def build():
    result = {}
    for card in CARDS:
        record,raw = seed(card)
        pcm = unpack_wav(raw)
        cues = record["cues"]
        rows = []
        samples = np.zeros(len(pcm))
        for cue,(wave,edges) in zip(cues,recover(card,cues),strict=True):
            a,b = cue["sampleRange"]
            samples[a:b] = wave
            require(len(edges)+1==len(cue["roman"].split()) and
                    all(l<r for l,r in zip([0]+edges,edges+[b-a])), "Check word boundaries in "+card)
            rows.append(edges)
        require(np.array_equal(pcm,np.rint(samples*(26000/np.max(abs(samples))))),
                "Different audio for "+card)
        result[record["audioSha256"]] = rows
    return (json.dumps(result,sort_keys=True,indent=2)+"\n").encode()


if __name__=="__main__":
    data = build()
    target = HERE/"Listening"/"study-timing.json"
    if target.exists():
        require(target.read_bytes()==data,"Review the changed study timing")
    else:
        with target.open("xb") as f:
            f.write(data)
    print("Checked word timing against the original seven recordings.")
