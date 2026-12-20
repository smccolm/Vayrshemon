"""Provisional chart readings with explicit source anchors. Never edit a manuscript."""
from dataclasses import asdict
from functools import lru_cache
import json
import re

import numpy as np
from scipy.signal import butter, sosfilt

from ..native import ROOT, digest, require
from ..pronunciation import JOINERS, SPOKEN_WORD, VOWELS, canonical_joins, vowel
from ..score import WORDS
from ..voice import PHRASE_LIMIT, RATE, checked, encode
from ..expression import CONNECTED, ExpressiveVoice, controls
from .sound import apply_gain_curve, pack, inspect_audio, trim

# Laboratory hypotheses in chart order. Keep distinct letter identities in the trace.
SOUNDS = ("ʤ","ʒ","k","ɑ",vowel(5),"ɑ̃","æ","h","hw","ɾ","ɛɾ","əɾ","b","ʦ","ʧ","d",
          "ɡ","p","t","θ","ð","v","z","ɛ",vowel(25),"f","l","m","n","ŋ","s","ʃ","ks",
          "i",vowel(35),"o",vowel(37),"ɔ","ɔɪ","ow","q","w","u",vowel(44),"ɨ","y","j")
CHART = json.loads((ROOT/"data/orthography/chart-transcription.json").read_bytes())
LETTERS = {chr(code): (row[0], SOUNDS[row[0]-1])
           for row in CHART["letters"] for code in row[1:3]}
_letter = "[" + re.escape("".join(LETTERS)) + "]"
WORD = re.compile(_letter + "+(?:[" + JOINERS + "]" + _letter + "+)*")
TOKENS = re.compile(WORD.pattern + "|.")
ROMAN = json.loads((ROOT/"data/language/archaic-kjv-285/orthography.json").read_bytes())["romanBySlot"]
ROMAN.update({"é":"u\u0307", "Ï":"⟦12⟧", "Î":"⟦12⟧"})
@lru_cache(maxsize=1)
def vocabulary():
    return json.loads(checked("tokenizer.json"))["model"]["vocab"]


PUNCT = {c:c for c in ",.!?:;…—"}
PUNCT.update({"-":"—", "–":"—", "’":"", "'":"", "“":"", "”":"", '"':"",
              "(": ",", ")": ",", "‘":"", "«":"", "»":""})


def roman(text):
    return "".join(ROMAN.get(c, c) for c in text).replace("\u2028", "\n")


def reading(text):
    text = canonical_joins(text)
    if text in WORDS:
        return WORDS[text], []
    if text[0].isspace():
        return " ", []
    if text in PUNCT:
        return PUNCT[text], []
    # Keep a host's own stress when ’mū attaches. Counting its ū as an
    # extra syllable shifted the accent into the middle of āel.
    # Compare chart ordinals, since native upper/lower slots are not Unicode case pairs.
    stem = text
    endings = 0
    while (len(stem)>3 and stem[-3]=="’" and LETTERS.get(stem[-2],(None,))[0]==28
           and LETTERS.get(stem[-1],(None,))[0]==44):
        stem = stem[:-3]
        endings += 1
    if endings:
        base, guessed = reading(stem)
        return base+("m"+vowel(44))*endings, guessed+[28]*endings
    parts, vowels, ordinals = [], [], []
    for ch in text:
        if ch in ("’", "'"):
            continue
        require(ch in LETTERS, f"Unscored sign U+{ord(ch):04X}. Supply a reviewed reading.")
        ordinal, sound = LETTERS[ch]
        ordinals.append(ordinal)
        if ordinal in (4,5,6,7,24,25,34,35,36,37,38,39,40,43,44,45,46):
            vowels.append(len(parts))
        parts.append(sound)
    if vowels:
        at = vowels[-2] if len(vowels) > 1 else vowels[0]
        ordinal = ordinals[at]
        parts[at] = vowel(ordinal,True) if ordinal in VOWELS else "ˈ" + parts[at]
    return "".join(parts), [i for i in ordinals if i not in VOWELS]


def clitic_groups(native, phones):
    """Map written groups to uninterrupted model words, including custom scores."""
    words = list(WORD.finditer(canonical_joins(native)))
    linked = [(i,m) for i,m in enumerate(words) if "’" in m[0]]
    if not linked:
        return []
    spoken = list(SPOKEN_WORD.finditer(phones))
    groups = []
    cursor = 0
    for i,m in linked:
        if len(words)==len(spoken):
            match = spoken[i]
        else:
            # A number or abbreviation outside the group can expand into several words.
            # Accept it if the joined pronunciation can still be identified in order.
            marks = str.maketrans("","","ˈˌ")
            target = reading(m[0])[0].translate(marks)
            match = next((w for w in spoken if w.start()>=cursor and w[0].translate(marks)==target),None)
        require(match is not None and "ʔ" not in match[0],
                f"Keep {roman(m[0])} together as one continuous word")
        cursor = match.end()
        groups.append(dict(roman=roman(m[0]), textRange=list(m.span()),
                           modelRange=list(match.span()), pauseMs=0))
    return groups


