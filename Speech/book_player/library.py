"""Local edition snapshot, audio checkpoint index and separate listening state."""
from contextlib import closing, contextmanager
from bisect import bisect_right
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import time
from uuid import uuid4

from ..native import ROOT, require
from ..voice import RATE
from .catalog import BOOK, EDITION, FIRST_EDITION, PAIR, SCORE_EDITIONS, build
from .gloss import LEVIATHAN_GROUPS, align, restore_groups
from .written import amendments, display_rows

HOME = ROOT/"Speech/.local/book-player"
ORIGINAL = "paradise-lost-v1"
VERSION = "paradise-lost-expressive-v2.1"
# These books share passage IDs, word indices and sound. Keep the original
# listening namespace for both so bookmarks and reports survive copy edits.
LISTENING_KEY = FIRST_EDITION


@dataclass(frozen=True)
class Audiobook:
    id: str
    title: str
    source: str


MILTON = Audiobook("paradise-lost","Paradise Lost",BOOK)


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(",",":"), sort_keys=True)


def fingerprint(value):
    return sha256(dump(value).encode()).hexdigest()


def remap_sample(before,after,sample):
    """Carry a place within the same word or following pause across takes."""
    a,b = before["ranges"],after["ranges"]
    require(len(a)==len(b) and 0<=sample<before["length"],"Incompatible playback position")
    word = max(0,bisect_right(a,[sample,float("inf")])-1)
    old,new = a[word],b[word]
    if sample>=old[1]:
        old = [old[1],a[word+1][0] if word+1<len(a) else before["length"]]
        new = [new[1],b[word+1][0] if word+1<len(b) else after["length"]]
    fraction = (sample-old[0])/(old[1]-old[0])
    return min(after["length"]-1,new[0]+int(max(0,fraction)*(new[1]-new[0])))


