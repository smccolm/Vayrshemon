"""Checks for expressive performance, using throwaway state for all writing."""
import json
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from ..engine.api import manuscript, METHODS
from ..engine.phrasing import score
from .audit import quiet
from .catalog import BOOK, EDITION, FIRST_EDITION
from .library import Library, HOME, VERSION, ORIGINAL, dump, fingerprint, remap_sample
from .performance import LANDMARKS, READINGS, directions
from .phrasing import direction


class TestPositions(unittest.TestCase):
    def test_same_word_or_pause(self):
        old = dict(ranges=[[0,1200],[1500,2000]],length=2500)
        new = dict(ranges=[[0,600],[1200,2200]],length=2400)
        for sample,expected in [(0,0),(600,300),(1200,600),(1350,900),
                                (1500,1200),(1750,1700),(2250,2300)]:
            self.assertEqual(remap_sample(old,new,sample),expected)
        with self.assertRaises(ValueError):
            remap_sample(old,new,2500)

    def test_migrate_once_without_crossing_feedback(self):
        with TemporaryDirectory() as home:
            a,b = Library(home,original=True),Library(home)
            self.assertNotEqual(a.folder,b.folder)
            row = dict(key="unit",chapter="I",words=[dict(page=5),dict(page=5)])
            plan = dict(bookSha256=EDITION,recipe=dict(first="unit"))
            for lib,n in [(a,1000),(b,1250)]:
                with lib.db() as db:
                    db.execute("INSERT INTO scores VALUES (?,?,?,?)",
                               (0,dump(row),dump(plan),fingerprint([row,plan])))
                lib.set("revision",str(n))
                lib.save(0,(dict(trim=0,length=n*2,ranges=[[0,n],[n,n*2]]),"hash","receipt"))
            a.settings(dict(place=[0,1200],step="Word",volume=77))
            mark = a.bookmark(0,1400)
            a.report("Temporary note",[(0,1024,1025)])
            b.inherit_places()
            self.assertEqual(b.settings(),dict(place=[0,1500],step="Word",volume=77))
            self.assertFalse(b.issues())
            self.assertEqual(len(a.issues()),1)
            item, = b.bookmarks()
            self.assertEqual(item["sample"],1750)
            self.assertEqual(item["revision"],"1250")
            b.remove(item["id"])
            b.inherit_places()
            self.assertFalse(b.bookmarks())
            self.assertEqual(a.bookmarks(),[mark])
            self.assertEqual(a.settings()["place"],[0,1200])

    def test_pause_estimator(self):
        x = np.full(24000,27000,dtype="<i2")
        x[10000:14000] = 0
        self.assertEqual(quiet(x,12000,162),4000)
        self.assertEqual(quiet(x,0,162),0)


@unittest.skipUnless((HOME/VERSION/"performance.sqlite3").is_file(),"Index the expressive book first")
class TestScore(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib = Library()
        cls.rows = cls.lib.rows()
        cls.indices = {r["key"]:i for i,r in enumerate(cls.rows)}

    def test_every_performance_has_a_score(self):
        rows = self.rows
        self.assertEqual(len(rows),1991)
        self.assertEqual({rows[self.indices[k]]["chapter"] for k in LANDMARKS|READINGS},
                         {r["chapter"] for r in rows})
        with self.lib.db() as db:
            plans = db.execute("SELECT plan FROM scores ORDER BY id")
            for row,(data,),spec in zip(rows,plans,directions(rows),strict=True):
                plan = json.loads(data)
                self.assertEqual(plan["phrasing"],spec)
                self.assertEqual(spec["mode"],"expressive")
                self.assertTrue(spec["accents"])
                self.assertFalse(set(spec["light"]) & {a["word"] for a in spec["accents"]})
                if row["key"] in READINGS:
                    self.assertEqual(spec,direction(row,"expressive"))
                if row.get("reading"):
                    self.assertEqual(plan["original"]["reading"],row["reading"])
                else:
                    METHODS["render"][3].validate(plan["recipe"])
                for cue,d in zip(plan["cues"],plan["directions"],strict=True):
                    if d.get("carryOut"):
                        self.assertEqual(d["gapMs"],0)
                        self.assertFalse(cue["modelInput"].endswith("."))
                    if spec.get("heading"):
                        self.assertEqual(d["gapMs"],760)

    def test_audible_free_vowel_and_no_extra_break(self):
        group = self.lib.plan(136)
        self.assertTrue(group["cues"][0]["modelInput"].endswith(" ˈi,"))
        unit = manuscript(BOOK).units[group["recipe"]["first"]]
        current,directions_now = score(unit,group["phrasing"])
        self.assertEqual(directions_now,group["directions"])
        self.assertEqual([c["modelInput"] for c in current],[c["modelInput"] for c in group["cues"]])
        if group["bookSha256"]==FIRST_EDITION:
            from ..native import ROOT, open_book
            old = open_book(ROOT/"Saves/Archive/Previous editions/Before Paradise Lost capitalization review"/BOOK)
            self.assertEqual(old.sha256,FIRST_EDITION)
            unit = old.units[unit.key]
        self.assertEqual((group["cues"],group["directions"]),score(unit,group["phrasing"]))
        cue, = self.lib.plan(5)["cues"]
        self.assertIn("muɾpɾˈodkin nˈiɾɑ",cue["modelInput"])

    @unittest.skipUnless((HOME/ORIGINAL/"performance.sqlite3").is_file(),"Prepare both performances")
    def test_request_isolation(self):
        old = Library(original=True)
        self.assertNotEqual(old.meta("revision"),self.lib.meta("revision"))
        self.assertNotEqual(self.lib.path(5),old.path(5))
        self.assertNotEqual(self.lib.state,old.state)
        self.assertEqual(len(old.plan(5)["cues"]),2)
        self.assertEqual(len(self.lib.plan(5)["cues"]),1)