def anchor(unit, start, end, phones, intent, inferred=()):
    native = unit.text[start:end]
    return dict(unit=unit.key, unitSha256=digest(unit.text),
                cliticGroups=clitic_groups(native,phones),
                unitSpans=[asdict(s) for s in unit.spans], scalarRange=[start,end],
                native=native, roman=roman(native), modelInput=phones, intent=intent,
                inferredLetters=sorted(set(inferred)))


def segment(unit):
    # Keep line boundaries and punctuation. Guess neither numbers nor foreign symbols.
    result = []
    for line in re.finditer(r"[^\u2028\r\n]+", unit.text):
        if not line[0].strip():
            continue
        current, start, end, guessed = "", None, None, []
        def emit():
            phones = current.strip()
            require(phones and any(c.isalpha() for c in phones), "No pronounceable words in line")
            if phones[-1] not in ".!?…;:,":
                phones += "."
            encode(phones, vocabulary())
            result.append(anchor(unit, start, end, phones, "Provisional reading", guessed))
        for word in re.finditer(r"\S+", line[0]):
            block, symbols = "", []
            for token in TOKENS.findall(word[0]):
                try:
                    fragment, ids = reading(token)
                except ValueError as exc:
                    raise ValueError(f"{unit.key} at scalar {line.start()+word.start()} · {exc}") from exc
                block += fragment
                symbols.extend(ids)
                if token in {"A", "a"} and "hÙ" in line[0]:
                    block += ","
            if current and len(current)+len(block)+2 > 122:
                emit()
                start, current, guessed = None, "", []
            if start is None:
                start = line.start()+word.start()
            current = (current+" "+block).strip()
            end = line.start()+word.end()
            guessed.extend(symbols)
        if current:
            emit()
    require(result, "Empty unit")
    return result


def select(book, first, count, readings=None):
    require(type(count) is int and 1 <= count <= 12, "Select 1 to 12 units")
    keys = list(book.units)
    require(first in book.units, "Unknown native unit")
    i = keys.index(first)
    keys = keys[i:i+count]
    require(len(keys)==count, "Selection extends beyond book")
    readings = readings or {}
    require(set(readings) <= set(keys), "Reading outside selection")
    cues = []
    for key in keys:
        unit = book.units[key]
        require(not key.startswith(("nav/", "aid/")), "Select body text")
        require(len(unit.text) <= 4000, "Unit too long for this preview")
        if key in readings:
            require(len(unit.text)<=280, "Select a shorter unit for an explicit reading")
            encode(readings[key], vocabulary())
            cues.append(anchor(unit,0,len(unit.text),readings[key],"Agent-supplied reading"))
        else:
            cues.extend(segment(unit))
    require(len(cues) <= 24 and sum(len(c["modelInput"]) for c in cues) <= 1200,
            "Choose a shorter range for one audition")
    return cues


@lru_cache(maxsize=1)
def voice():
    return ExpressiveVoice()


