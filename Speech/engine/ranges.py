"""Recording-relative, half-open PCM selections and approximate word guides."""
from functools import lru_cache
from hashlib import sha256
import json
import re
import numpy as np

from ..native import require
from ..voice import HERE, RATE

WINDOWS = (4, 10, 36)
MIN_VIEW = RATE//1000


def checked_span(span, size):
    require(isinstance(span,(list,tuple)) and len(span)==2 and
            all(type(n) is int for n in span) and 0<=span[0]<span[1]<=size,
            "Choose a nonempty sample range within this recording")
    return list(span)


def bounds(size, center, width):
    width = min(size,max(MIN_VIEW,round(width)))
    start = max(0,min(size-width,round(center-width/2)))
    return [start,start+width]


def around(size, span):
    a,b = span
    return bounds(size,(a+b)/2,(b-a)*1.45)


def timestamp(sample, digits=3):
    scale = 10**digits
    seconds, fraction = divmod(round(sample*scale/RATE),scale)
    return f"{seconds//60}:{seconds%60:02}.{fraction:0{digits}}"


def chapter_clock(elapsed, total):
    """Format both sample positions at whole seconds on the chapter timeline."""
    if not total:
        return ""

    def stamp(samples):
        minutes,seconds = divmod(samples//RATE,60)
        if total>=3600*RATE:
            return f"{minutes//60:02}:{minutes%60:02}:{seconds:02}"
        return f"{minutes:02}:{seconds:02}"

    return f"{stamp(elapsed)} / {stamp(total)}"


def interval(span):
    digits = 5 if span[1]-span[0] < RATE//100 else 3
    return " – ".join(timestamp(n,digits) for n in span)


def duration(span):
    return f"{(span[1]-span[0])*1000/RATE:,.3f}".rstrip("0").rstrip(".")+" ms"


def cue_at(info, sample, span=None):
    """Keep the previous cue in gaps, except before a selection's first phrase."""
    if span and span[0]<=sample<=span[1]:
        a,b = span
        # The stopped playhead is on the exclusive end. Never display a
        # phrase starting there, or a previous phrase outside the excerpt.
        sample = min(sample,b-1)
        for i,cue in enumerate(info["cues"]):
            start,end = cue["sampleRange"]
            if end>a:
                if sample<start<b:
                    return i
                break
    return max([i for i,c in enumerate(info["cues"]) if c["sampleRange"][0]<=sample] or [0])


def _word_times(cue, extra_trim):
    score = cue.get("score") or {}
    frames = score.get("frames")
    phones = cue["modelInput"]
    words = list(re.finditer(r"\S+",cue["roman"]))
    parts = list(re.finditer(r"\S+",phones))
    if len(words)!=len(parts) or not words:
        return []
    # Model frames cover padding and punctuation too. The middle of each
    # inter-word space is a navigation estimate, not a verified alignment.
    a,b = cue["sampleRange"]
    edges = [a]
    if "wordOffsets" in score:
        # The cue combines two performances. Keep its original word slots.
        edges.extend(a+offset-round(extra_trim*RATE/1000) for offset in score["wordOffsets"])
        if len(edges)!=len(words):
            return []
    else:
        if not frames or len(frames)!=len(phones)+2:
            return []
        pos = a-score["trimSamples"]-round((score.get("trimStartMs",0)+extra_trim)*RATE/1000)
        times = []
        for frame in frames:
            pos += frame*(RATE//40)
            times.append(pos)
        for left,right in zip(parts,parts[1:]):
            edges.append((times[left.end()]+times[right.start()])//2)
    edges.append(b)
    if any(x>=y for x,y in zip(edges,edges[1:])):
        return []
    return [dict(word=m[0].strip("“”,.;:!?…"),sampleRange=[edges[j],edges[j+1]],
                 modelInput=parts[j][0],estimated=True) for j,m in enumerate(words)]


@lru_cache(maxsize=1)
def study_timing():
    return json.loads((HERE/"Listening"/"study-timing.json").read_bytes())


def guides(info, store, pcm):
    """Walk past inherited scores so an earlier trim isn't lost on revision."""
    rows = []
    cache = {}
    for i,cue in enumerate(info["cues"]):
        if "intonation" in cue:
            # Keep the exact joins shown while directing this performance.
            a = cue["sampleRange"][0]
            rows.extend(dict(cue=i,word=w["word"],sampleRange=[a+n for n in w["offsets"]],
                             modelInput=token,estimated=True)
                        for w,token in zip(cue["intonation"]["slots"],cue["modelInput"].split()))
            continue
        item = info
        trim = 0
        for _ in range(64):
            change = item.get("change")
            if change and change["cue"]==i:
                patch = change.get("patch") or {}
                if patch.get("duration",1)!=1:
                    break
                trim += patch.get("trimStartMs",0)
                if change.get("score") is not None:
                    rows.extend(dict(cue=i,**r) for r in _word_times(cue,trim))
                    break
            if not item.get("parent"):
                trim += sum(r["patch"].get("trimStartMs",0) for r in item.get("repairs",[])
                            if r["cue"]==i)
                legacy = study_timing().get(item.get("audioSha256"))
                if legacy and not cue.get("score"):
                    cue = dict(cue,score=dict(wordOffsets=legacy[i]))
                rows.extend(dict(cue=i,**r) for r in _word_times(cue,trim))
                break
            key = item["parent"]
            if key not in cache:
                cache[key] = store.manifest(key)
            parent = cache[key]
            if parent["audioSha256"]!=item["parentAudioSha256"]:
                break
            item = parent
    # A modeled gap can start well into the first consonant. Prefer a nearby
    # low-energy interval if one exists. Keep the estimate and the PCM distinct.
    for left,right in zip(rows,rows[1:]):
        if left["cue"]!=right["cue"]:
            continue
        cue = info["cues"][left["cue"]]
        if "intonation" in cue or "wordOffsets" in (cue.get("score") or {}):
            continue
        a,mid = left["sampleRange"]
        b = right["sampleRange"][1]
        hop = RATE//1000
        margin = min(90,(mid-a)//(2*hop),(b-mid)//(2*hop))
        if margin<10:
            continue
        x = pcm[mid-margin*hop:mid+margin*hop].astype(float).reshape(-1,hop)
        rms = np.sqrt(np.mean(x*x,axis=1))
        quiet = np.flatnonzero(rms<min(130,rms.max()*.06))
        runs = [r for r in np.split(quiet,np.where(np.diff(quiet)>1)[0]+1) if len(r)>=8]
        if runs:
            run = min(runs,key=lambda r:abs(float(r.mean())-margin))
            edge = mid+round((float(run.mean())+.5-margin)*hop)
            left["sampleRange"][1] = right["sampleRange"][0] = edge
    return rows


def selection_info(info, pcm, span, words):
    start,end = checked_span(span,len(pcm))
    intersect = lambda pair: pair[0]<end and pair[1]>start
    return dict(sampleRange=[start,end],rateHz=RATE,samples=end-start,
                startMs=round(start*1000/RATE,6),endMs=round(end*1000/RATE,6),
                durationMs=round((end-start)*1000/RATE,6),
                pcmSha256=sha256(pcm[start:end].tobytes()).hexdigest(),
                cues=[i for i,c in enumerate(info["cues"]) if intersect(c["sampleRange"])],
                wordEstimates=[w for w in words if intersect(w["sampleRange"])])


def reference(info, span):
    a,b = span
    return (f'{info["title"]} [{info["take"]}]  {interval(span)}'
            f'  ·  samples [{a}, {b}) at {RATE} Hz  ·  SHA-256 {info["audioSha256"]}')
