"""Checkpoint one exact, verified Speech Engine export at a time."""
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import shutil

from PySide6.QtCore import QLockFile

from ..engine.api import Engine, FILES, MIX, REVISION, decisions
from ..engine.ranges import guides
from ..engine.sound import unpack_wav
from ..native import require
from ..voice import enable_cuda
from .catalog import SCORE_EDITIONS
from .library import MILTON, dump


def timing(info, raw):
    pcm = unpack_wav(raw)
    estimates = guides(info,None,pcm)
    ranges, fallback = [], []
    # The engine exports an audition lead-in. It isn't a second pause
    # between passages. Keep every scored gap, including chapter releases.
    trim = info["cues"][0]["sampleRange"][0]
    for i,cue in enumerate(info["cues"]):
        words = cue["native"].split()
        slots = [w["sampleRange"] for w in estimates if w["cue"]==i]
        if len(slots)!=len(words):
            fallback.append(i)
            a,b = cue["sampleRange"]
            weights = [len(w) for w in words]
            edges = [a+round((b-a)*sum(weights[:j])/sum(weights)) for j in range(len(words)+1)]
            slots = list(zip(edges,edges[1:]))
        ranges.extend([[a-trim,b-trim] for a,b in slots])
    require(all(0<=a<b<=len(pcm)-trim for a,b in ranges) and
            all(l[1]<=r[0] for l,r in zip(ranges,ranges[1:])), "Invalid word timing")
    if "writtenWidths" in info:
        combined = []
        at = 0
        for width in info["writtenWidths"]:
            require(width>0 and at+width<=len(ranges),"Invalid expanded word timing")
            combined.append([ranges[at][0],ranges[at+width-1][1]])
            at += width
        require(at==len(ranges),"Incomplete written word timing")
        ranges = combined
    return dict(length=len(pcm)-trim, trim=trim, ranges=ranges, fallback=fallback)


def produce(plan, target, cuda=False, expected=None):
    require(plan["bookSha256"] in (SCORE_EDITIONS if expected is None else {expected}) and
            plan["bookSha256"]==plan["recipe"]["expectedBook"], "Edition changed")
    require(plan["revision"]==REVISION and dump(plan["assets"])==dump(FILES)
            and dump(plan["voiceMix"])==dump(MIX) and dump(plan["pronunciation"])==dump(decisions()),
            "Voice or pronunciation changed. Keep this performance and prepare a new revision.")
    with TemporaryDirectory(dir=target.parent) as temp:
        engine = Engine(temp)
        if cuda:
            enable_cuda()
        info = dict(plan,renderDevice="cuda-fp32" if cuda else "cpu")
        take = engine.render_plan(info,plan.get("directions",plan["recipe"]["directions"]))
        ref = dict(take=take["take"])
        verified = engine.call("verify",ref)
        paths = engine.call("export",ref)
        wav, receipt = Path(paths["wav"]), Path(paths["json"])
        raw, payload = wav.read_bytes(), receipt.read_bytes()
        info = json.loads(payload)
        key = sha256(raw).hexdigest()
        require(key==verified["audioSha256"]==info["audioSha256"], "Recording changed during export")
        stamps = timing(info,raw)
        if plan.get("phrasing",{}).get("continuous"):
            require(not stamps["fallback"], "Review the final word or onset and rephrase this cue")
        os.replace(wav,target)
        os.replace(receipt,target.with_suffix(".json"))
        return stamps,key,sha256(payload).hexdigest()


def lock_for(lib):
    lock = QLockFile(str(lib.folder/"prepare.lock"))
    lock.setStaleLockTime(0)
    return lock


def running(lib):
    lock = lock_for(lib)
    if not lock.tryLock(0):
        return True
    lock.unlock()
    return False


def ordered(rows, chapter):
    starts = [i for i,r in enumerate(rows) if not i or r["chapter"]!=rows[i-1]["chapter"]]
    require(type(chapter) is int and 1<=chapter<=len(starts),"Choose a chapter in this audiobook")
    start = starts[chapter-1]
    return list(range(start,len(rows))) + list(range(start))


def openings(rows):
    """A whole argument and the first complete sentence of verse per book."""
    selected = set()
    for i,row in enumerate(rows):
        if not i or row["chapter"]!=rows[i-1]["chapter"]:
            collecting = True
        if collecting:
            selected.add(i)
            if row["kind"]=="verse" and any(w["terminal"] for w in row["words"]):
                collecting = False
    return selected


def prepare(lib, chapter=1, workers=3, limit=None, index_only=False, openings_only=False,
            *, cuda=False, directed_only=False):
    require(1<=workers<=4,"Use one to four workers")
    lock = lock_for(lib)
    require(lock.tryLock(0),"Preparation already running")
    try:
        lib.set("pause",False)
        lib.set("priority",chapter)
        lib.set("job","Checking editions")
        lib.index()
        if index_only:
            lib.set("job","Indexed")
            return
        rows = lib.rows()
        require(lib.book==MILTON or not (openings_only or directed_only),"This option is for Paradise Lost")
        selected = openings(rows) if openings_only else set(range(len(rows)))
        selected.difference_update(lib.meta("blocked",[]))
        if directed_only:
            from .phrasing import READINGS
            selected &= {i for i,r in enumerate(rows) if r["key"] in READINGS}
        lib.set("job","Checking recordings")
        lib.verify()
        finished = set(lib.ready())
        attempts, pending = set(), {}
        start = time.monotonic()
        completed = samples = 0
        lib.set("estimate",None)
        with ProcessPoolExecutor(max_workers=workers) as pool:
            while True:
                if not lib.meta("pause"):
                    chapter = lib.meta("priority")
                    queue = [i for i in ordered(rows,chapter) if i in selected and i not in finished and i not in attempts]
                    while queue and len(pending)<workers and (limit is None or len(attempts)<limit):
                        require(shutil.disk_usage(lib.folder).free>512*1024**2,
                                "Less than 512 MB free. Make space and continue preparation.")
                        i = queue.pop(0)
                        expected = None if lib.book==MILTON else lib.book.id
                        pending[pool.submit(produce,lib.plan(i),lib.path(i),cuda,expected)] = i
                        attempts.add(i)
                if not pending:
                    break
                label = "Pausing" if lib.meta("pause") else "Preparing "+rows[min(pending.values())]["chapter"]
                if lib.meta("job")!=label:
                    lib.set("job",label)
                done,_ = wait(pending,timeout=.75,return_when=FIRST_COMPLETED)
                for future in done:
                    i = pending.pop(future)
                    try:
                        result = future.result()
                        require(len(result[0]["ranges"])==len(rows[i]["words"]), "Missing word timing")
                        lib.save(i,result)
                        finished.add(i)
                        completed += 1
                        samples += result[0]["length"]
                        if completed>=10:
                            remaining = (len(selected-finished))/completed
                            lib.set("estimate",dict(seconds=round((time.monotonic()-start)*remaining),
                                                    bytes=round(2*samples*remaining)))
                    except Exception as exc:
                        lib.fail(i,str(exc))
                        print(f"{i+1} · {exc}",flush=True)
                        if len(attempts - finished - set(pending.values()))>=5:
                            lib.set("pause",True)
                if done and len(finished)%10==0:
                    print(f"{len(finished)}/{len(rows)} · {time.monotonic()-start:.0f}s",flush=True)
        if len(rows)==len(finished):
            lib.inherit_places()
        lib.set("job","Ready" if len(rows)==len(finished) else "Paused")
    except Exception as exc:
        lib.set("job",f"Stopped · {exc}")
        raise
    finally:
        lock.unlock()
