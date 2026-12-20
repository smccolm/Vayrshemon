"""Opt-in phrase scores. Every position is a word in one pinned native unit."""
from dataclasses import dataclass
import re

import numpy as np
from scipy.interpolate import PchipInterpolator

from ..native import require
from ..voice import PHRASE_LIMIT, encode
from . import composition as music


MODES = ("joined", "rhythm", "expressive")
FINAL = frozenset(".?!…")
PAUSE = ".?!…,:;—"


@dataclass(frozen=True)
class Word:
    start: int
    end: int
    phones: str
    inferred: tuple
    light: bool

    @property
    def mark(self):
        return self.phones[-1] if self.phones[-1] in PAUSE else ""


def _words(unit, light, *, continuous=False):
    words = []
    for index, token in enumerate(re.finditer(r"\S+", unit.text)):
        parts, guessed = [], []
        for symbol in music.TOKENS.findall(token[0]):
            try:
                phones, ids = music.reading(symbol)
            except ValueError as error:
                raise ValueError(f"{unit.key} at scalar {token.start()} · {error}") from error
            parts.append(phones)
            guessed.extend(ids)
        phones = "".join(parts)
        require(any(c.isalpha() for c in phones), "Choose a passage of spoken words")
        # Never change vowel quality, length marks, boundaries or a clitic's host stress.
        weak = index in light and not any(c in token[0] for c in "’'")
        if weak:
            phones = phones.replace("ˈ", "" if len(phones.rstrip(PAUSE))<=5 else "ˌ")
        if continuous and phones.rstrip(PAUSE)=="i":
            # The model can render the single vowel as silence, particularly
            # before punctuation. Give it an onset but keep the light duration.
            phones = "ˈ"+phones
        encode(phones, music.vocabulary(), phrased=True)
        words.append(Word(token.start(), token.end(), phones, tuple(guessed), weak))
    return words


def _cuts(words, breaths=()):
    """Minimize unmarked seams across a sentence without stranding a short tail."""
    n = len(words)
    cost = [float("inf")] * n + [0]
    end = [None] * n
    for i in reversed(range(n)):
        size = -1
        for j in range(i+1,n+1):
            last = words[j-1]
            size += 1 + len(last.phones)
            if size > PHRASE_LIMIT:
                break
            penalty = 0 if j==n or last.mark in FINAL else (
                2 if last.mark in (";",":","—") else 5 if last.mark else 42 if last.light else 28)
            total = cost[j] + 12 + penalty + max(0,62-size)**2/150 + (size/160)**2
            if total < cost[i]:
                cost[i], end[i] = total,j
            if last.mark in FINAL or j in breaths:
                break
    i = 0
    while i < n:
        require(end[i] is not None, "Word exceeds phrase budget")
        yield i,end[i]
        i = end[i]


