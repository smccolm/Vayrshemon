"""Run with python -m unittest Speech.book_player.test_player. Never open a speaker."""
from hashlib import sha256
import os
import subprocess
import sys
import time
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtCore import Qt, QSize, QPoint
from PySide6.QtGui import QTextCursor, QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from ..engine.ranges import chapter_clock
from ..engine.progressive import column_text
from ..engine.sound import pack
from ..engine.tempo import Tempo
from ..engine.test_controls import Device
from ..engine.widgets import STYLE
from .desktop import Player
from .english import WORD,align
from .library import Library, RATE, HOME, VERSION, ORIGINAL, dump
from .remote import validate
from .study import group_text, passage_group
from .timeline import Timeline, Track, windows


def fixture(home,**options):
    lib = Library(home,**options)
    lib.set("revision","test")
    rows = []
    for i in range(5):
        words = [dict(nativeRange=[0,1],glossRange=[0,1],page=5+i,sentence=i!=1),
                 dict(nativeRange=[2,3],glossRange=[4,5],page=5+i,sentence=False)]
        r = dict(key=str(i),chapter="Book I" if i<3 else "Book II",words=words,
                 native="a b",gloss="a · b",source="A B",paragraph=i in (0,3),progressive=None)
        rows.append(r)
        raw = pack(np.arange(10000,dtype="<i2")+i*50)
        lib.path(i).write_bytes(raw)
        lib.path(i,"json").write_bytes(b"{}")
        timing = dict(trim=0,length=10000,ranges=[[0,4800],[5000,9900]])
        lib.save(i,(timing,sha256(raw).hexdigest(),sha256(b"{}").hexdigest()))
    with lib.db() as db:
        db.executemany("INSERT INTO scores VALUES(?,?,?,?)",[(i,dump(r),"{}","") for i,r in enumerate(rows)])
    return lib


