"""Exercise the comparison controls with copied state and a simulated sound device."""
from dataclasses import replace
from hashlib import sha256
import json
import os
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication

from ..engine.test_controls import Device
from ..engine.widgets import STYLE
from ..engine.api import manuscript
from ..engine.phrasing import score
from ..engine.sound import pack, unpack_wav
from .audition import LISTEN, PREVIEW
from .desktop import Player
from .catalog import BOOK, EDITION, spelling, RECORDED_INITIALS
from .library import HOME, Library, ORIGINAL, fingerprint
from .phrasing import direction
from .timeline import Timeline, Track


class TestCoverage(unittest.TestCase):
    @unittest.skipUnless((HOME/ORIGINAL/"performance.sqlite3").is_file(),"Index Paradise Lost first")
    def test_book_score_keeps_the_phones(self):
        book = manuscript(BOOK)
        self.assertEqual(book.sha256,EDITION)
        lib = Library(original=True)
        rows = lib.rows()
        self.assertEqual(len(rows),1991)
        marks = str.maketrans("","","ˈˌ")
        words,clitics = 0,0
        with lib.db() as db:
            plans = db.execute("SELECT plan FROM scores ORDER BY id")
            for row,(payload,) in zip(rows,plans,strict=True):
                unit = book.units[row["key"]]
                if "reading" in row:
                    unit = replace(unit,text=row["reading"])
                elif unit.key in RECORDED_INITIALS:
                    unit = replace(unit,text=spelling(unit,{}))
                cues,_ = score(unit,direction(row,"expressive"))
                before = []
                for c in json.loads(payload)["cues"]:
                    phones = c["modelInput"]
                    if phones.endswith(".") and not c["native"].rstrip("”»)").endswith("."):
                        phones = phones[:-1]
                    before.extend(phones.translate(marks).split())
                after = " ".join(c["modelInput"] for c in cues).translate(marks).split()
                self.assertEqual(before,after,unit.key)
                self.assertEqual(len(after),len(row["words"]))
                words += len(after)
                clitics += sum(len(c["cliticGroups"]) for c in cues)
        self.assertEqual((words,clitics),(68360,17300))