def _cadence(words):
    """A provisional arc per clause for passages without a director's score."""
    points = {}
    strong = []
    for i,w in enumerate(words):
        if not w.light:
            strong.append(i)
        if not w.mark and i+1<len(words):
            continue
        if len(strong)>1:
            points[strong[0]] = (.65,.025,1.02)
        if len(strong)>3:
            points[strong[len(strong)//2]] = (1.35,.09,1.09)
        if strong:
            pitch = 1.8 if w.mark=="?" else -1.25 if w.mark in FINAL else .8
            points[strong[-1]] = (pitch,-.045 if pitch<0 else .04,1.12)
        strong.clear()
    return points


def _shape(words, start, accents, expressive, begins):
    """One smooth pitch and energy line through nuclei, with separate articulation timing."""
    phones = " ".join(w.phones for w in words)
    n = len(phones)
    duration = np.ones(n)
    if expressive and not accents:
        accents = {start+j:point for j,point in _cadence(words).items()}
    line = {0:(.35 if begins else -.65, -.04)}
    cursor = 0
    for j,w in enumerate(words):
        body = w.phones.rstrip(PAUSE)
        tail = cursor+len(body)
        end = cursor+len(w.phones)
        stress = body.find("ˈ")
        center = cursor+(min(len(body)-1,stress+1) if stress>=0 else len(body)//2)
        # A long stressed syllable can keep its consonants clear while the
        # vowel carries the beat. A connector borrows time from neither neighbour.
        duration[cursor:tail] = .81 if w.light else .96
        if w.mark:
            duration[tail-1:end] = .77 if w.mark=="," else .94
        elif w.light:
            duration[tail-1] = .73
        if end<n:
            duration[end] = .78 if w.mark else .62 if w.light or words[j+1].light else .76
        pitch,energy,hold = accents.get(start+j,(
            (-.6,-.08,.82) if w.light else (.1,0,1.0)))
        if expressive:
            line[center] = (pitch,energy)
        else:
            hold = .84 if w.light else 1
        if center<tail-1 or not w.mark:
            duration[center] = hold
        if hold>1 and stress>=0 and center>cursor:
            duration[center-1] = round(hold**.7,2)
        if center+1 < tail-1 and body[center+1-cursor] in "ːɪʊ̃":
            duration[center+1] = hold
        cursor = end+1
    mark = words[-1].mark
    line.setdefault(n-1,(1.7 if mark=="?" else -1.9 if mark in FINAL else -.2, -.12))
    if n<2:
        return None
    if expressive:
        x = sorted(line)
        melody = PchipInterpolator(x,[line[k] for k in x],axis=0)(np.arange(n))
    else:
        melody = np.zeros((n,2))
    return [[j+1,round(float(p),4),round(float(e),4),round(float(d),4)]
            for j,((p,e),d) in enumerate(zip(melody,duration))]


def score(unit, spec):
    mode = spec["mode"]
    light = set(spec.get("light",[]))
    accents = {a["word"]:(a["pitch"],a["energy"],a["hold"]) for a in spec.get("accents",[])}
    require(mode in MODES and len(unit.text)<=4000, "Invalid mode or long unit")
    require((mode!="joined" or not light) and (mode=="expressive" or not accents),
            "Light words require rhythm or expression. Accents require expression.")
    require(len(accents)==len(spec.get("accents",[])) and light.isdisjoint(accents),
            "Give each word one role")
    words = _words(unit, light if mode!="joined" else set(),continuous=spec.get("continuous",False))
    require(words and all(0<=i<len(words) for i in light|accents.keys()), "Unknown word")
    cues,directions = [],[]
    breaths = spec.get("breaths",())
    require(all(0<k<len(words) and words[k-1].mark in (",",";",":","—") for k in breaths),
            "A breath must follow a written clause boundary")
    for i,j in _cuts(words,breaths):
        section = words[i:j]
        phones = " ".join(w.phones for w in section)
        mark = section[-1].mark
        terminal = mark in FINAL
        starts = spec.get("starts",True) if not i else words[i-1].mark in FINAL
        speed = (.82 if terminal else .85) if spec.get("verse") else (.86 if terminal else .89)
        speed = spec.get("speed",speed)
        gap = 465 if terminal else 225 if mark in (";",":") else 110 if mark else 0
        if mode=="joined":
            peak = phones.find("ˈ")+1 or len(phones)//3
            knots = [[1,.65 if starts else -.25,0,1],
                     [min(len(phones)-1,max(2,peak)),1.15,.06,1.04],
                     [len(phones),1.9 if mark=="?" else -1.85 if terminal else .45,
                      -.06,1.07 if terminal else 1]] if len(phones)>2 else None
            intent = "Carry the written phrase across the old recording boundaries."
        else:
            knots = _shape(section,i,accents,mode=="expressive",starts)
            intent = ("Keep connecting words light and let stressed vowels carry the beat."
                      if mode=="rhythm" else spec.get("intent","Follow the phrase through its final accent."))
        cue = music.anchor(unit,section[0].start,section[-1].end,phones,intent,
                           [v for w in section for v in w.inferred])
        directions.append(dict(cue=len(cues),speed=speed,knots=knots,legato=mode!="joined",
                               gapMs=gap,intent=intent))
        if spec.get("heading"):
            directions[-1]["gapMs"] = 760
        elif spec.get("continuous"):
            directions[-1].update(carryIn=not words[i-1].mark if i else not starts,
                                  carryOut=not mark)
        cues.append(cue)
    require(len(cues)<=24 and sum(len(c["modelInput"]) for c in cues)<=1200,
            "Choose a shorter passage")
    return cues,directions
