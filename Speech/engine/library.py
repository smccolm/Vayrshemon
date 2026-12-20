"""Immutable audio and revisioned local listening notes shared by the app, CLI and MCP."""
from contextlib import closing, contextmanager
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from uuid import uuid4

from ..native import digest, require
from ..score import CARDS
from ..voice import HERE, LOCAL, RATE
from .composition import clitic_groups, roman
from .ranges import WINDOWS, selection_info, checked_span, guides, cue_at
from .sound import unpack_wav, inspect_audio

STORE = LOCAL / "engine"
NAMES = {"expressive":"Hine e Hine", "spoken":"Hine e Hine · First reading",
         "cadence":"Hine e Hine · Melodic ending", "cradle":"Song of the Springbok Mothers",
         "springbok":"Springbok Mothers · Melodic hum", "echo":"Needle, reed, brook",
         "commands":"The cord", "door-hesitation":"The door is open · Hesitation",
         "door":"The door is open","door-corrected":"The door is open · Corrected rēowya",
         "door-clear":"The door is open · Clear then",
         "door-connected":"The door is open · Connected speech",
         "door-welcome":"The door is open · A welcome"}


def dump(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",",":"))


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def seed(card):
    require(card in NAMES, "Unknown study")
    folder = HERE / "Listening"
    record = json.loads((folder/(card+".json")).read_bytes())
    raw = (folder/(card+".wav")).read_bytes()
    require(sha256(raw).hexdigest() == record["audioSha256"] and record.get("study", record.get("take"))==card,
            "Study checksum mismatch")
    if card.startswith("door"):
        return record, raw
    units = {k:t for k,_,t in CARDS[card]}
    for cue in record["cues"]:
        text = units[cue["unit"]]
        a,b = cue["scalarRange"]
        require(digest(text)==cue["unitSha256"] and 0<=a<b<=len(text), "Study text mismatch")
        cue.update(native=text[a:b], roman=roman(text[a:b]))
        cue["cliticGroups"] = clitic_groups(cue["native"],cue["modelInput"])
    return record, raw


