"""Resolve one recorded occurrence to a complete progressive manuscript block."""
from functools import lru_cache
import json
import re

from ..native import BREAK, digest, require
from ..voice import HERE
from .composition import roman


def snapshot(book, keys):
    """The first two frames share exactly the same slots, verified during import."""
    result = {}
    for key in dict.fromkeys(keys):
        unit = book.units[key]
        require(unit.gloss is not None and unit.source is not None, "Missing progressive text")
        result[key] = dict(bookSha256=book.sha256, unit=key, page=unit.spans[0].page,
                           native=unit.text, gloss=unit.gloss, source=unit.source)
    return result


def pair(info, letter, book):
    """Accept an exact sequence only. Use neighbours to distinguish repeated lines."""
    require(letter.layout=="letter" and book.layout=="parallel",
            "Choose a Letter manuscript and its four-column companion")
    keys = list(dict.fromkeys(c["unit"] for c in info["cues"]))
    body = [u for u in letter.units.values() if not u.key.startswith(("nav/","aid/"))]
    start = next(i for i,u in enumerate(body) if u.key==keys[0])
    other = list(book.units.values())
    texts = [letter.units[k].text for k in keys]
    matches = [i for i,u in enumerate(other) if u.text==texts[0] and
               [v.text for v in other[i:i+len(keys)]]==texts]
    require(matches, "No exact progressive match. Open the four-column edition directly.")
    for distance in range(1,5):
        if len(matches)==1:
            break
        for offset in (-distance,len(keys)-1+distance):
            if 0<=start+offset<len(body):
                matches = [i for i in matches if 0<=i+offset<len(other)
                           and other[i+offset].text==body[start+offset].text]
    require(len(matches)==1, "Ambiguous progressive passage. Open the four-column edition directly.")
    paired = snapshot(book,[u.key for u in other[matches[0]:matches[0]+len(keys)]])
    info["progressive"] = dict(zip(keys,paired.values(),strict=True))


@lru_cache(maxsize=1)
def studies():
    return json.loads((HERE/"Listening"/"columns.json").read_bytes())


MULTIWORD = HERE/"engine"/"multiword-glosses.json"


@lru_cache(maxsize=2)
def multiword_forms(inventory=MULTIWORD):
    """Exact written sequences witnessed for each construction gloss."""
    return {label: [form.split() for form in forms]
            for label,forms in json.loads(inventory.read_bytes()).items()}


def gloss_key(text):
    return text.rstrip(".,;:!?").casefold()


def expand_slots(tokens,slots,inventory=MULTIWORD):
    """Repeat the span of a verified multiword form, never guess by position."""
    if len(tokens)==len(slots):
        return slots
    if not slots or len(tokens)<len(slots):
        return []
    forms = multiword_forms(inventory)
    written = [token[0] for token in tokens]
    result = []
    for slot in slots:
        start = len(result)
        matches = [len(form) for form in forms.get(gloss_key(slot[0]),())
                   if start+len(form)<=len(written)
                   and written[start:start+len(form)-1]==form[:-1]
                   and written[start+len(form)-1].rstrip(".,;:!?")==form[-1]]
        if len(matches)>1:
            return []
        result.extend([slot]*(matches[0] if matches else 1))
    return result if len(result)==len(tokens) else []


def gloss_slots(native,gloss,*,inventory=MULTIWORD):
    """Associate complete lines using dot-separated slots and attested word groups."""
    if not gloss or native.count(BREAK)!=gloss.count(BREAK):
        return {}
    result = {}
    n = g = 0
    for line,meaning in zip(native.split(BREAK),gloss.split(BREAK)):
        tokens = list(re.finditer(r"\S+",line))
        slots = list(re.finditer(r"[^·\s](?:[^·]*[^·\s])?",meaning))
        for token,slot in zip(tokens,expand_slots(tokens,slots,inventory)):
            result[n+token.start()] = [g+slot.start(),g+slot.end()]
        n += len(line)+1
        g += len(meaning)+1
    return result


def passage(info, index, words):
    cue = info["cues"][index]
    row = info.get("progressive",{}).get(cue["unit"])
    if row is None:
        row = studies().get(info["bookSha256"],{}).get(cue["unit"])
    if row is not None:
        text = row["native"]
        a,b = cue["scalarRange"]
        require(digest(text)==cue["unitSha256"] and text[a:b]==cue["native"],
                "Progressive text differs from the recorded occurrence")
        ref = {k:row[k] for k in ("bookSha256","unit","page")}
        gloss,source = row["gloss"],row["source"]
    else:
        # A Letter manuscript alone has only the native track.
        text = cue["native"]
        a,b = 0,len(text)
        gloss = source = ref = None
    timings = [w for w in words if w["cue"]==index]
    tokens = list(re.finditer(r"\S+",text[a:b]))
    estimates = []
    if len(timings)==len(tokens):
        slots = gloss_slots(text,gloss)
        for w,token in zip(timings,tokens):
            left,right = a+token.start(),a+token.end()
            estimates.append(dict(w,nativeRange=[left,right],glossRange=slots.get(left),
                                  transliterationRange=[len(roman(text[:left])),len(roman(text[:right]))]))
    gloss_range = None
    if gloss and text.count(BREAK)==gloss.count(BREAK) and text[a:b]!=text and BREAK not in text[a:b]:
        lines = gloss.split(BREAK)
        i = text.count(BREAK,0,a)
        start = sum(len(line)+1 for line in lines[:i])
        gloss_range = [start,start+len(lines[i])]
    return dict(cue=index,unit=cue["unit"],sampleRange=cue["sampleRange"],progressive=ref,
                native=text,transliteration=roman(text),gloss=gloss,source=source,
                glossRange=gloss_range,
                nativeRange=[a,b],transliterationRange=[len(roman(text[:a])),len(roman(text[:b]))],
                wordEstimates=estimates)
