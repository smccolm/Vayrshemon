"""Read-only checks of the prepared performances, including a paired pause measurement."""
from collections import Counter
from hashlib import sha256
import json

import numpy as np

from ..engine.composition import clitic_groups
from ..engine.sound import inspect_audio, unpack_wav
from ..native import require
from ..voice import RATE
from .catalog import BOOK, EDITION, PAIR, SCORE_EDITIONS
from .library import Library, fingerprint
from .performance import LANDMARKS
from .phrasing import READINGS
from .prepare import timing


def quiet(pcm, edge, threshold):
    """Longest consecutive run under the level in a 400 ms window, in samples."""
    part = pcm[max(0,edge-RATE//5):edge+RATE//5]
    active = np.flatnonzero(abs(part)>threshold)
    return int(np.diff(np.r_[-1,active,len(part)]).max()-1)


def records(lib):
    with lib.db() as db:
        return {i:(json.loads(t),w,r) for i,t,w,r in db.execute(
                "SELECT id,timing,wav,receipt FROM audio ORDER BY id")}


def recording(lib,i,entry,full):
    stamps,wav,receipt = entry
    raw = lib.path(i).read_bytes()
    payload = lib.path(i,"json").read_bytes()
    meta = json.loads(payload)
    require(sha256(raw).hexdigest()==wav==meta["audioSha256"] and sha256(payload).hexdigest()==receipt,
            f"Recording or receipt changed at {i}")
    require(meta["bookSha256"] in SCORE_EDITIONS and meta["recipe"]["book"]==BOOK and
            meta["recipe"]["expectedBook"]==meta["bookSha256"]==lib.plan(i)["bookSha256"],"Edition mismatch")
    pcm = unpack_wav(raw)
    require(len(pcm)==stamps["length"]+stamps["trim"]==meta["samples"],"Duration mismatch")
    if full:
        require(timing(meta,raw)==stamps and inspect_audio(pcm,meta["cues"])==meta["measurements"],
                f"Audio or timing check failed at {i}")
    return meta,pcm


def breaks(cues):
    """Unwritten stops inside one source passage in the original score."""
    offset = 0
    for c in cues[:-1]:
        offset += len(c["native"].split())
        if c["modelInput"].endswith(".") and not c["native"].rstrip("”»)").endswith("."):
            yield offset


def evaluate(lib, original, *, partial=False):
    rows = lib.scored_rows()
    ready,old = records(lib),records(original)
    if not partial:
        require(len(rows)==len(ready)==len(old)==1991, "Finish both performances before comparison")
    require(set(ready)<=set(old),"Missing original for comparison")
    chapters,providers = {},Counter()
    flags,fallback,quiet_pairs = [],[],[]
    titles = {}
    hash_stream = sha256()
    total = Counter()
    strip = str.maketrans("","","ˈˌ")
    for i,(stamps,wav,receipt) in ready.items():
        row = rows[i]
        key = row["key"]
        meta,pcm = recording(lib,i,ready[i],True)
        base,reference = recording(original,i,old[i],False)
        plan = lib.plan(i)
        require(meta["recipe"]["first"]==key==base["recipe"]["first"] and
                meta["voiceMix"]==base["voiceMix"] and meta["assets"]==base["assets"] and
                meta["pronunciation"]==base["pronunciation"],f"Source or voice changed at {i}")
        require(meta["phrasing"]==plan["phrasing"] and meta["phrasing"]["mode"]=="expressive"
                and meta["directions"]==plan["directions"],f"Score mismatch at {i}")
        providers[meta["renderDevice"]] += 1
        timeline = stamps["ranges"]
        require(len(timeline)==len(row["words"]),"Word count changed")
        if stamps["fallback"]:
            fallback.append([i,stamps["fallback"]])
        if row["kind"]=="heading":
            titles[row["chapter"]] = meta["cues"][0]["roman"]
        source = row.get("reading",row["native"])
        before,after = [],[]
        for c in base["cues"]:
            p = c["modelInput"]
            if p.endswith(".") and not c["native"].rstrip("”»)").endswith("."):
                p = p[:-1]
            before.extend(p.translate(strip).split())
        for j,(c,expected) in enumerate(zip(meta["cues"],plan["cues"],strict=True)):
            a,b = c["scalarRange"]
            require(c["unit"]==key and source[a:b]==c["native"] and
                    c["modelInput"]==expected["modelInput"] and
                    len(c["score"]["frames"])==len(c["modelInput"])+2,
                    f"Alignment mismatch at {key}, cue {j}")
            groups = clitic_groups(c["native"],c["modelInput"])
            require(groups==c["cliticGroups"] and all(g["pauseMs"]==0 for g in groups),
                    f"Clitic changed at {key}, cue {j}")
            total["clitics"] += len(groups)
            after.extend(c["modelInput"].translate(strip).split())
            for flag in meta["measurements"][j]["flags"]:
                flags.append(dict(passage=i,cue=j,**flag))
        require(before==after and len(after)==len(timeline), f"Phone sequence changed at {i}")
        total.update(passages=1,words=len(timeline),cues=len(meta["cues"]),
                     originalCues=len(base["cues"]),samples=stamps["length"],
                     originalSamples=old[i][0]["length"],individual=int(key in READINGS or key in LANDMARKS),
                     lightWords=len(meta["phrasing"]["light"]),explicitReadings=int("reading" in row))
        ch = chapters.setdefault(row["chapter"],dict(firstPassage=i,passages=0,samples=0,words=0))
        ch["samples"] += stamps["length"]
        ch["words"] += len(timeline)
        ch["passages"] += 1
        hash_stream.update(pcm[stamps["trim"]:].tobytes())
        levels = [.006*np.max(abs(x)) for x in (reference,pcm)]
        for w in breaks(base["cues"]):
            durations = []
            for samples,clock,level in zip((reference,pcm),(old[i][0],stamps),levels,strict=True):
                where = clock["trim"]+sum([clock["ranges"][w-1][1],clock["ranges"][w][0]])//2
                durations.append(quiet(samples,where,level))
            quiet_pairs.append((i,w,*durations))
    def distribution(samples):
        values = np.array(samples)*1000/RATE
        return dict(medianMs=round(float(np.median(values)),2),
                    p90Ms=round(float(np.percentile(values,90)),2),
                    atLeast150ms=int((values>=150).sum()))
    pauses = {}
    if quiet_pairs:
        pauses = dict(count=len(quiet_pairs),
            metric="Longest run below 0.6% of the passage peak within 200 ms of each side of the estimated word boundary",
            original=distribution([x[2] for x in quiet_pairs]),
            expressive=distribution([x[3] for x in quiet_pairs]),
            shorter=sum(a>b for _,_,a,b in quiet_pairs))
    if not partial:
        require(len(titles)==len(chapters)==12 and total["words"]==68360 and
                total["clitics"]==17300 and total["explicitReadings"]==24,
                "Incomplete edition coverage")
    for name,ch in chapters.items():
        ch.update(title=titles.get(name),seconds=round(ch["samples"]/RATE,3))
    return dict(book=BOOK,bookSha256=lib.plan(0)["bookSha256"],writtenBookSha256=EDITION,
                companionSha256=PAIR,revision=lib.meta("revision"),
                originalRevision=original.meta("revision"),rateHz=RATE,
                pcmSha256=hash_stream.hexdigest(),audioIndexSha256=fingerprint(ready),
                seconds=round(total["samples"]/RATE,3),total=total,devices=providers,
                chapters=chapters,internalUnwrittenStops=pauses,
                fallback=fallback,possibleDetachedOnsets=len(flags)),flags


if __name__=="__main__":
    print(json.dumps(evaluate(Library(),Library(original=True))[0],indent=2,ensure_ascii=False))