class Library:
    """One audiobook. The first release keeps its existing storage and IDs."""
    def __init__(self, home=HOME, *, original=False, book=MILTON):
        self.home = Path(home)
        self.book = book
        self.original = original
        if book==MILTON:
            self.key = LISTENING_KEY
            self.version = ORIGINAL if original else VERSION
            self.folder = self.home/self.version
            self.state = self.home/("listening.sqlite3" if original else "listening-expressive-v2.1.sqlite3")
        else:
            require(not original and len(book.id)==64 and all(c in "0123456789abcdef" for c in book.id),
                    "Invalid audiobook ID")
            self.key = book.id
            self.version = "expressive-v1"
            folder = self.home/"books"/book.id
            self.folder = folder/self.version
            self.state = folder/"listening.sqlite3"
        self.folder.mkdir(parents=True, exist_ok=True)
        with self.db() as db:
            if book!=MILTON:
                # The catalogue stays readable during a long indexing transaction.
                db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
            CREATE TABLE IF NOT EXISTS scores(id INTEGER PRIMARY KEY, row TEXT, plan TEXT, hash TEXT);
            CREATE TABLE IF NOT EXISTS audio(id INTEGER PRIMARY KEY, timing TEXT, wav TEXT, receipt TEXT);
            CREATE TABLE IF NOT EXISTS failures(id INTEGER PRIMARY KEY, message TEXT);
            CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
            """)
        with self.db(state=True) as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS settings(edition TEXT PRIMARY KEY, data TEXT);
            CREATE TABLE IF NOT EXISTS marks(
                id TEXT PRIMARY KEY, edition TEXT, passage INTEGER, sample INTEGER,
                data TEXT, removed INTEGER DEFAULT 0, UNIQUE(edition,passage,sample));
            CREATE TABLE IF NOT EXISTS issues(id TEXT PRIMARY KEY, edition TEXT, data TEXT);
            """)

    @contextmanager
    def db(self, state=False):
        path = self.state if state else self.folder/"performance.sqlite3"
        with closing(sqlite3.connect(path,timeout=10)) as db, db:
            db.execute("PRAGMA trusted_schema=OFF")
            yield db

    def meta(self, key, default=None):
        with self.db() as db:
            row = db.execute("SELECT value FROM meta WHERE key=?",(key,)).fetchone()
        return json.loads(row[0]) if row else default

    def set(self, key, value):
        with self.db() as db:
            db.execute("INSERT OR REPLACE INTO meta VALUES(?,?)",(key,dump(value)))

    def index(self):
        if self.book!=MILTON:
            from .import_book import index
            return index(self)
        if self.meta("revision"):
            return
        rows, plans = build(expressive=not self.original)
        keys = [fingerprint([r,p]) for r,p in zip(rows,plans)]
        revision = fingerprint([self.version,EDITION,PAIR,keys])
        with self.db() as db:
            db.executemany("INSERT INTO scores VALUES(?,?,?,?)",
                           ((i,dump(r),dump(p),keys[i]) for i,(r,p) in enumerate(zip(rows,plans))))
            db.execute("INSERT INTO meta VALUES('revision',?)",(dump(revision),))

    def scored_rows(self):
        with self.db() as db:
            rows = [json.loads(r) for r, in db.execute("SELECT row FROM scores ORDER BY id")]
        return align(rows) if self.book==MILTON else rows

    def rows(self):
        rows = self.scored_rows()
        if self.book==MILTON:
            return display_rows(rows)
        from . import canterbury
        if self.book.id==canterbury.EDITION:
            return canterbury.attach(rows)
        from .import_book import IDIOM_EDITION, LEVIATHAN_EDITIONS
        if self.book.id==IDIOM_EDITION:
            from . import idioms
            return idioms.attach(rows)
        if self.book.id in LEVIATHAN_EDITIONS:
            return restore_groups(rows,inventory=LEVIATHAN_GROUPS)
        return restore_groups(rows)

    def plan(self, index):
        with self.db() as db:
            row, plan, key = db.execute("SELECT row,plan,hash FROM scores WHERE id=?",(index,)).fetchone()
        plan = json.loads(plan)
        require(fingerprint([json.loads(row),plan]) == key, "Damaged score")
        return plan

    def path(self, i, ext="wav"):
        require(type(i) is int and 0 <= i and ext in ("wav","json"), "Invalid passage")
        return self.folder/f"{i:04d}.{ext}"

    def ready(self):
        with self.db() as db:
            return {i:dict(json.loads(t),sha=w) for i,t,w in db.execute("SELECT id,timing,wav FROM audio")}

    def status(self):
        with self.db() as db:
            total = db.execute("SELECT count(*) FROM scores").fetchone()[0]
            n, samples = db.execute("SELECT count(*),sum(json_extract(timing,'$.length')) FROM audio").fetchone()
            errors = dict(db.execute("SELECT id,message FROM failures ORDER BY id"))
        return dict(total=total, prepared=n, seconds=(samples or 0)/RATE, errors=errors,
                    revision=self.meta("revision"), job=self.meta("job","Idle"), estimate=self.meta("estimate"))

    def save(self, index, result):
        timing, wav, receipt = result
        with self.db() as db:
            db.execute("INSERT OR REPLACE INTO audio VALUES(?,?,?,?)",(index,dump(timing),wav,receipt))
            db.execute("DELETE FROM failures WHERE id=?",(index,))

    def fail(self, index, message):
        with self.db() as db:
            db.execute("DELETE FROM audio WHERE id=?",(index,))
            db.execute("INSERT OR REPLACE INTO failures VALUES(?,?)",(index,message))

    def verify(self):
        with self.db() as db:
            entries = list(db.execute("SELECT id,wav,receipt FROM audio"))
        for index,wav,receipt in entries:
            try:
                for ext,expected in [("wav",wav),("json",receipt)]:
                    require(sha256(self.path(index,ext).read_bytes()).hexdigest()==expected,
                            f"Damaged {ext} at passage {index+1}")
            except (OSError,ValueError) as exc:
                self.fail(index,str(exc))
        return self.status()

    def settings(self, value=None):
        with self.db(True) as db:
            if value is not None:
                db.execute("INSERT OR REPLACE INTO settings VALUES(?,?)",(self.key,dump(value)))
            row = db.execute("SELECT data FROM settings WHERE edition=?",(self.key,)).fetchone()
            return json.loads(row[0]) if row else {}

    def inherit_places(self):
        """Seed a new performance once. Reports stay bound to the original PCM."""
        if self.book!=MILTON or self.original or not (self.home/ORIGINAL/"performance.sqlite3").is_file():
            return
        previous = Library(self.home,original=True)
        state,marks = previous.settings(),previous.bookmarks()
        if not (state or marks):
            return
        before,after = previous.ready(),self.ready()
        places = [m["passage"] for m in marks]
        if "place" in state:
            places.append(state["place"][0])
        if not all(i in before and i in after for i in places):
            return
        for i in set(places):
            old,new = previous.plan(i),self.plan(i)
            require(old["bookSha256"] in SCORE_EDITIONS and new["bookSha256"] in SCORE_EDITIONS and
                    old["recipe"]["first"]==new["recipe"]["first"],"Different manuscript positions")
        if "place" in state:
            i,sample = state["place"]
            state["place"] = [i,remap_sample(before[i],after[i],sample)]
        with self.db(True) as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM settings WHERE edition=?",(self.key,)).fetchone():
                return
            for m in marks:
                i = m["passage"]
                sample = remap_sample(before[i],after[i],m["sample"])
                data = dict(m,sample=sample,revision=self.meta("revision"))
                db.execute("INSERT OR IGNORE INTO marks(id,edition,passage,sample,data) VALUES(?,?,?,?,?)",
                           (data["id"],self.key,i,sample,dump(data)))
            db.execute("INSERT INTO settings VALUES(?,?)",(self.key,dump(state)))

    def bookmark(self, passage, sample):
        with self.db() as db:
            item = db.execute("SELECT row,timing FROM scores JOIN audio USING(id) WHERE id=?",(passage,)).fetchone()
        require(item is not None, "Prepare this passage first")
        row,timing = map(json.loads,item)
        if self.book==MILTON:
            display_rows([row])
        require(type(sample) is int and 0<=sample<timing["length"],"Sample outside passage")
        word = max([i for i,(a,b) in enumerate(timing["ranges"]) if a<=sample] or [0])
        data = dict(id=uuid4().hex,edition=self.key,revision=self.meta("revision"),passage=passage,
                    key=row["key"],chapter=row["chapter"],page=row["words"][word]["page"],
                    word=word,sample=sample,created=time.time())
        with self.db(True) as db:
            db.execute("""INSERT INTO marks(id,edition,passage,sample,data) VALUES(?,?,?,?,?)
                ON CONFLICT(edition,passage,sample) DO UPDATE SET removed=0""",
                       (data["id"],self.key,passage,sample,dump(data)))
            saved = json.loads(db.execute("SELECT data FROM marks WHERE edition=? AND passage=? AND sample=?",
                                         (self.key,passage,sample)).fetchone()[0])
            saved["page"] = data["page"]
            return saved

    def bookmarks(self):
        with self.db(True) as db:
            marks = [json.loads(r) for r, in db.execute("""SELECT data FROM marks WHERE edition=? AND removed=0
                                                         ORDER BY passage,sample""",(self.key,))]
        # Keep stored positions tied to the recording, even if a line wrap
        # placed their printed word on the other side of a page break.
        with self.db() as db:
            for mark in marks:
                if self.book==MILTON and amendments().get(mark["key"],{}).get("pages"):
                    raw, = db.execute("SELECT row FROM scores WHERE id=?",(mark["passage"],)).fetchone()
                    row, = display_rows([json.loads(raw)])
                    mark["page"] = row["words"][mark["word"]]["page"]
        return marks

    def remove(self, key, undo=False):
        with self.db(True) as db:
            result = db.execute("UPDATE marks SET removed=? WHERE edition=? AND id=?",
                                (int(not undo),self.key,key))
            require(result.rowcount==1,"Unknown bookmark")

    def report(self, note, spans):
        require(type(note) is str and 0<len(note.strip())<=2000 and "\0" not in note,
                "Describe the issue in 1 to 2000 characters")
        require(spans,"Select a passage or sound first")
        evidence = []
        with self.db() as db:
            for i,a,b in spans:
                item = db.execute("SELECT row,timing,wav FROM scores JOIN audio USING(id) WHERE id=?",
                                  (i,)).fetchone()
                require(item is not None,"No recording available")
                row,timing = map(json.loads,item[:2])
                require(0<=a<b<=timing["length"],"Outside recording")
                evidence.append(dict(passage=i,key=row["key"],audioSha256=item[2],
                                     sampleRange=[a+timing["trim"],b+timing["trim"]]))
        issue = dict(id=uuid4().hex,created=time.time(),note=note.strip(),edition=self.key,
                     revision=self.meta("revision"),rateHz=RATE,recordings=evidence)
        with self.db(True) as db:
            db.execute("INSERT INTO issues VALUES(?,?,?)",(issue["id"],self.key,dump(issue)))
        return issue

    def issues(self):
        with self.db(True) as db:
            return [json.loads(row) for row, in db.execute("SELECT data FROM issues WHERE edition=? ORDER BY rowid",
                                                          (self.key,))]