class Library:
    def __init__(self, folder=STORE):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        with self.db() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS takes(
                id TEXT PRIMARY KEY, title TEXT, kind TEXT, created TEXT, info TEXT, audio BLOB);
            CREATE TABLE IF NOT EXISTS issues(
                id TEXT PRIMARY KEY, version INTEGER, updated TEXT, data TEXT);
            CREATE TABLE IF NOT EXISTS history(
                issue TEXT, version INTEGER, data TEXT, PRIMARY KEY(issue,version));
            """)
            existing = {r[0] for r in db.execute("SELECT id FROM takes WHERE kind='study'")}
        for card in NAMES:
            if card.startswith("door") and not (HERE/"Listening"/(card+".json")).is_file():
                continue
            if card not in existing:
                record,raw = seed(card)
                self.save(NAMES[card], "study", record, raw, card)

    @contextmanager
    def db(self):
        with closing(sqlite3.connect(self.folder/"listening.sqlite3", timeout=10)) as db, db:
            db.execute("PRAGMA trusted_schema=OFF")
            yield db

    def save(self, title, kind, info, raw, key=None, db=None):
        info = deepcopy(info)
        pcm = unpack_wav(raw)
        info.update(title=title,kind=kind,audioSha256=sha256(raw).hexdigest(),rateHz=RATE,
                    samples=len(pcm),seconds=round(len(pcm)/RATE,4),
                    measurements=inspect_audio(pcm,info["cues"]))
        key = key or digest(dump(info))[:32]
        info["take"] = key
        args = (key,title,kind,now(),dump(info),raw)
        sql = "INSERT OR IGNORE INTO takes VALUES(?,?,?,?,?,?)"
        if db is not None:
            db.execute(sql,args)
        else:
            with self.db() as conn:
                conn.execute(sql,args)
        return info

    def take(self, key):
        with self.db() as db:
            row = db.execute("SELECT info,audio FROM takes WHERE id=?", (key,)).fetchone()
        require(row is not None, "Unknown recording")
        info,raw = json.loads(row[0]),row[1]
        require(sha256(raw).hexdigest()==info["audioSha256"],"Audio checksum mismatch")
        return info,raw

    def manifest(self, key):
        with self.db() as db:
            row = db.execute("SELECT info FROM takes WHERE id=?",(key,)).fetchone()
        require(row is not None,"Unknown recording")
        return json.loads(row[0])

    def list_takes(self, limit=60, offset=0):
        with self.db() as db:
            return [dict(take=k,title=t,kind=kind,kept=bool(kept)) for k,t,kind,kept in db.execute(
                """SELECT id,title,kind,id IN
                   (SELECT json_extract(data,'$.candidate') FROM issues
                    WHERE json_extract(data,'$.status')='kept')
                   FROM takes ORDER BY rowid DESC LIMIT ? OFFSET ?""",(limit,offset))]

    def export(self, key):
        info,raw = self.take(key)
        require(key in NAMES or (len(key)==32 and all(c in "0123456789abcdef" for c in key)),
                "Invalid recording ID")
        folder = self.folder/"exports"
        folder.mkdir(exist_ok=True)
        require(folder.resolve().parent == self.folder.resolve(), "Unexpected export directory")
        paths = {}
        for ext, data in [("wav",raw),("json",(dump(info)+"\n").encode())]:
            path = folder/(key+"."+ext)
            try:
                with path.open("xb") as f:
                    f.write(data)
            except FileExistsError:
                require(path.resolve().parent==folder.resolve() and path.read_bytes()==data,
                        "Export already exists with different data")
            paths[ext] = str(path)
        return paths

    def report(self, take, note, cue=None, position=None, sampleRange=None, expectedAudio=None,
               viewRange=None, windowMs=None):
        info,raw = self.take(take)
        require(not expectedAudio or info["audioSha256"]==expectedAudio,"Recording has changed")
        require(isinstance(note,str) and 0 < len(note.strip()) <= 2000 and "\0" not in note,
                "Describe the issue in 1 to 2000 characters")
        cues = info["cues"]
        selection = None
        require(sampleRange is not None or (viewRange is None and windowMs is None),
                "A detail view needs a sample range")
        if sampleRange is not None:
            a,b = checked_span(sampleRange,info["samples"])
            require(position is None or type(position) is int and a<=position<b,
                    "Playhead outside the selected range")
            position = a if position is None else position
            pcm = unpack_wav(raw)
            selection = selection_info(info,pcm,sampleRange,guides(info,self,pcm))
            located = (selection["cues"] or [cue_at(info,a)])[0]
            require(cue is None or cue==located,"Use the first phrase touched by the range")
            cue = located
        elif position is not None:
            require(type(position) is int and 0 <= position <= info["samples"], "Bad playhead")
            located = cue_at(info,position)
            require(cue is None or cue==located, "Playhead outside the selected phrase")
            cue = located
        require(cue is not None, "Give a cue or playhead sample")
        require(type(cue) is int and 0 <= cue < len(cues), "Unknown cue")
        item = cues[cue]
        issue = dict(issue=uuid4().hex,take=take,title=info["title"],cue=cue,note=note,
                     position=position,bookSha256=info["bookSha256"],audioSha256=info["audioSha256"],
                     anchor={k:item[k] for k in ("unit","unitSha256","unitSpans","scalarRange",
                                                "sampleRange","native","roman")},
                     status="open",version=1,updated=now())
        if selection:
            issue["selection"] = selection
            display = {}
            if viewRange is not None:
                view = checked_span(viewRange,info["samples"])
                require(view[0]<=a<b<=view[1],"The view must include the selected sound")
                display["viewRange"] = view
            if windowMs is not None:
                require(type(windowMs) is int and windowMs in WINDOWS,"Invalid analysis window")
                display["windowMs"] = windowMs
            issue["display"] = display
        with self.db() as db:
            db.execute("INSERT INTO issues VALUES(?,?,?,?)",
                       (issue["issue"],1,issue["updated"],dump(issue)))
            db.execute("INSERT INTO history VALUES(?,?,?)",(issue["issue"],1,dump(issue)))
        return issue

    def issues(self, limit=60, offset=0, status=None):
        with self.db() as db:
            return [json.loads(r[0]) for r in db.execute(
                "SELECT data FROM issues WHERE (? IS NULL OR json_extract(data,'$.status')=?) "
                "ORDER BY updated DESC,rowid DESC LIMIT ? OFFSET ?",(status,status,limit,offset))]

    def issue(self, key, version=None):
        with self.db() as db:
            if version is None:
                row = db.execute("SELECT data FROM issues WHERE id=?", (key,)).fetchone()
            else:
                row = db.execute("SELECT data FROM history WHERE issue=? AND version=?",
                                 (key,version)).fetchone()
        require(row is not None, "Unknown report or revision")
        return json.loads(row[0])

    def precedents(self, native, limit, offset):
        with self.db() as db:
            rows = db.execute("""SELECT data FROM issues
                WHERE json_extract(data,'$.anchor.native')=?
                AND json_extract(data,'$.status') IN ('declined','kept')
                AND json_extract(data,'$.candidate') IS NOT NULL
                ORDER BY updated DESC,rowid DESC LIMIT ? OFFSET ?""",(native,limit,offset))
            return [{k:item[k] for k in ("issue","version","take","cue","candidate",
                    "status","note","verdict","change")} for item in (json.loads(r[0]) for r in rows)]

    def advance(self, previous, status, candidate=None, **extra):
        key, version = previous["issue"], previous["version"]
        item = dict(previous, version=version+1, status=status, updated=now(), **extra)
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            if candidate:
                info = self.save(*candidate, db=db)
                item.update(candidate=info["take"],change=info["change"])
            if status=="open":
                for k in ("candidate","change","decision","verdict"):
                    item.pop(k,None)
            n = db.execute("UPDATE issues SET data=?,version=?,updated=? WHERE id=? AND version=?",
                           (dump(item),version+1,item["updated"],key,version)).rowcount
            require(n==1,"Stale report. Reload before submitting a change.")
            db.execute("INSERT INTO history VALUES(?,?,?)",(key,version+1,dump(item)))
        return item
