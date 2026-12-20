"""The local audiobook catalogue. Only registered titles can be opened."""
from bisect import bisect_right
from contextlib import closing, contextmanager
from hashlib import file_digest
import json
from pathlib import Path
import re
import sqlite3

from vayrshemon.native_storage import MAX_FILE_BYTES
from ..native import ROOT, require
from ..voice import RATE
from .catalog import PAIR, SCORE_EDITIONS
from .library import HOME, MILTON, Audiobook, Library
from .prepare import running
from .written import display_rows


def title_order(book):
    """Compare digit runs by value, with a stable order for equivalent titles."""
    parts = re.split(r"(\d+)",book.title.casefold())
    return tuple(int(p) if i%2 else p for i,p in enumerate(parts)),book.title,book.id


def manuscript_path(name):
    path = Path(name)
    require(not path.anchor and ".." not in path.parts and ":" not in name
            and path.suffix.lower()==".vay","Choose a .vay file in Saves")
    root = (ROOT/"Saves").resolve()
    full = (root/path).resolve()
    require(full.is_relative_to(root) and full.is_file() and full.stat().st_size<=MAX_FILE_BYTES,
            "Choose a local manuscript in Saves within the file size limit")
    return full


class Shelf:
    def __init__(self, home=HOME):
        self.home = Path(home)
        self.cache = {}
        self.home.mkdir(parents=True,exist_ok=True)
        with self.db() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS titles(
                id TEXT PRIMARY KEY,title TEXT NOT NULL,source TEXT NOT NULL,opened INTEGER DEFAULT 0)""")
            db.execute("INSERT OR IGNORE INTO titles VALUES(?,?,?,1)",(MILTON.id,MILTON.title,MILTON.source))

    @contextmanager
    def db(self):
        with closing(sqlite3.connect(self.home/"shelf.sqlite3",timeout=5)) as db, db:
            db.execute("PRAGMA trusted_schema=OFF")
            yield db

    def books(self):
        with self.db() as db:
            rows = db.execute("SELECT id,title,source FROM titles")
            return sorted((Audiobook(*row) for row in rows),key=title_order)

    def add(self,name):
        """Deduplicate byte-identical copies. The worker checks the bytes again at indexing."""
        path = manuscript_path(name)
        with path.open("rb") as f:
            key = file_digest(f,"sha256").hexdigest()
        if key in SCORE_EDITIONS or key==PAIR:
            return MILTON
        title = path.stem.removesuffix(" - Four-Column Progressive Edition").removesuffix(" - Letter Print Edition")
        if path.parent.name.startswith("Poetic Anthology - "):
            title = "Poetic Anthology"
        with self.db() as db:
            db.execute("""INSERT INTO titles(id,title,source) VALUES(?,?,?)
                        ON CONFLICT(id) DO UPDATE SET source=excluded.source""",(key,title,name))
        return self.lookup(key)

    def lookup(self,key=None):
        with self.db() as db:
            if key is None:
                row = db.execute("SELECT id,title,source FROM titles ORDER BY opened DESC,id LIMIT 1").fetchone()
            else:
                row = db.execute("SELECT id,title,source FROM titles WHERE id=?",(key,)).fetchone()
        require(row is not None,"Unknown audiobook")
        return Audiobook(*row)

    def open(self,key=None):
        return Library(self.home,book=self.lookup(key))

    def remember(self,book):
        with self.db() as db:
            changed = db.execute("UPDATE titles SET opened=(SELECT MAX(opened)+1 FROM titles) WHERE id=?",
                                 (book.id,))
            require(changed.rowcount==1,"Unknown audiobook")

    def entries(self,query="",offset=0,limit=None):
        books = [b for b in self.books() if query.casefold() in b.title.casefold()]
        result = []
        for book in books[offset:None if limit is None else offset+limit]:
            try:
                lib = Library(self.home,book=book)
                db = lib.folder/"performance.sqlite3"
                files = (db,db.with_suffix(".sqlite3-wal"),lib.state)
                stamp = tuple(p.stat().st_mtime_ns if p.is_file() else None for p in files)
                previous,data = self.cache.get(book.id,(None,None))
                if data is None or previous!=stamp or data["running"] or (lib.folder/"prepare.lock").exists():
                    data = summary(lib)
                    self.cache[book.id] = stamp,data
                result.append(data.copy())
            except (OSError,sqlite3.Error,ValueError,IndexError,KeyError) as exc:
                result.append(dict(id=book.id,title=book.title,error=str(exc)[:160]))
        return dict(count=len(books),books=result)


def summary(lib):
    """Read one text row for the saved location, never decode audio to browse."""
    config = lib.settings()
    i,s = config.get("place",[0,0])
    active = running(lib)
    with lib.db(True) as db:
        marks, = db.execute("SELECT count(*) FROM marks WHERE edition=? AND removed=0",(lib.key,)).fetchone()
    with lib.db() as db:
        n, = db.execute("SELECT count(*) FROM scores").fetchone()
        ready,total,prior = db.execute("""SELECT count(*),sum(json_extract(timing,'$.length')),
            sum(CASE WHEN id<? THEN json_extract(timing,'$.length') ELSE 0 END) FROM audio""",(i,)).fetchone()
        item = db.execute("SELECT row,timing FROM scores LEFT JOIN audio USING(id) WHERE id=?",(i,)).fetchone()
        problem = db.execute("SELECT message FROM failures ORDER BY id LIMIT 1").fetchone()
    job = lib.meta("job","")
    complete = n>0 and n==ready
    error = job if job.startswith("Stopped") else problem[0] if problem else ""
    state = ("Ready" if complete else "Preparing" if active else "Needs attention" if error
             else "Paused" if ready else "Indexed" if n else "Not prepared")
    chapter,page = None,None
    if item:
        row = json.loads(item[0])
        if lib.book==MILTON:
            display_rows([row])
        # An index repair can fold a former punctuation slot into its word.
        word = min(config.get("pendingWord",0),len(row["words"])-1)
        if item[1]:
            ranges = json.loads(item[1])["ranges"]
            word = max(0,bisect_right(ranges,[s,float("inf")])-1)
        chapter,page = row["chapter"],row["words"][word]["page"]
    finished = complete and config.get("finished",False)
    layout = lib.meta("layout","letter" if lib.book==MILTON else None)
    return dict(id=lib.book.id,title=lib.book.title,performance="expressive",layout=layout,state=state,chapter=chapter,
                page=page,bookmarks=marks,passages=n,prepared=ready,running=active,
                blocked=len(lib.meta("blocked",[])),
                playable=bool(item and item[1]),seconds=(total or 0)//RATE,
                elapsed=((total if finished else (prior or 0)+s)//RATE if complete else None),
                started=bool(i or s),finished=finished,problem=error[:180])