class TestMap(unittest.TestCase):
    def test_thimfora_editorial_marks_and_utf16_offsets(self):
        # Keep verse breaks, attached punctuation and the other columns intact.
        recorded = "a [ b\u2028c ]: d [e] \U0001f3ad"
        visible,positions = column_text(recorded,thimfora=True)
        self.assertEqual(visible,"a b\nc: d e \U0001f3ad")
        self.assertEqual(positions[recorded.index("b")],2)
        self.assertEqual(positions[recorded.index(":")],5)
        self.assertEqual(positions[-1],len(visible)+1)
        other,positions = column_text(recorded)
        self.assertEqual(other,recorded.replace("\u2028","\n"))
        self.assertEqual(positions[-1],len(other)+1)

    def test_chapter_clock_seconds_and_hour_boundary(self):
        hour = 3600*RATE
        self.assertEqual(chapter_clock(0,0),"")
        self.assertEqual(chapter_clock(297*RATE-1,317*RATE),"04:56 / 05:17")
        self.assertEqual(chapter_clock(0,hour-1),"00:00 / 59:59")
        self.assertEqual(chapter_clock(0,hour),"00:00:00 / 01:00:00")
        self.assertEqual(chapter_clock(hour+61*RATE,2*hour+RATE),"01:01:01 / 02:00:01")

    def test_source_links_follow_meaning(self):
        # Reversal, a repeated word, an omitted word and Milton's long s.
        gloss = "death · and · loss · death · unknown"
        row = dict(source="Death, loſs and death!",gloss=gloss,
                   words=[dict(glossRange=m.span()) for m in WORD.finditer(gloss)])
        ranges = align(row)
        self.assertEqual([row["source"][slice(*s)] if s else None for s in ranges],
                         ["Death","and","loſs","death",None])

    def test_sonnet_three_source_anchors(self):
        gloss = "thy-mother-mirror · remember(prs.)"
        row = dict(gloss=gloss,source="Thou art thy mother's glass, and she in thee Calls back",
                   words=[dict(glossRange=[0,gloss.index(" · ")]),
                          dict(glossRange=[gloss.index("remember"),len(gloss)])])
        self.assertEqual([row["source"][slice(*span)] for span in align(row)],["glass","Calls"])
        row["source"] = "Thou art thy mother's glass, and she Calls"
        self.assertIsNone(align(row)[1])

    def test_balance(self):
        points = [(i,0 if i in (0,30,40,60,80,100) else 100) for i in range(101)]
        edges = windows(points,105,1)
        self.assertTrue(all(20<=y-x<=60 for x,y in zip(edges,edges[1:])))
        self.assertEqual(edges[-1],105)
        long = windows([(n,40 if n%45==0 else 160) for n in range(120)],135,1)
        self.assertEqual(long,[0,45,90,135])

    def test_boundaries_and_repairs(self):
        with TemporaryDirectory() as home:
            lib = fixture(home)
            t = Timeline(lib.rows())
            t.load(lib.ready())
            self.assertEqual(t.interval("Sentence",(1,0)),(0,20000))
            self.assertEqual(t.bounds(1),(0,30000))
            track = Track(lib,t)
            full = track.read(0,50000)
            self.assertEqual(full[9999:10002].tolist(),[9999,50,51])
            for speed in (5,23,75,100):
                reference = Tempo(full[9990:15190])
                clip = Tempo(track[9990:15190])
                for offset in (0,480,960,1440):
                    self.assertTrue(np.array_equal(reference.read(offset*speed,480,speed),
                                                   clip.read(offset*speed,480,speed)))
            lib.path(2).write_bytes(b"damaged")
            self.assertEqual(lib.verify()["prepared"],4)
            t.load(lib.ready())
            self.assertEqual(t.ends[0],20000)
            with self.assertRaises(ValueError):
                track.read(19999,20001)
            with self.assertRaises(ValueError):
                t.interval("Chapter",(0,0))

    def test_api_validation(self):
        self.assertTrue(validate({"action":"speed","percent":5}))
        self.assertTrue(validate({"action":"fullscreen","enabled":True}))
        self.assertFalse(validate({"action":"fullscreen","enabled":1}))
        for data in ({"action":"play","file":"x"},{"action":"seek","sample":-1,"passage":1},
                     {"action":"speed","percent":101},{"action":"volume","percent":True,"muted":True}):
            self.assertFalse(validate(data))

    @unittest.skipUnless((HOME/VERSION/"performance.sqlite3").is_file(),"Index Paradise Lost first")
    def test_reviewed_columns_match_the_whole_saved_book(self):
        from .catalog import COMPANION, ROOT, LEDGER, checked
        from .written import display_rows
        ledger = checked(ROOT/"Saves"/COMPANION/"Working/ledger.json",LEDGER)
        for original in (True,False):
            if not (HOME/(ORIGINAL if original else VERSION)/"performance.sqlite3").exists():
                continue
            rows = Library(original=original).rows()
            # Reopening an index created directly from the new edition is safe too.
            display_rows(rows)
            for row,unit in zip(rows,ledger["units"][2:],strict=True):
                self.assertEqual((row["key"],row["native"],row["gloss"],row["source"]),
                                 (unit["id"],unit["text"],unit["gloss"],unit["source"]))
            self.assertTrue(rows[6]["native"].startswith("kin "))
            self.assertTrue(rows[7]["native"].startswith("Kin "))
            self.assertTrue(rows[7]["gloss"].startswith("Here · Satan"))

    @unittest.skipUnless((HOME/VERSION/"performance.sqlite3").is_file(),"Index Paradise Lost first")
    def test_actual_edition(self):
        lib = Library()
        tl = Timeline(lib.rows())
        tl.load(lib.ready())
        self.assertEqual(len(tl.rows),1991)
        self.assertEqual(len(tl.units["Word"]),68360)
        self.assertEqual(list(tl.pages),list(range(5,206)))
        self.assertTrue(all(w["glossRange"] for r in tl.rows for w in r["words"]))
        from .catalog import RECORDED_INITIALS
        self.assertEqual(sum("reading" in r and r["key"] not in RECORDED_INITIALS for r in tl.rows),24)
        self.assertEqual([tl.rows[i]["words"][0]["page"] for i in tl.chapters.values()],
                         [5,21,41,55,75,92,110,122,134,156,177,194])
        self.assertEqual(tl.unit("Passage",(17,0),1),(18,0))
        self.assertEqual(tl.unit("Sentence",(17,0),1),(22,0))
        self.assertEqual(tl.unit("Chapter",(17,0),1),(214,0))
        for i in tl.ready:
            first,last = tl.window(tl.offset[i])
            self.assertLessEqual(last-first,60*RATE)
            self.assertEqual(len(tl.ready[i]["ranges"]),len(tl.rows[i]["words"]))
            row = tl.display(i)
            for word in row["wordEstimates"]:
                if word["sourceRange"]:
                    a,b = word["sourceRange"]
                    self.assertTrue(0<=a<b<=len(row["source"]))
                    self.assertTrue(WORD.fullmatch(row["source"][a:b]))
        if 156 in tl.ready:
            row = tl.display(156)
            # "Anguiſh and doubt and fear" is printed at the end of the preceding block.
            self.assertEqual(row["source"][slice(*row["wordEstimates"][1]["sourceRange"])],"Anguiſh")
        # Each chapter starts a new group. Including earlier verse context must
        # preserve the same English anchor even when it is in a different row.
        for i in range(len(tl.rows)):
            group = passage_group(tl,i)
            if i!=group.start:
                continue
            merged,_ = group_text(tl,group)
            words = iter(merged["wordEstimates"])
            for j in group:
                single = tl.display(j)
                for original in single["wordEstimates"]:
                    displayed = next(words)
                    self.assertEqual(displayed["sampleRange"],original["sampleRange"])
                    for field in ("native","gloss","source"):
                        before,after = original[field+"Range"],displayed[field+"Range"]
                        self.assertEqual(single[field][slice(*before)] if before else None,
                                         merged[field][slice(*after)] if after else None,(j,field))
            self.assertIsNone(next(words,None))
        for (lo,hi),edges in tl.cut.items():
            self.assertEqual([edges[0],edges[-1]],[lo,hi])
            for a,b in zip(edges,edges[1:]):
                self.assertLessEqual(b-a,60*RATE)
                self.assertTrue(a<b)
                self.assertEqual(tl.sample(tl.locate(a)),a)
        if 214 in tl.ready and 213 in tl.ready:
            track = Track(lib,tl)
            seam = tl.offset[214]
            self.assertEqual(len(track.read(seam-2000,seam+2000)),4000)
            self.assertEqual(tl.locate(seam),(214,0))


