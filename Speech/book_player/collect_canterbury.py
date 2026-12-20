"""Build the Canterbury display index from the reviewed editorial records.

Run locally with python -m Speech.book_player.collect_canterbury.
The player needs only the resulting indices. No score or recording is rewritten.
"""
from collections import Counter, defaultdict, deque
from itertools import groupby
from pathlib import Path
import gzip
import hashlib
import json
import re

import numpy as np
from scipy.optimize import linear_sum_assignment

from tools.chaucer_source import BOOK, LINES, WORD, WORK
from . import canterbury, english
from .gloss import PUNCTUATION

# The hand-checked offsets are tied to these exact editorial inputs.
INPUTS = {
    "ledger": "4d63826b956f68a477ae1abbde625451d5211453b0a14db7e2f65c572bb7bbd1",
    "token-review": "8a5d98ae51e522d0ca15247a1e1550ee4861b72be9ffa19310771afd102d8452",
    "used-vocabulary": "3339cf961e5eea08f833d670674941c28c7e97cf383f49e4c8c3c09df7b2ce9a",
}


def load(name):
    raw = (WORK / (name + ".json.gz")).read_bytes()
    if hashlib.sha256(raw).hexdigest() != INPUTS[name]:
        raise ValueError(f"Recheck the Canterbury links against the revised {name}")
    return json.loads(gzip.decompress(raw))


def reviewed_tokens(review):
    """The witness sometimes has several analyses for a single printed token."""
    for line, tokens in sorted(review):
        written = groupby(WORD.findall(LINES[line]))
        analysed = groupby(tokens, lambda t:t[0])
        for (word, copies), (form, notes) in zip(written, analysed, strict=True):
            count, notes = len(list(copies)), list(notes)
            if word != form or (count != 1 and count != len(notes)):
                raise ValueError(f"Unexpected source token at line {line}")
            if count == 1:
                yield notes
            else:
                for note in notes:
                    yield [note]


def key(part):
    return part.split(":")[0]


def analyses(unit):
    return [part.rstrip(",.:;?!") for part in unit["analysis"].split()]


def words_per_slot(unit, lexicon):
    counts = [0 if a == "—" else len(lexicon[key(a)]["form"].split()) for a in analyses(unit)]
    if len(counts) != len(unit["gloss"].split("·")) or sum(counts) != sum(
            not PUNCTUATION.fullmatch(w) for w in unit["text"].split()):
        raise ValueError("Unmatched construction groups in "+unit["id"])
    return counts


def witnesses(review):
    """Learn only attested spelling and lemma pairs from this edition."""
    evidence = defaultdict(Counter)
    for _, tokens in review:
        for surface,lemma,_,_,_,_,analysis,_ in tokens:
            for part in (analysis or "").split():
                if part not in ("more","most") or analysis==part:
                    evidence[key(part)].update((surface.casefold(),lemma))
    return evidence


def assign(unit, tokens, evidence):
    """Follow recorded analyses through reordering. For hand-written clauses
    use the witness lemmas and local sense evidence, allowing crossing links.
    """
    parts = analyses(unit)
    anchors = defaultdict(deque)
    for j, notes in enumerate(tokens):
        for note in notes:
            for part in (note[6] or "").split():
                anchors[part].append(j)
    links = {}
    for i, part in enumerate(parts):
        if anchors[part]:
            links[i] = anchors[part].popleft()
    remaining = [i for i, part in enumerate(parts) if part != "—" and i not in links]
    if not remaining:
        return links
    free = sorted(set(range(len(tokens))) - set(links.values()))
    scores = np.zeros((len(remaining),len(free)+len(remaining)))
    glosses = unit["gloss"].split("·")
    for a,i in enumerate(remaining):
        base = key(parts[i])
        roots = set(english.terms(glosses[i])) | {base}
        equivalents = {form for root in roots for form in english.EQUIVALENTS.get(root,"").split()}
        for b,j in enumerate(free):
            forms = {v for note in tokens[j] for v in (note[0].casefold(),note[1],note[5]) if v}
            strength = max((evidence[base][form] for form in forms),default=0)
            weight = 0
            if strength:
                weight = 78 + min(10,strength)
            if equivalents & forms:
                weight = max(weight,67)
            if roots & forms:
                weight = 95
            if base in forms:
                weight = 100
            if weight:
                scores[a,b] = weight - 5*abs((i+.5)/len(parts)-(j+.5)/len(tokens))
    left,right = linear_sum_assignment(scores,maximize=True)
    for a,b in zip(left.tolist(),right.tolist()):
        if scores[a,b] > 0:
            links[remaining[a]] = free[b]
    return links


def editorial_links():
    changes = {}
    for line in Path(__file__).with_name("canterbury-links.txt").read_text(encoding="utf8").splitlines():
        if not line or line.startswith("#"):
            continue
        number,*items = line.split()
        pairs = {int(a):int(b) for a,b in (item.split("=") for item in items)}
        if "CT"+number in changes or len(pairs)!=len(items):
            raise ValueError("Duplicate Canterbury link in "+number)
        changes["CT"+number] = pairs
    return changes


def passages():
    units = load("ledger")["units"]
    lexicon = load("used-vocabulary")
    review = load("token-review")
    evidence = witnesses(review)
    changes = editorial_links()
    stream = reviewed_tokens(review)
    previous_size = 0
    for unit in units:
        surface = WORD.findall(unit["source"])
        tokens = [next(stream) for _ in surface]
        if [notes[0][0] for notes in tokens] != surface:
            raise ValueError("Source and review differ in "+unit["id"])
        counts = words_per_slot(unit,lexicon)
        links = assign(unit,tokens,evidence)
        for slot,j in changes.pop(unit["id"],{}).items():
            if not (0<=slot<len(counts) and counts[slot] and -previous_size<=j<len(tokens)):
                raise ValueError("Invalid editorial link in "+unit["id"])
            links[slot] = j
        previous_size = len(tokens)
        yield unit, tokens, counts, links
    if changes or next(stream,None) is not None:
        raise ValueError("Unconsumed source review")


def build():
    with (BOOK / "The Canterbury Tales - Four-Column Progressive Edition.vay").open("rb") as stream:
        if hashlib.file_digest(stream,"sha256").hexdigest()!=canterbury.EDITION:
            raise ValueError("Check the new manuscript against its ledger before rebuilding the index")
    if WORD.pattern!=canterbury.TOKEN.pattern:
        raise ValueError("The two source tokenizers differ")
    records = []
    total = covered = 0
    for unit, tokens, counts, links in passages():
        indices = [links.get(i) for i in range(len(counts))]
        total += sum(counts)
        covered += sum(count for i,count in enumerate(counts) if i in links)
        digest = canterbury.signature(unit["text"],unit["gloss"],unit["source"])
        records.append([digest,indices,None if all(n==1 for n in counts) else counts])
    index = dict(edition=canterbury.EDITION,passages=records)
    raw = json.dumps(index,separators=(",",":")).encode("ascii")
    canterbury.INDEX.write_bytes(gzip.compress(raw,mtime=0))
    print(f"{len(records)} passages, {covered}/{total} words linked")


if __name__=="__main__":
    build()