def synthesize(phones, speed=.79, knots=None, stop_timing=CONNECTED, *, phrased=False, legato=False,
               carry_in=False, carry_out=False):
    require(type(speed) in (float, int) and .65 <= speed <= 1.05, "Speed outside preview limits")
    require(isinstance(phones,str) and any(c.isalpha() for c in phones), "Missing speech")
    encode(phones, vocabulary(), phrased=phrased)
    if knots is None:
        curve = np.tile([1,0,0], (len(phones)+2,1))
    else:
        require(2 <= len(knots) <= (PHRASE_LIMIT if phrased else 128)
                and all(len(k)==4 and type(k[0]) is int for k in knots),
                "Expected one-based position, semitones, energy, duration")
        curve = controls(len(phones), knots, phrased=phrased)
    trace = dict(speed=speed,knots=knots)
    raw, frames = voice().perform(phones,speed,curve,timing=stop_timing,trace=trace,
                                  phrased=phrased,legato=legato)
    x = sosfilt(butter(2,65,btype="highpass",fs=RATE,output="sos"),raw)
    active = np.flatnonzero(abs(x) > .006*np.max(abs(x)))
    require(len(active)>0,"Empty response")
    # At an unmarked seam keep the active consonant and shorten only padding.
    start = max(0,int(active[0])-(440 if carry_in else 1100))
    x = x[start:int(active[-1])+(735 if carry_out else 2450)].copy()
    require(len(x)>RATE//10,"Unexpectedly short speech")
    x[:144] *= np.linspace(0,1,144)
    fade = 320 if carry_out else 720
    x[-fade:] *= np.linspace(1,0,fade)
    trace.update(frames=frames.tolist(),trimSamples=start)
    return x, trace


def return_direction(phones, previous, index, count):
    """A provisional performance based on distance, repetition and punctuation."""
    if not previous:
        return {}
    # The first word is already known. A quick repeat presses the opening
    # again. After intervening material, hear the last stress in a new light.
    adjacent = previous[-1]==index-1
    final = index==count-1
    depth = 1-1/len(previous)
    question = phones.rstrip().endswith("?")
    stress = [i+1 for i,c in enumerate(phones) if c=="ˈ"]
    if adjacent and final and len(previous)>1 and not question:
        peak = stress[-1] if stress else round(.70*len(phones))
        reason = "After repeated calls, slow down and let the last one settle instead of pressing harder."
        start,accent = -1.3,-.25
        speed,gain = .74,-2.
    elif adjacent:
        peak = stress[0] if stress else round(.28*len(phones))
        reason = "Press the opening again while the previous call is still in the listener’s ear."
        start,accent = 1.4+depth,3.1+depth
        speed,gain = .84+.035*depth,.7+.6*depth
    else:
        peak = stress[-1] if stress else round(.70*len(phones))
        reason = "After the intervening thought, ease the familiar opening and bring out the last stress."
        start,accent = -1.9-depth,2.8+.8*depth
        speed,gain = .745-.035*depth,-1.4-.6*depth
    finish = 2.3 if question else (-2.1 if final else -.65)
    n = len(phones)
    points = [[1,start,0,1]]
    if n>2:
        points.append([max(2,min(n-1,peak)),accent,.1,1.09])
    if n>1:
        points.append([n,finish,-.1,1.08 if final else 1])
    return dict(knots=points if n>1 else None,speed=round(speed,4),gainDb=round(gain,3),
                gapMs=610 if final else 420 if adjacent else 520,intent=reason)


def compose(cues, directions, stop_timing=CONNECTED, *, phrased=False):
    changes = {d["cue"]:d for d in directions}
    require(len(changes)==len(directions) and all(0 <= i < len(cues) for i in changes),
            "Duplicate or unknown cue")
    require(sum(len(changes.get(i,{}).get("phones",c["modelInput"])) for i,c in enumerate(cues))<=1200,
            "Choose a shorter score for one audition")
    chunks = [np.zeros(RATE//5)]
    seen, cursor = {}, len(chunks[0])
    for i,cue in enumerate(cues):
        request = changes.get(i,{})
        text = cue["native"]
        previous = seen.setdefault(text,[])
        phones = request.get("phones",cue["modelInput"])
        cue["cliticGroups"] = clitic_groups(text,phones)
        defaults = return_direction(phones,previous,i,len(cues)) if "knots" not in request else {}
        previous.append(i)
        direction = defaults | request
        x, directions_used = synthesize(phones,direction.get("speed",.79),direction.get("knots"),
                                        request.get("stopTiming",stop_timing),phrased=phrased,
                                        legato=request.get("legato",False),
                                        carry_in=request.get("carryIn",False),
                                        carry_out=request.get("carryOut",False))
        if request.get("trimStartMs"):
            x = trim(x,request["trimStartMs"])
        if "gainCurve" in request:
            x = apply_gain_curve(x,request["gainCurve"])
            directions_used["gainCurve"] = request["gainCurve"]
        x *= 10**(direction.get("gainDb",0)/20)
        gap = direction.get("gapMs",350)
        directions_used.update(gainDb=direction.get("gainDb",0),
                               gapMs=gap,trimStartMs=request.get("trimStartMs",0))
        cue.update(modelInput=phones, intent=direction.get("intent",cue["intent"]),
                   score=directions_used, sampleRange=[cursor,cursor+len(x)],
                   origin="directed" if request else "provisional")
        chunks.extend([x,np.zeros(round(gap*RATE/1000))])
        cursor += len(x)+len(chunks[-1])
        require(cursor <= RATE*300, "Preview exceeds five minutes")
    master = np.concatenate(chunks)
    scale = 27000/np.max(abs(master))
    pcm = np.rint(master*scale).astype("<i2")
    inspect_audio(pcm,cues)
    return pack(pcm), float(scale)