class TestPlayer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyleSheet(STYLE)

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.lib = fixture(self.temp.name)
        self.device = Device()
        self.patcher = patch("Speech.engine.playback.ct.WinDLL",return_value=self.device,create=True)
        self.patcher.start()
        self.open()

    def open(self):
        self.desk = Player(self.lib,live=False)
        self.desk.show()
        self.app.processEvents()
        self.desk.timer.stop()
        self.assertFalse(self.desk.notice.text(),self.desk.notice.text())

    def tearDown(self):
        self.desk.close()
        self.patcher.stop()
        self.temp.cleanup()

    def test_only_expressive_opens_as_an_audiobook(self):
        self.assertEqual(self.desk.control(action="state")["performance"],"expressive")
        with self.assertRaisesRegex(ValueError,"Expressive"):
            Player(Library(self.temp.name,original=True),live=False)

    def test_book_player_window_icon(self):
        from .shortcut import ICON_PATH, APP_ID
        from ..engine import shortcut as engine
        self.assertNotEqual(APP_ID,engine.APP_ID)
        self.assertNotEqual(ICON_PATH,engine.ICON_PATH)
        icon = self.desk.windowIcon()
        sides = {s.width() for s in icon.availableSizes() if s.width()==s.height()}
        self.assertEqual(sides,{16,20,24,28,32,40,48,64,96,128,256})
        for side in sides:
            with self.subTest(side=side):
                image = icon.pixmap(QSize(side,side),1.0).toImage()
                self.assertEqual(image.pixelColor(0,0).alpha(),0)
                play = image.pixelColor(side*11//16,side*7//16)
                self.assertGreater(play.green(),play.red())
                self.assertGreater(play.alpha(),240)

    def test_transliteration_heading_and_copy(self):
        study = self.desk.study
        self.assertEqual(study.headings[1].text(),"Transliteration")
        cell = study.cells[1]
        self.assertEqual(cell.accessibleName(),"Transliteration")
        cell.setPlainText("é")
        cell.selectAll()
        self.assertEqual(cell.createMimeDataFromSelection().text(),"u\u0307")

    def test_fullscreen_while_listening(self):
        d = self.desk
        d.activateWindow()
        self.app.processEvents()
        button = d.study.fullscreen
        self.assertFalse(button.icon().isNull())
        d.control(action="view",start=100,end=6500)
        d.control(action="select",start=400,end=2000)
        d.play()
        before = d.control(action="state")
        self.assertTrue(before["playing"])
        self.assertFalse(before["fullscreen"])
        size = d.size()
        d.focus_page()
        QTest.keyClick(d.page,Qt.Key_F11)
        self.app.processEvents()
        self.assertTrue(d.isFullScreen())
        self.assertEqual(d.control(action="state"),dict(before,fullscreen=True))
        self.assertTrue(button.toolTip().startswith("Exit"))
        self.assertTrue(d.book_title.isVisible())
        self.assertLess(d.book_title.geometry().bottom(),d.wave.y())
        self.assertLess(d.wave.geometry().bottom(),d.study.y())
        self.assertTrue(all(cell.isVisible() for cell in d.study.cells))
        self.assertTrue(d.study.cells[1].extraSelections())
        hidden = (d.banner,d.rule,d.navigation,d.folio,d.media)
        self.assertFalse(any(w.isVisible() for w in hidden))
        center = button.geometry().center()
        self.assertTrue(d.study.headings[-1].geometry().contains(center))
        self.assertIs(d.study.childAt(center),button)
        QTest.mouseClick(button,Qt.LeftButton)
        self.app.processEvents()
        self.assertEqual(d.control(action="state"),before)
        self.assertEqual(d.size(),size)
        self.assertTrue(all(w.isVisible() for w in hidden))
        self.assertTrue(button.toolTip().startswith("Enter"))
        button.click()
        self.app.processEvents()
        self.assertTrue(d.isFullScreen())
        QTest.keyClick(button,Qt.Key_Space)
        self.assertFalse(d.out.playing)
        self.assertTrue(d.isFullScreen())
        QTest.keyClick(button,Qt.Key_F11)
        self.app.processEvents()
        self.assertFalse(d.isFullScreen())

    def test_fullscreen_chapter_clock(self):
        d = self.desk
        self.assertTrue(d.full_time.isHidden())
        d.go(2,RATE-20000-100)
        d.toggle_fullscreen()
        self.app.processEvents()
        self.assertTrue(d.full_time.isVisible())
        self.assertEqual(d.full_time.text(),"00:00 / 00:01")
        self.assertEqual(d.full_time.geometry().right(),d.wave.geometry().right())
        self.assertLessEqual(abs(d.full_time.geometry().center().y()-d.book_title.geometry().center().y()),1)
        d.play()
        self.device.consume()
        d.tick()
        self.assertEqual(d.full_time.text(),"00:01 / 00:01")
        d.pause()
        d.go(3)
        self.assertEqual(d.full_time.text(),"00:00 / 00:00")
        state = d.control(action="seek",passage=2,sample=4100)
        self.assertEqual((state["chapterSample"],state["chapterSamples"]),(24100,30000))
        self.assertEqual(d.full_time.text(),"00:01 / 00:01")
        d.toggle_fullscreen()
        self.assertTrue(d.full_time.isHidden())
        self.assertEqual(d.media.clock.text(),"00:01 / 00:01")

    def test_chapter_progress_bar_is_stable(self):
        d = self.desk
        media = d.media
        for duration in (3474,4520):
            total = duration*RATE
            media.load(total)
            bar = None
            for seconds in (0,1,9,10,59,60,599,600,1111,duration-1):
                sample = seconds*RATE+RATE-1
                media.position(sample,0)
                self.app.processEvents()
                self.assertEqual(media.clock.text(),chapter_clock(sample,total))
                self.assertEqual(media.seek.value(),sample)
                self.assertLess(media.seek.geometry().right(),media.clock.geometry().left())
                self.assertEqual(media.clock.geometry().right(),media.width()-1)
                self.assertLessEqual(media.clock.sizeHint().width(),media.clock.width())
                if bar is None:
                    bar = media.seek.geometry()
                self.assertEqual(media.seek.geometry(),bar)

    def test_fullscreen_restores_maximized_window(self):
        d = self.desk
        d.showMaximized()
        self.app.processEvents()
        for enabled in (True,True,False,False):
            state = d.control(action="fullscreen",enabled=enabled)
            self.app.processEvents()
            self.assertEqual(state["fullscreen"],enabled)
            self.assertEqual(d.isFullScreen(),enabled)
        self.assertTrue(d.isMaximized())

    def test_transport(self):
        d = self.desk
        d.control(action="view",start=0,end=9000)
        view = d.wave.view
        d.media.toggle.click()
        self.assertTrue(d.out.playing)
        self.assertEqual(view,d.wave.view)
        self.device.consume()
        d.media.toggle.click()
        self.assertFalse(d.out.playing)
        self.assertEqual(d.out.cursor,480)
        d.media.next.click()
        self.assertEqual(d.location,(1,0))
        d.step.setCurrentText("Sentence")
        d.media.next.click()
        self.assertEqual(d.location,(2,0))
        d.media.next.click()
        self.assertEqual(d.chapter.currentText(),"Book II")
        d.media.stop.click()
        self.assertEqual(d.out.cursor,30000)
        d.media.speed_percent.setValue(5)
        d.media.volume.setValue(37)
        d.media.replay.click()
        self.assertEqual(d.out.speed_percent,5)
        self.assertEqual(d.out.volume,37)
        self.assertEqual(d.out.end,40000)
        d.media.toggle.click()
        d.media.stop.click()
        d.media.speed.setValue(100)
        d.control(action="select",start=20,end=500)
        d.media.replay.click()
        self.device.consume()
        d.tick()
        self.assertEqual(d.held,(30020,30500))
        self.assertFalse(d.out.playing)
        self.assertEqual(d.add_mark()["sample"],20)
        d.media.toggle.click()
        self.assertEqual(d.out.start,30500)
        d.pause()
        d.media.repeat.click()
        self.assertFalse(d.out.playing)
        d.play()
        self.device.consume()
        d.tick()
        self.assertTrue(d.out.playing)
        self.assertEqual(d.out.start,30020)
        d.media.repeat.click()
        self.assertEqual(d.out.end,50000)
        d.stop()
        self.assertFalse(d.media.repeat.isChecked())

    def test_four_rows_turn_together_without_interrupting_audio(self):
        d = self.desk
        rows = d.tl.rows
        for i,letter in enumerate("abcde"):
            rows[i].update(chapter="Book I",native=letter+" b",gloss=letter+" · b",
                           source=letter.upper()+" B",progressive=dict(page=2*i+1,unit=str(i)))
        timeline = Timeline(rows)
        timeline.load(d.tl.ready)
        d.tl = timeline
        d.out.pcm = d.track = Track(d.lib,timeline)
        d.go(0)
        self.app.processEvents()
        study = d.study
        page = study.row
        self.assertEqual(study.cells[3].toPlainText(),"A B\nB B\nC B\nD B")
        revisions = [cell.document().revision() for cell in study.cells]
        d.play()
        audio = []
        for i,letter in enumerate("ABCDE"):
            while d.out.cursor<i*10000:
                audio.append(self.device.consume())
                d.tick()
            state = d.control(action="state")
            self.assertEqual(state["visiblePassages"],[0,1,2,3] if i<4 else [4])
            self.assertEqual(state["sourceWord"],letter)
            self.assertEqual(d.location,(i,0))
            self.assertEqual(study.headings[0].toolTip().split()[-1],str(i))
            if i<4:
                self.assertIs(study.row,page)
                self.assertEqual([cell.document().revision() for cell in study.cells],revisions)
            for cell in study.cells:
                mark, = cell.extraSelections()
                self.assertEqual(mark.cursor.blockNumber(),i%4)
        self.assertIsNot(study.row,page)
        self.assertTrue(d.out.playing)
        self.assertEqual((d.out.start,d.out.end),(0,50000))
        self.assertTrue(np.array_equal(np.concatenate(audio),d.track.read(0,d.out.cursor)))
        d.pause()
        d.go(3)
        self.assertEqual(d.control(action="state")["visiblePassages"],[0,1,2,3])
        mark, = study.cells[1].extraSelections()
        self.assertEqual(mark.cursor.blockNumber(),3)
        study.pick(study.cells[1].toPlainText().index("c b"))
        self.assertEqual(d.selection,(20000,24800))

    def test_stage_directions_keep_both_columns_on_the_same_recording(self):
        d = self.desk
        study = d.study
        row = d.tl.rows[0]
        # As in All's Well, the opening and closing marks travel with the
        # first and last spoken word in the saved timing data.
        row["native"] = "[ a b ]"
        row["words"][0]["nativeRange"] = [0,3]
        row["words"][1]["nativeRange"] = [4,7]
        study.shown = None
        d.go(0)
        self.app.processEvents()
        native,roman = study.cells[:2]
        self.assertEqual(native.toPlainText(),"a b\na b\na b")
        self.assertEqual(roman.toPlainText(),"[ a b ]\na b\na b")
        self.assertEqual(row["native"],"[ a b ]")
        for t,script,translit in [(0,"a","[ a"),(5000,"b","b ]"),(10000,"a","a")]:
            d.jump(t)
            for cell,expected in [(native,script),(roman,translit)]:
                mark, = cell.extraSelections()
                self.assertEqual(mark.cursor.selectedText(),expected)
        for cell in (native,roman):
            block = cell.document().findBlockByNumber(1)
            cursor = QTextCursor(block)
            cursor.setPosition(block.position()+2)
            QTest.mouseDClick(cell.viewport(),Qt.LeftButton,pos=cell.cursorRect(cursor).center())
            self.assertEqual(d.selection,(15000,19900))
            d.jump(0)
        for i,starts in enumerate(study.starts,1):
            for cell,pos in zip(study.cells,starts):
                self.assertEqual(pos,cell.document().findBlockByNumber(i).position())

    def test_shared_passage_rows_and_scrolling(self):
        d = self.desk
        study = d.study
        rows = d.tl.rows[:3]
        # Different columns set the height in successive rows. A verse line
        # inside the first passage must not be treated as a new passage.
        rows[0]["source"] += "\u2028" + "A long line of verse " * 38
        rows[1]["gloss"] += " (meaning)" * 90
        rows[2]["native"] = "c d"
        rows[2]["gloss"] = "c · d"
        rows[2]["source"] = "C D"
        d.tl.source_ranges.clear()
        study.shown = None
        d.go(0)

        def check_alignment():
            self.app.processEvents()
            self.app.processEvents()
            bars = [c.verticalScrollBar() for c in study.cells]
            self.assertEqual(len({(b.value(),b.maximum()) for b in bars}),1)
            for i in (1,2):
                tops = []
                for cell,field in zip(study.cells,("native","native","gloss","source")):
                    prefix = "".join(r[field]+"\n" for r in rows[:i])
                    cursor = QTextCursor(cell.document())
                    cursor.setPosition(len(prefix))
                    tops.append(cell.cursorRect(cursor).top())
                self.assertEqual(len(set(tops)),1,tops)
            return bars[0].maximum()

        d.resize(1000,610)
        narrow = check_alignment()
        self.assertGreater(narrow,0)
        for cell in study.cells:
            view = cell.viewport()
            point = view.rect().center()
            wheel = QWheelEvent(point,view.mapToGlobal(point),QPoint(),QPoint(0,-120),
                                Qt.NoButton,Qt.NoModifier,Qt.NoScrollPhase,False)
            self.app.sendEvent(view,wheel)
            self.assertGreater(study.cells[0].verticalScrollBar().value(),0)
            check_alignment()
            cell.verticalScrollBar().setValue(0)
        study.cells[-1].verticalScrollBar().setValue(narrow)
        check_alignment()
        d.resize(1840,960)
        self.assertLess(check_alignment(),narrow)
        d.resize(1000,610)
        self.assertEqual(check_alignment(),narrow)
        study.pick(study.cells[1].toPlainText().index("c d"))
        self.assertEqual(d.location,(2,0))
        self.assertEqual(d.selection,(20000,24800))
        mark, = study.cells[3].extraSelections()
        self.assertEqual(mark.cursor.selectedText(),"C")

    def test_source_follows_clock_and_clears_in_pauses(self):
        d = self.desk
        d.step.setCurrentText("Sentence")
        d.play()
        for _ in range(11):
            self.device.consume()
        d.tick()
        self.assertEqual(d.control(action="state")["sourceWord"],"B")
        d.pause()
        for pos,expected in [(10000,"A"),(14999,None),(15000,"B"),(0,"A")]:
            d.jump(pos)
            marks = d.study.cells[3].extraSelections()
            self.assertEqual(len(marks),int(expected is not None))
            self.assertEqual(marks[0].cursor.selectedText() if marks else None,expected)

    @unittest.skipUnless((HOME/ORIGINAL/"performance.sqlite3").is_file(),"Index the original book first")
    def test_milton_argument(self):
        lib = Library(original=True)
        tl = Timeline(lib.rows())
        tl.load(lib.ready())
        if not all(i in tl.ready for i in range(6)):
            self.skipTest("Prepare the opening argument")
        study = self.desk.study
        for seconds,text in [(43.874,"paſt"),(44.7,"Poem"),(48.9,"Angels"),(51.5,"Hell"),
                             (52.1,"into"),(52.9,"fallen"),(53.8,"preſenting"),(42.5,"Which")]:
            pos = round(seconds*RATE)
            study.show_at(tl,tl.locate(pos)[0],pos)
            highlight, = study.cells[3].extraSelections()
            self.assertEqual(highlight.cursor.selectedText(),text)
        if 17 in tl.ready:
            study.show_at(tl,17,tl.sample((17,10)))
            highlight, = study.cells[3].extraSelections()
            self.assertEqual(highlight.cursor.selectedText(),"World")

    @unittest.skipUnless((HOME/VERSION/"performance.sqlite3").is_file(),"Index expressive audio first")
    def test_expressive_argument_highlights(self):
        lib = Library()
        tl = Timeline(lib.rows())
        tl.load(lib.ready())
        if 5 not in tl.ready:
            self.skipTest("Prepare the expressive argument")
        study = self.desk.study
        for word,english in [(2,"paſt"),(3,"Poem"),(8,"Angels"),(10,"Hell"),(11,"into"),
                             (12,"fallen"),(13,"preſenting"),(0,"Which")]:
            a,b = tl.ready[5]["ranges"][word]
            pos = tl.offset[5]+(a+b)//2
            self.assertEqual(tl.locate(pos),(5,word))
            study.show_at(tl,5,pos)
            highlight, = study.cells[3].extraSelections()
            self.assertEqual(highlight.cursor.selectedText(),english)

    def test_chapter_back_from_inside_and_at_opening(self):
        d = self.desk
        d.jump(22000)
        d.step.setCurrentText("Chapter")
        self.assertTrue(d.media.previous.isEnabled())
        d.media.previous.click()
        self.assertEqual(d.out.cursor,0)
        self.assertFalse(d.out.playing)
        self.assertFalse(d.media.previous.isEnabled())
        d.media.next.click()
        self.assertEqual(d.out.cursor,30000)
        d.jump(30001)  # Still in the first word of Book II.
        d.control(action="previous")
        self.assertEqual(d.out.cursor,30000)
        self.assertTrue(d.media.previous.isEnabled())
        d.media.previous.click()
        self.assertEqual(d.out.cursor,0)

    def test_chapter_back_keeps_playing(self):
        d = self.desk
        d.activateWindow()
        self.app.processEvents()
        d.step.setCurrentText("Chapter")
        d.play()
        self.device.consume()
        d.tick()
        self.assertTrue(d.media.previous.isEnabled())
        QTest.keyClick(d,Qt.Key_Left,Qt.ControlModifier)
        self.assertEqual(d.out.cursor,0)
        self.assertTrue(d.out.playing)

    def test_continuous_chapter_change(self):
        d = self.desk
        d.jump(29520)
        self.assertEqual(d.control(action="state")["visiblePassages"],[0,1,2])
        d.play()
        self.assertEqual(d.out.end,50000)
        self.assertEqual(len(self.device.consume()),480)
        d.tick()
        self.assertEqual(d.location,(3,0))
        self.assertEqual(d.chapter.currentText(),"Book II")
        self.assertEqual(d.control(action="state")["visiblePassages"],[3,4])
        self.assertEqual(d.media.seek.value(),0)
        self.assertEqual(d.wave.view,(30000,50000))
        self.assertEqual(d.out.start,29520)
        self.assertTrue(d.out.playing)
        d.pause()

    def test_gap(self):
        self.lib.fail(2,"missing")
        d = self.desk
        d.refresh()
        d.jump(19520)
        d.play()
        self.device.consume()
        d.tick()
        self.assertFalse(d.out.playing)
        self.assertEqual(d.location[0],1)
        self.assertEqual(d.chapter.currentText(),"Book I")
        d.choose(1)
        self.assertEqual(d.location,(3,0))

    def test_shared_gloss(self):
        d = self.desk
        d.tl.rows[0]["words"][1]["glossRange"] = [0,1]
        d.study.shown = None
        d.go(0)
        d.jump(5000)
        # The selection owns its Qt cursor. Keep it alive through both reads.
        gloss, = d.study.cells[2].extraSelections()
        native, = d.study.cells[0].extraSelections()
        self.assertEqual(gloss.cursor.selectedText(),"a")
        self.assertEqual(native.cursor.selectedText(),"b")

    def test_bookmarks(self):
        d = self.desk
        for pos in (5000,5010,31000,31000):
            d.jump(pos)
            d.add_mark()
        marks = d.marks()
        self.assertEqual(len(marks),3)
        d.media.speed.setValue(43)
        d.close()
        self.open()
        d = self.desk
        self.assertEqual(d.out.cursor,31000)
        self.assertFalse(d.out.playing)
        self.assertEqual(d.media.speed.value(),43)
        d.open_mark(marks[0])
        self.assertEqual(d.location,(0,1))
        self.assertTrue(d.study.cells[0].extraSelections())
        self.assertTrue(d.study.cells[2].extraSelections())
        self.lib.remove(marks[1]["id"])
        d.close()
        self.open()
        self.assertEqual(len(self.desk.marks()),2)
        self.lib.remove(marks[1]["id"],undo=True)
        self.assertEqual(self.desk.marks(),marks)

    def test_keyboard_and_page(self):
        d = self.desk
        d.activateWindow()
        self.app.processEvents()
        QTest.keyClick(d,Qt.Key_Space)
        self.assertTrue(d.out.playing)
        QTest.keyClick(d,Qt.Key_Space)
        self.assertFalse(d.out.playing)
        d.focus_page()
        QTest.keyClicks(d.page,"8")
        QTest.keyClick(d.page,Qt.Key_Return)
        self.assertEqual(d.location,(3,0))
        QTest.keyPress(d,Qt.Key_Control)
        self.assertTrue(d.wave.ctrl)
        QTest.keyRelease(d,Qt.Key_Control)
        self.assertFalse(d.wave.ctrl)

    def test_issue_across_two_recordings(self):
        d = self.desk
        d.control(action="select",start=9000,end=10100)
        reply = d.control(action="report",note="Check the join.")
        issue, = self.lib.issues()
        self.assertEqual(reply["issue"],issue["id"])
        self.assertEqual([r["sampleRange"] for r in issue["recordings"]],[[9000,10000],[0,100]])
        self.assertEqual(d.out.cursor,9000)

    def test_local_pipe(self):
        from ..engine.transport import PlayerPipe
        self.desk.pipe = PlayerPipe(self.lib.home,self.desk.control,validate)
        script = ("from Speech.engine.transport import command; from pathlib import Path; import sys; "
                  "folder = Path(sys.argv[1]); "
                  "print(command(folder,dict(action='speed',percent=62))['speed'],"
                  "command(folder,dict(action='fullscreen',enabled=True))['fullscreen'],"
                  "command(folder,dict(action='library'))['current'])")
        with subprocess.Popen([sys.executable,"-c",script,str(self.lib.home)],stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)) as p:
            deadline = time.monotonic()+20
            while p.poll() is None and time.monotonic()<deadline:
                self.app.processEvents()
                time.sleep(.01)
            result,errors = p.communicate(timeout=2)
        self.assertEqual(result.strip(),b"62 True paradise-lost",errors)
        self.assertTrue(self.desk.isFullScreen())
        self.assertEqual(self.desk.media.speed_percent.value(),62)
