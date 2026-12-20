"""Compare phrasing excerpts while preserving the recording archive and its IDs."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from ..engine.api import Engine
from ..engine.sound import pack, unpack_wav
from ..native import ROOT, require
from ..voice import RATE
from .catalog import BOOK, EDITION, SCORE_EDITIONS
from .library import HOME, Library, dump, fingerprint, remap_sample
from .phrasing import direction
from .prepare import lock_for, timing


EXCERPTS = (("Book IV · Eve", "Eve", (663,), 34),
            ("Book I · Argument", "Argument", (5,), 0),
            ("Book I · Invocation", "Invocation", (17,18,19,20,21), 0))
# Recording letters, chapter order and passage IDs are fixed in saved reports.
ARCHIVE_READINGS = ("A · Original", "B · Joined", "C · Rhythm", "D · Expression")
MODES = ("original","joined","rhythm","expressive")
CHOICES = {k:mode.title() for k,mode in enumerate(MODES) if mode!="original"}
DEFAULT = MODES.index("expressive")
CHAPTERS = tuple(f"{title} · {label}" for title,_,_,_ in EXCERPTS for label in ARCHIVE_READINGS)
PLAYABLE = frozenset(name for k,name in enumerate(CHAPTERS) if k%len(MODES) in CHOICES)
PREVIEW = HOME.parent/"phrasing-v1"
LISTEN = ROOT/"Speech/Listening/Connected"


def resume(timeline, index, sample):
    """An archived position follows the same word into the Expressive clip."""
    chapter = timeline.rows[index]["chapter"]
    if chapter in PLAYABLE:
        return index,sample
    section = CHAPTERS.index(chapter)//len(MODES)
    target = CHAPTERS[section*len(MODES)+DEFAULT]
    new = timeline.chapters[target]+index-timeline.chapters[chapter]
    return new,remap_sample(timeline.ready[index],timeline.ready[new],sample)


def _slice(row, stamps, start, pcm):
    """Keep the complete WAV. Adjust only the listening window and displayed text."""
    row = deepcopy(row)
    if start:
        require(row["key"]=="pl.03342.001" and row["words"][start]["sentence"],
                "Expected Eve's last sentence")
        row["words"] = row["words"][start:]
        row["source"] = row["source"][row["source"].index("With thee"):]
        for field in ("native","gloss"):
            key = field+"Range"
            offset = row["words"][0][key][0]
            row[field] = row[field][offset:]
            for word in row["words"]:
                word[key] = [k-offset for k in word[key]]
        offset = stamps["ranges"][start][0]
        stamps["trim"] += offset
        stamps["length"] -= offset
        stamps["ranges"] = [[a-offset,b-offset] for a,b in stamps["ranges"][start:]]
        at = stamps["trim"]
        require(np.max(np.abs(pcm[at:at+RATE//200].astype(float)))<300,
                "Check Eve's opening before cutting")
    return row


def _performance(engine, original, ready, row, index, mode):
    args = dict(book=BOOK,first=row["key"],expectedBook=EDITION)
    page = engine.call("page",dict(book=BOOK,page=row["words"][0]["page"]))
    require(page["bookSha256"]==EDITION, "Different Letter edition")
    base = original.plan(index)
    cues = engine.call("plan",args)["cues"]
    if base["bookSha256"]!=EDITION:
        # The revised Letter line breaks moved some printed spans. Still
        # require identical unit hashes, scalar ranges, readings and phones.
        require(base["bookSha256"] in SCORE_EDITIONS,"Unknown recording edition")
        cues = [dict(c,unitSpans=old["unitSpans"]) for c,old in zip(cues,base["cues"],strict=True)]
    require(not row.get("reading") and cues==base["cues"],
            "Choose a scored passage without spelling overrides")
    if mode=="original":
        raw = original.path(index).read_bytes()
        receipt = original.path(index,"json").read_bytes()
        expected = ready[index]["sha"]
        with original.db() as db:
            key, = db.execute("SELECT receipt FROM audio WHERE id=?",(index,)).fetchone()
        require(key==sha256(receipt).hexdigest(),"Original score changed")
        plan = base
    else:
        args["phrasing"] = direction(row,mode)
        plan = engine.call("plan",args)
        take = engine.call("render",args)
        ref = dict(take=take["take"])
        expected = engine.call("verify",ref)["audioSha256"]
        export = engine.call("export",ref)
        raw = Path(export["wav"]).read_bytes()
        receipt = Path(export["json"]).read_bytes()
    info = json.loads(receipt)
    require(sha256(raw).hexdigest()==info["audioSha256"]==expected
            and info["bookSha256"]==plan["bookSha256"] and info["bookSha256"] in SCORE_EDITIONS
            and info["assets"]==base["assets"]
            and info["voiceMix"]==base["voiceMix"] and info["pronunciation"]==base["pronunciation"]
            and all(c["unit"]==row["key"] for c in info["cues"]), "Take or source changed")
    stamps = timing(info,raw)
    require(len(row["words"])==len(stamps["ranges"]) and not stamps["fallback"],
            "Check word timing for "+row["key"])
    return raw,receipt,stamps,plan


def _write(path,data):
    if path.exists():
        require(path.read_bytes()==data,"Use a new audition folder for a different performance")
    else:
        with path.open("xb") as stream:
            stream.write(data)


def build(original, preview, listen=LISTEN):
    require(original.home.resolve()!=preview.home.resolve(),"Use a separate library for auditions")
    lock = lock_for(preview)
    require(lock.tryLock(0),"An audition is already being prepared")
    try:
        require(not preview.meta("revision"), "This audition has already been prepared")
        rows,ready = original.rows(),original.ready()
        listen.mkdir(parents=True,exist_ok=True)
        records,manifest = [],[]
        with TemporaryDirectory(dir=preview.folder) as folder:
            engine = Engine(folder)
            require(BOOK in engine.call("books",{"query":"Paradise Lost"})["books"],"Missing manuscript")
            for title,name,indices,start in EXCERPTS:
                for label,mode in zip(ARCHIVE_READINGS,MODES,strict=True):
                    audio,parts = [],[]
                    for index in indices:
                        row = rows[index]
                        raw,receipt,stamps,plan = _performance(engine,original,ready,row,index,mode)
                        pcm = unpack_wav(raw)
                        display = _slice(row,stamps,start,pcm)
                        display["chapter"] = title+" · "+label
                        i = len(records)
                        _write(preview.path(i),raw)
                        _write(preview.path(i,"json"),receipt)
                        sha = sha256(raw).hexdigest()
                        records.append((i,dump(display),dump(plan),fingerprint([display,plan]),
                                        dump(stamps),sha,sha256(receipt).hexdigest()))
                        audio.append(pcm[stamps["trim"]:])
                        parts.append(dict(unit=row["key"],index=index,preview=i,sourceWord=start,
                                          page=display["words"][0]["page"],trim=stamps["trim"],
                                          length=stamps["length"],audioSha256=sha,
                                          receipt=str(preview.path(i,"json").relative_to(ROOT))))
                    clip = pack(np.concatenate(audio))
                    path = listen/f"{name}-{label[0]}.wav"
                    _write(path,clip)
                    manifest.append(dict(excerpt=title,reading=label,file=path.name,parts=parts,
                                         sha256=sha256(clip).hexdigest()))
                    print(f"{name}  {label}",flush=True)
        revision = fingerprint(manifest)
        _write(listen/"recordings.json",(json.dumps(dict(book=BOOK,expectedBook=EDITION,rateHz=RATE,
               revision=revision,recordings=manifest),ensure_ascii=False,indent=2)+"\n").encode())
        with preview.db() as db:
            db.executemany("INSERT INTO scores VALUES(?,?,?,?)",(r[:4] for r in records))
            db.executemany("INSERT INTO audio VALUES(?,?,?,?)",((r[0],*r[4:]) for r in records))
            db.execute("INSERT INTO meta VALUES('revision',?)",(dump(revision),))
        preview.settings(dict(place=[DEFAULT,0],step="Chapter"))
    finally:
        lock.unlock()