@unittest.skipUnless((PREVIEW/ORIGINAL/"performance.sqlite3").is_file(),"Prepare the audition first")
class TestAudition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyleSheet(STYLE)
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        shutil.copytree(PREVIEW/ORIGINAL,os.path.join(temp.name,ORIGINAL))
        cls.lib = Library(temp.name,original=True)

    def test_all_exports_against_playback(self):
        lib = self.lib
        manifest = json.loads((LISTEN/"recordings.json").read_bytes())
        self.assertEqual(fingerprint(manifest["recordings"]),lib.meta("revision"))
        self.assertEqual(lib.verify()["prepared"],28)
        tl = Timeline(lib.rows())
        tl.load(lib.ready())
        track = Track(lib,tl)
        for entry,i in zip(manifest["recordings"],tl.chapters.values(),strict=True):
            raw = (LISTEN/entry["file"]).read_bytes()
            self.assertEqual(sha256(raw).hexdigest(),entry["sha256"])
            self.assertEqual(pack(track.read(*tl.bounds(i))),raw)
            for part in entry["parts"]:
                j = part["preview"]
                self.assertEqual(part["audioSha256"],tl.ready[j]["sha"])
                self.assertEqual(len(tl.rows[j]["words"]),len(tl.ready[j]["ranges"]))
                self.assertFalse(tl.ready[j]["fallback"])
                self.assertEqual(tl.rows[j]["key"],part["unit"])
                self.assertEqual(lib.plan(j)["bookSha256"],manifest["expectedBook"])

    def test_quiet_at_specific_joins(self):
        # Model word edges locate the search window. Quiet duration is measured
        # on the PCM itself. These limits apply only to the named occurrences.
        ready = self.lib.ready()
        def quiet(index,word):
            pcm = unpack_wav(self.lib.path(index).read_bytes()).astype(float)
            t = ready[index]
            a,b = t["ranges"][word:word+2]
            edge = t["trim"] + (a[1]+b[0])//2
            win = pcm[edge-4800:edge+4800]
            active = np.flatnonzero(abs(win)>.006*np.max(abs(pcm)))
            return (np.diff(np.r_[-1,active,len(win)]).max()-1)/24
        for original,expressive,word in ((0,3,4),(4,7,10),(8,23,2)):
            self.assertGreater(quiet(original,word),200)
            self.assertLess(quiet(expressive,word),70)

    def test_retired_clips_are_skipped_and_positions_follow_the_word(self):
        ready = self.lib.ready()
        sample = ready[10]["ranges"][2][0]
        self.lib.settings(dict(place=[10,sample],step="Chapter"))
        saved = self.lib.bookmark(10,sample)
        with patch("Speech.engine.playback.ct.WinDLL",return_value=Device(),create=True):
            w = Player(self.lib,live=False,audition=True)
            try:
                self.assertEqual(w.location,(25,2))
                self.assertEqual(w.relative(),ready[25]["ranges"][2][0])
                self.assertEqual([b.text() for b in w.variants.values()],["Joined","Rhythm","Expressive"])
                self.assertNotIn(saved,w.marks())
                self.assertIn(saved,self.lib.bookmarks())
                for request in (dict(action="seek",passage=0,sample=0),dict(action="chapter",chapter=5),
                                dict(action="bookmark",id=saved["id"])):
                    with self.assertRaises(ValueError):
                        w.control(**request)
                self.assertEqual(w.location,(25,2))
                for before,after in ((3,5),(7,13)):
                    w.go(before)
                    self.assertEqual(w.control(action="next")["passage"],after)
                    self.assertEqual(w.control(action="previous")["passage"],before)
                w.go(1)
                self.assertIsNone(w.skip_target(-1))
            finally:
                w.close()

    def test_switch_endpoints_and_issue(self):
        device = Device()
        with patch("Speech.engine.playback.ct.WinDLL",return_value=device,create=True):
            self.lib.settings(dict(step="Chapter"))
            w = Player(self.lib,live=False,audition=True)
            try:
                w.show()
                self.app.processEvents()
                w.timer.stop()
                self.assertFalse(w.notice.text(),w.notice.text())
                self.assertEqual(w.variant,3)
                self.assertFalse(w.out.playing)
                w.control(action="speed",percent=85)
                w.play()
                for section in (1,2,0):
                    w.chapter.activated.emit(section)
                    for k in (1,2,3):
                        w.variants[k].click()
                        self.app.processEvents()
                        self.assertEqual(w.variant,k)
                        self.assertEqual(w.chapter.currentIndex(),section)
                        self.assertEqual(w.out.speed_percent,85)
                        self.assertTrue(w.out.playing)
                        self.assertEqual(w.out.end,w.tl.bounds(w.location[0])[1])
                        device.consume()
                        w.tick()
                w.pause()
                w.control(action="select",start=500,end=5010)
                result = w.control(action="report",note="Simulated selection")
                self.assertIn("Saved",w.notice.text())
                w.notice.clear()
                issue = next(i for i in self.lib.issues() if i["id"]==result["issue"])
                rec, = issue["recordings"]
                self.assertEqual(rec["audioSha256"],w.tl.ready[3]["sha"])
                self.assertEqual(rec["sampleRange"][0],500+w.tl.ready[3]["trim"])
                w.clear_selection()
                w.go(3,w.tl.ready[3]["length"]-120,True)
                device.consume()
                w.tick()
                self.assertFalse(w.out.playing)
                self.assertEqual(w.location,(3,0))
                self.assertEqual(w.relative(),0)
                self.assertFalse(w.notice.text(),w.notice.text())
            finally:
                w.close()
