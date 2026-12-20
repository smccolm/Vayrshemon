"""Two titles with deliberately identical passage, sample and revision numbers."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from .test_player import Device, fixture, QApplication, STYLE, QTest, Qt, Player
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QPushButton
from .browser import Audiobooks
from .library import MILTON, dump
from .shelf import Shelf
from .remote import validate
from .prepare import timing
from .timeline import Timeline
from ..native import Book, Unit, Span, ROOT
from .import_book import collected_works, written_words, reading
from ..engine.columns import gloss_slots
from ..engine.sound import pack
import numpy as np
from tools.unta_language import cardinal, spoken_quantity


class TestPublishedIdioms(unittest.TestCase):
    def test_subject_guide_points_to_the_spoken_headings(self):
        name = "Vayrshemon Idiom Inventory - Four-Column Progressive Edition"
        source = f"{name}/{name}.vay"
        if not (ROOT/"Saves"/source).is_file():
            self.skipTest("Idiom Inventory manuscript unavailable")
        with TemporaryDirectory() as home:
            shelf = Shelf(home)
            lib = shelf.open(shelf.add(source).id)
            lib.index()
            self.assertEqual(lib.status()["errors"],{})
            rows = lib.scored_rows()
            timeline = Timeline(rows)
            display = lib.rows()
            self.assertNotIn("sourceRanges",rows[1])
            for row in display:
                for word,span in zip(row["words"],row["sourceRanges"],strict=True):
                    self.assertNotEqual(bool(span),bool(word.get("sourceContext")))
                    a,b = span or word["sourceContext"]
                    self.assertTrue(0<=a<b<=len(row["source"]),row["key"])
                    if " — " in row["source"]:
                        head = word["nativeRange"][0]<row["native"].index(": ")
                        dash = row["source"].index(" — ")
                        self.assertTrue(b<=dash if head else a>=dash+3,row["key"])
            pointers = [(i,r) for i,r in enumerate(rows) if "·" in r["native"]]
            self.assertEqual((len(rows),len(pointers),len(timeline.chapters)),(1795,51,52))
            for row in rows:
                self.assertTrue(all(w["glossRange"] for w in row["words"]),row["key"])
            for i,row in pointers:
                title,number = row["source"].split(" · ")
                native,digits = row["native"].split(" · ")
                heading = rows[timeline.chapters[title]]
                guide = display[i]
                self.assertTrue(all(guide["sourceRanges"]))
                self.assertEqual(guide["sourceRanges"][:-1],display[timeline.chapters[title]]["sourceRanges"])
                self.assertEqual((heading["native"],heading["words"][0]["page"]),(native,int(number)))
                words = row["words"]
                self.assertEqual(row["native"][slice(*words[-1]["nativeRange"])],digits)
                self.assertEqual(row["gloss"][slice(*words[-1]["glossRange"])],number)
                self.assertTrue(words[-1]["terminal"])
                plan = lib.plan(i)
                spoken = cardinal(int(number))
                self.assertEqual(plan["recipe"]["reading"],f"{native}, {spoken}.")
                self.assertEqual(plan["writtenWidths"],[1]*len(native.split())+[len(spoken.split())])


class TestPublishedGrammar(unittest.TestCase):
    def test_both_grammar_editions(self):
        name = "Comprehensive Vayrshemon Grammar"
        parallel = name+" - Four-Column Progressive Edition"
        letter = name+" - Letter Print Edition"
        for source,count,dots in [(f"{parallel}/{parallel}.vay",2151,544),
                                  (f"{letter}/{name}.vay",2021,414)]:
            with self.subTest(source=source), TemporaryDirectory() as home:
                if not (ROOT/"Saves"/source).is_file():
                    self.skipTest("Grammar manuscript unavailable")
                shelf = Shelf(home)
                lib = shelf.open(shelf.add(source).id)
                lib.index()
                self.assertEqual(lib.meta("blocked"),[])
                rows = lib.rows()
                self.assertEqual(len(rows),count)
                self.assertEqual(len({r["chapter"] for r in rows}),131)
                self.assertEqual(rows[-1]["chapter"],"Subject index")
                self.assertEqual(sum(r["native"].count("·") for r in rows),dots)
                with lib.db() as db:
                    plans = db.execute("SELECT plan FROM scores ORDER BY id")
                    for row,(raw,) in zip(rows,plans,strict=True):
                        plan = json.loads(raw)
                        words = row["words"]
                        written = [row["native"][slice(*w["nativeRange"])] for w in words]
                        self.assertEqual(" ".join(written).split(),row["native"].split())
                        self.assertNotIn("·",written)
                        widths = plan.get("writtenWidths",[1]*len(words))
                        self.assertEqual(len(widths),len(words))
                        self.assertGreater(min(widths),0)
                        self.assertEqual(sum(widths),sum(len(c["modelInput"].split()) for c in plan["cues"]))


class TestShelf(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyleSheet(STYLE)

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.shelf = Shelf(self.root)
        saves = self.root/"Saves"
        saves.mkdir()
        (saves/"Second.vay").write_bytes(b"second")
        (saves/"Copy.vay").write_bytes(b"second")
        (saves/"Third.vay").write_bytes(b"third")
        root = patch("Speech.book_player.shelf.ROOT",self.root)
        root.start()
        self.addCleanup(root.stop)
        self.first = fixture(self.root)
        self.book = self.shelf.add("Second.vay")
        self.other = fixture(self.root,book=self.book)
        with self.other.db() as db:
            for i,row in enumerate(self.other.rows()):
                row.update(chapter="Prelude" if i==0 else "Finale",native="d e",source="D E")
                for w in row["words"]:
                    w["page"] = 311+i
                db.execute("UPDATE scores SET row=? WHERE id=?",(dump(row),i))
        self.device = Device()
        patcher = patch("Speech.engine.playback.ct.WinDLL",return_value=self.device,create=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.desk = self.window()

    def window(self):
        d = Player(self.shelf.open(),live=False)
        self.addCleanup(d.close)
        d.show()
        self.app.processEvents()
        d.timer.stop()
        self.assertFalse(d.notice.text(),d.notice.text())
        return d

    def test_shared_april_gloss_on_existing_import(self):
        # Sonnet 3. A two-word month used to turn off both right columns.
        native = "bÅrum’t venlun azar’mç ÑeÕ nel’venorget"
        gloss = "April · gold(mod.) · this · thy-time(acc.)"
        unit = Unit("p27759.1",native,(Span(27759,"abc",0,len(native)),),gloss,"")
        words = written_words(unit,gloss,True,"body")
        expected = ["April","April","gold(mod.)","this","thy-time(acc.)"]
        self.assertEqual([gloss[slice(*w["glossRange"])] for w in words],expected)
        for w in words:
            w["glossRange"] = None
        row = self.other.rows()[2]
        row.update(native=native,gloss=gloss,source="April, this thy golden time.",words=words)
        timing = dict(trim=0,length=10000,ranges=[[i*2000,i*2000+1800] for i in range(5)])
        with self.other.db() as db:
            db.execute("UPDATE scores SET row=? WHERE id=2",(dump(row),))
            db.execute("UPDATE audio SET timing=? WHERE id=2",(dump(timing),))
        self.other.set("pages",28728)
        d = self.desk
        d.control(action="openBook",book=self.book.id)
        d.resize(1500,870)
        self.app.processEvents()
        self.assertGreater(d.page.lineEdit().width(),d.page.fontMetrics().horizontalAdvance("27759"))
        for j,source in enumerate(("April","April","golden","this","time")):
            d.study.show_at(d.tl,2,d.tl.sample((2,j)))
            selected = []
            for cell in d.study.cells:
                mark, = cell.extraSelections()
                selected.append(mark.cursor.selectedText())
            self.assertEqual(selected,[native.split()[j]]*2+[expected[j],source])
        self.assertEqual(self.other.scored_rows()[2],row)

    def test_verified_groups_with_punctuation_and_unmatched_lines(self):
        native = "[ bÅrum’t venlun ] ÑeÕ"
        gloss = "[ · April · ] · this"
        unit = Unit("p1.1",native,(Span(1,"abc",0,len(native)),),gloss,"")
        words = written_words(unit,gloss,True,"body")
        from .gloss import restore_groups
        row = dict(native=native,gloss=gloss,words=words)
        for word in words:
            word["glossRange"] = None
        restore_groups([row])
        self.assertEqual([gloss[slice(*w["glossRange"])] for w in words],["April","April","this"])
        self.assertEqual(gloss_slots("bÅrum’t venlun ÑeÕ","May · this"),{})
        self.assertEqual(gloss_slots("a b c","one · two"),{})
        self.assertEqual(gloss_slots("a b c\u2028ÑeÕ","one · two\u2028this"),{6:[10,14]})

    def test_switch_preserves_isolated_state_and_audio(self):
        d = self.desk
        d.go(1,2300)
        mark = d.add_mark()
        d.control(action="report",note="First book")
        d.control(action="select",start=12300,end=12800)
        d.control(action="loop",enabled=True)
        d.control(action="play")
        d.control(action="volume",percent=31,muted=True)
        state = d.control(action="openBook",book=self.book.id)
        self.assertEqual((state["title"],state["page"],state["chapter"]),("Second",311,"Prelude"))
        self.assertEqual((state["playing"],state["loop"],state["selection"]),(False,False,None))
        self.assertTrue(state["muted"])
        self.assertEqual(d.wave.bounds,(0,10000))
        self.assertEqual(d.study.cells[0].toPlainText(),"d e")
        self.assertFalse(d.marks())
        self.assertFalse(d.lib.issues())
        self.assertFalse(d.verse_button.isVisible())
        with self.assertRaises(ValueError):
            d.open_mark(mark)
        with self.assertRaises(ValueError):
            d.control(action="removeBookmark",id=mark["id"])
        d.control(action="page",page=312)
        d.go(1,2300)
        othermark = d.add_mark()
        d.go(4,1010)
        state = d.control(action="openBook",book=MILTON.id,play=True)
        self.assertTrue(state["playing"])
        self.assertEqual((state["passage"],state["sample"]),(1,2300))
        self.assertEqual(d.marks(),[mark])
        d.pause()
        d.control(action="removeBookmark",id=mark["id"])
        self.assertEqual(len(d.lib.issues()),1)
        d.control(action="openBook",book=self.book.id)
        d.close()
        reopened = self.window()
        self.assertFalse(reopened.out.playing)
        self.assertEqual(reopened.lib.book,self.book)
        self.assertEqual(reopened.out.cursor,41010)
        self.assertEqual(reopened.marks(),[othermark])
        listing = reopened.control(action="library")
        self.assertEqual(listing["current"],self.book.id)
        self.assertEqual([(b["title"],b["bookmarks"]) for b in listing["books"]],
                         [("Paradise Lost",0),("Second",1)])

    def test_failed_switch_leaves_player_usable(self):
        d = self.desk
        d.go(2,144)
        selected = d.control(action="state")
        self.other.path(0).write_bytes(b"damaged")
        for key in ("0"*64,self.book.id,self.shelf.add("Third.vay").id):
            with self.assertRaises(ValueError):
                d.control(action="openBook",book=key)
            self.assertEqual(d.control(action="state"),selected)
            self.assertEqual(self.shelf.lookup(),MILTON)

    def test_background_job_stays_with_chosen_book(self):
        d = self.desk
        self.other.fail(0,"Pending")
        with patch("Speech.book_player.desktop.subprocess.Popen") as proc:
            proc.return_value.poll.return_value = None
            dialog = Audiobooks(d)
            self.addCleanup(dialog.close)
            dialog.add_source("Third.vay")
            target = self.shelf.books()[-1]
            command = proc.call_args.args[0]
            self.assertIn("index",command)
            self.assertEqual(command[command.index("--book")+1],target.id)
            dialog.job(next(item for item in dialog.entries if item["id"]==self.book.id))
            command = proc.call_args.args[0]
            self.assertIn("prepare",command)
            self.assertEqual(command[command.index("--book")+1],self.book.id)
            self.assertIsNone(d.process)
            d.open_book(self.book.id)
            self.assertIs(d.process,proc.return_value)
            self.assertFalse(d.media.toggle.isEnabled())
            d.open_book(MILTON.id)
            self.assertTrue(d.media.toggle.isEnabled())
            self.assertIsNone(d.process)
            self.assertEqual(self.shelf.lookup(),MILTON)

    def test_library_keyboard_and_title(self):
        d = self.desk
        self.assertEqual(self.shelf.add("Copy.vay").id,self.book.id)
        self.assertEqual(d.control(action="library",query="sec",limit=1)["count"],1)
        self.assertEqual(len(self.shelf.books()),2)
        browser = Audiobooks(d)
        self.addCleanup(browser.close)
        browser.show()
        self.app.processEvents()
        browser.search.setText("Sec")
        self.assertTrue(browser.list.item(0).isHidden())
        self.assertFalse(browser.list.item(1).isHidden())
        QTest.keyClick(browser.search,Qt.Key_Return)
        self.assertEqual(d.lib.book.id,self.book.id)
        self.assertFalse(d.out.playing)
        self.assertFalse(browser.isVisible())
        d.activateWindow()
        self.app.processEvents()
        def choose():
            dialog = self.app.activeModalWidget()
            if isinstance(dialog,Audiobooks):
                dialog.search.setText("paradise")
                row = dialog.list.itemWidget(dialog.list.item(0))
                next(b for b in row.findChildren(QPushButton) if b.objectName()=="primary").click()
        QTimer.singleShot(10,choose)
        QTimer.singleShot(800,lambda:self.app.activeModalWidget() and self.app.activeModalWidget().reject())
        QTest.keyClick(d,Qt.Key_O,Qt.ControlModifier)
        self.assertEqual(d.lib.book.id,MILTON.id)
        self.assertTrue(d.out.playing)

    def test_titles_sort_naturally_without_changing_resume(self):
        self.desk.open_book(self.book.id)
        dialog = Audiobooks(self.desk)
        self.addCleanup(dialog.close)
        for title in ("volume 10","Volume 2","apple","Volume 1"):
            name = title+".vay"
            (self.root/"Saves"/name).write_bytes(title.encode())
            with patch.object(self.desk,"run_job"):
                dialog.add_source(name)
        expected = ["apple","Paradise Lost","Second","Volume 1","Volume 2","volume 10"]
        def titles():
            return [dialog.list.item(i).data(Qt.AccessibleTextRole)
                    for i in range(dialog.list.count()) if not dialog.list.item(i).isHidden()]
        self.assertEqual(titles(),expected)
        self.assertEqual(Shelf(self.root).open().book,self.book)
        dialog.search.setText("vol")
        self.assertEqual(titles(),expected[-3:])
        page = self.desk.control(action="library",query="VOL",offset=1,limit=2)
        self.assertEqual([b["title"] for b in page["books"]],expected[-2:])
        self.desk.open_book(MILTON.id)
        dialog.search.clear()
        dialog.reload()
        self.assertEqual(titles(),expected)
        self.assertEqual(self.shelf.lookup(),MILTON)

    def test_end_replays_without_losing_bookmarks(self):
        d = self.desk
        d.go(4,9960)
        mark = d.add_mark()
        d.play()
        self.device.consume()
        d.tick()
        self.assertTrue(d.control(action="library")["books"][0]["finished"])
        d.open_book(self.book.id)
        d.open_book(MILTON.id,True)
        self.assertEqual(d.out.cursor,0)
        self.assertTrue(d.out.playing)
        self.assertEqual(d.marks(),[mark])

    def test_paths_and_ids(self):
        for name in ("../elsewhere.vay","Second.txt","C:/book.vay","Second.vay:stream.vay"):
            with self.assertRaises(ValueError):
                self.shelf.add(name)
        self.assertFalse(validate(dict(action="openBook",book="Second.vay")))
        self.assertFalse(validate(dict(action="library",limit=12)))
        self.assertFalse(validate(dict(action="openBook",book=self.book.id,play=1)))
        self.assertFalse(validate(dict(action="library",path="other")))

    def test_index_uses_verified_source_and_expressive_scores(self):
        book = self.shelf.add("Third.vay")
        lib = self.shelf.open(book.id)
        text = "Ael 11 …"
        unit = Unit("p1.1",text,(Span(1,"abc",0,len(text)),),"One · number · …","One number")
        bad = Unit("p3.1","x☃",(Span(3,"abc",0,2),),"snow","Snow")
        doc = Book(book.id,"parallel",4,{unit.key:unit,bad.key:bad})
        with patch("Speech.book_player.import_book.open_book",return_value=doc):
            lib.index()
        self.assertEqual(lib.meta("pages"),4)
        self.assertEqual(lib.meta("blocked"),[1])
        self.assertEqual(lib.plan(0)["phrasing"]["mode"],"expressive")
        self.assertEqual(lib.plan(0)["writtenWidths"],[1,2])
        self.assertEqual(lib.rows()[0]["native"],text)
        self.assertEqual(len(lib.rows()[0]["words"]),2)
        info = dict(cues=[dict(native="one two three",sampleRange=[0,150])],writtenWidths=[1,2])
        guides = [dict(cue=0,sampleRange=[a,a+50]) for a in (0,50,100)]
        with patch("Speech.book_player.prepare.guides",return_value=guides):
            stamps = timing(info,pack(np.zeros(150,dtype="<i2")))
        self.assertEqual(stamps["ranges"],[[0,50],[50,150]])

    def test_work_boundaries_require_the_matching_collection(self):
        units = {}
        for page in (1,3):
            key = f"p{page}.1"
            units[key] = Unit(key,"Pel.",(Span(page,"abc",0,4),),"Act","Act")
        book = Book("a"*64,"parallel",4,units)
        manifest = self.root/"edition-manifest.json"
        data = dict(nativeSha256=book.sha256,pages=4,units=2,works=[
            dict(title="First",firstPage=1,lastPage=2,units=1),
            dict(title="Second",firstPage=3,lastPage=4,units=1)])
        manifest.write_text(dump(data),encoding="utf-8")
        mapped = collected_works(self.root,book)
        self.assertEqual([entry["chapter"] for entry,_ in mapped.values()],["First","Second"])
        manifest.write_text(dump(dict(data,nativeSha256="b"*64)),encoding="utf-8")
        self.assertEqual(collected_works(self.root,book),{})
        data["works"][0]["units"] = 2
        manifest.write_text(dump(data),encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"page range"):
            collected_works(self.root,book)

    def test_bible_references_and_historical_word_groups(self):
        book = self.shelf.add("Third.vay")
        lib = self.shelf.open(book.id)
        entries = [
            dict(reference="Genesis 3:19",chapter=3,verse=19,text="Mayemszarun thenget nel wematya.",
                 analysis="bread:a thou eat:fu.",gloss="Bread(acc.) · you(fam.sg.) · eat(fut.).",
                 source="Thou shalt eat bread."),
            dict(reference="Genesis 4:1",chapter=4,verse=1,text="Pel.",gloss="Child.",source="Child."),
            dict(reference="Exodus 1:1",chapter=1,verse=1,text="Pel.",gloss="Child.",source="Child.")]
        units = {}
        for page,e in zip((1,3,5),entries):
            key = f"p{page}.1"
            units[key] = Unit(key,e["text"],(Span(page,"native",0,len(e["text"])),),e["gloss"],e["source"])
        doc = Book(book.id,"parallel",6,units)
        folder = self.root/"Saves"
        ledger = folder/"complete-translation-ledger.json"
        manifest = folder/"edition-manifest.json"
        version = "0.10-kjv.285"
        def publish():
            ledger.write_bytes(dump(dict(version=version,units=entries)).encode())
            manifest.write_bytes(dump(dict(kind="frozen-historical-four-column",
                 version=version,sha256=book.id,pages=6,verses=3,
                 ledgerSha256=sha256(ledger.read_bytes()).hexdigest())).encode())
        publish()
        with patch("Speech.book_player.import_book.open_book",return_value=doc):
            lib.index()
        rows = lib.rows()
        self.assertEqual([r["chapter"] for r in rows],["Genesis 3","Genesis 4","Exodus 1"])
        self.assertEqual([r["verseReference"] for r in rows],[e["reference"] for e in entries])
        self.assertEqual([rows[0]["gloss"][slice(*w["glossRange"])] for w in rows[0]["words"]],
                         ["Bread(acc.)","Bread(acc.)","you(fam.sg.)","eat(fut.)."])
        self.desk.open_book(book.id)
        self.assertIn("Genesis 3:19",self.desk.folio.text())
        self.desk.choose(2)
        self.assertIn("Exodus 1:1",self.desk.folio.text())
        ledger.write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError,"Edition changed"):
            collected_works(folder,doc)
        entries[-1]["source"] = "Edited"
        publish()
        with self.assertRaisesRegex(ValueError,"Exodus 1:1"):
            collected_works(folder,doc)

    def test_contents_folios_keep_both_numbers_and_repair_an_old_index(self):
        book = self.shelf.add("Third.vay")
        lib = self.shelf.open(book.id)
        native = "1. Darvar\u2028nevrin 11   ·   ÑeÕ govis À1"
        gloss = "1. · Introduction\u2028source 13   ·   this book 121"
        source = "1. Introduction\u2028Source 13   ·   Edition 121"
        entry = Unit("p3.2",native,(Span(3,"abc",0,len(native)),),gloss,source)
        formula = Unit("p5.1","a · b",(Span(5,"def",0,5),),"a · b","a · b")
        doc = Book(book.id,"parallel",6,{entry.key:entry,formula.key:formula})
        with patch("Speech.book_player.import_book.open_book",return_value=doc) as read:
            with patch("Speech.book_player.import_book.FOLIOS",re.compile(r"(?!)")):
                lib.index()
            old = lib.meta("revision")
            self.assertEqual(lib.meta("blocked"),[0,1])
            self.assertIn("Unscored sign U+00B7",lib.plan(0)["blocked"])
            self.desk.open_book(book.id)
            self.desk.go(0,j=7)
            self.assertEqual(len(self.desk.tl.rows[0]["words"]),8)
            with patch("Speech.book_player.import_book.plan_for",side_effect=RuntimeError("interrupted")):
                with self.assertRaisesRegex(RuntimeError,"interrupted"):
                    lib.index()
            self.assertEqual(lib.meta("revision"),old)
            self.assertEqual(len(lib.status()["errors"]),2)
            lib.index()
            read.reset_mock()
            lib.index()
            read.assert_not_called()
        self.assertEqual(self.shelf.entries("Third")["books"][0]["page"],3)
        self.desk.poll()
        self.assertEqual(len(self.desk.tl.rows[0]["words"]),7)
        self.assertEqual(self.desk.location,(0,6))
        self.assertNotEqual(lib.meta("revision"),old)
        self.assertEqual(lib.meta("blocked"),[1])
        self.assertEqual(lib.status()["errors"],{1:lib.plan(1)["blocked"]})
        self.assertIn("Unscored sign U+00B7",lib.plan(1)["blocked"])
        row = lib.rows()[0]
        self.assertEqual((row["native"],row["gloss"],row["source"]),(native,gloss,source))
        self.assertEqual([native[slice(*w["nativeRange"])] for w in row["words"]],
                         ["1.","Darvar","nevrin","11   ·","ÑeÕ","govis","À1"])
        plan = lib.plan(0)
        self.assertEqual(plan["original"]["native"],native)
        self.assertEqual(plan["original"]["reading"],
                         f"{cardinal(1)}. Darvar: nevrin {cardinal(13)}, ÑeÕ govis {cardinal(121)}.")
        self.assertEqual(plan["writtenWidths"],[1,1,1,2,1,1,2])
        self.assertEqual(sum(plan["writtenWidths"]),sum(len(c["modelInput"].split()) for c in plan["cues"]))

    def test_dictionary_readings_keep_original_text_and_one_slot_per_written_word(self):
        from . import dictionary
        from .import_book import plan_for
        cases = [
            ("Kampeñi. Ly’Añin Añar.", "KampeÑi. Ly’AÑin AÑar."),
            ("Küprian, Püthōn, Āriōs, Hagiógrafa.", "Këprian, PëÓßn, Ärißs, Hagiografa."),
            ("Karolína Ričard Doroŧi Ŧweit Lankašir wït", "Karolina RiÑard DoroÕi Ôweit LankaÛir wit"),
            ("jÝam. den i embron rÇnÓ ÓÅtus Ýv’mç lßnun J j.",
             "jÝam. den i embron rÇnÓ ÓÅtus Ýv’mç lßnun jÝam, jÝam."),
        ]
        spec = dict(mode="expressive",light=[],accents=[],continuous=True)
        for native,expected in cases:
            unit = Unit("p9.1",native,(Span(9,"frame",0,len(native)),),"gloss","definition")
            words = written_words(unit,unit.gloss,True,"body")
            row = dict(key=unit.key,words=words)
            book = Book(dictionary.EDITION,"parallel",10,{unit.key:unit})
            plan = plan_for(self.other,book,row,spec)
            self.assertEqual(plan["original"]["native"],native)
            self.assertEqual(plan["original"]["reading"],expected)
            self.assertEqual(plan["writtenWidths"],[1]*len(words))
            self.assertEqual(plan["progressive"][unit.key]["source"],"definition")
        book.sha256 = self.book.id
        native = cases[0][0]
        unit = Unit("p9.1",native,(Span(9,"frame",0,len(native)),),"","")
        book.units[unit.key] = unit
        with self.assertRaisesRegex(ValueError,"Unscored sign U\\+00F1"):
            plan_for(self.other,book,dict(key=unit.key,words=written_words(unit,"",True,"body")),spec)

    def test_dictionary_directory_names_letters_and_reads_both_page_ranges_in_unta(self):
        native = "j. tonun 9, 298. lßnun 4267, 43Á6."
        unit = Unit("p3.1",native,(Span(3,"frame",0,len(native)),),
                    "j. headwords · 9–404. written forms · 7279–7482.",
                    "Headwords pp. 9–404. Written forms pp. 7279–7482.")
        words = written_words(unit,unit.gloss,True,"body")
        spoken,_,widths = reading(unit,dict(light=[],accents=[]),words,dictionary_edition=True)
        expected = f"jÝam. tonun {cardinal(9)}, {cardinal(404)}. lßnun {cardinal(7279)}, {cardinal(7482)}."
        self.assertEqual(spoken.text,expected)
        self.assertEqual((len(widths),sum(widths)),(7,len(expected.split())))
        self.assertEqual([native[slice(*w["nativeRange"])] for w in words],native.split())

    def test_voyage_repairs_speech_only_in_the_reviewed_editions(self):
        book = self.shelf.add("Third.vay")
        lib = self.shelf.open(book.id)
        cases = [
            ("ni Kampeñi i merlunor", "ni KampeÑi i merlunor"),
            ("Añin Garañina, Ly’Añin Añar Samñu Hokñu.", "AÑin GaraÑina, Ly’AÑin AÑar SamÑu HokÑu."),
            ("Karolína Ānjels, Doroŧi Ŧweit Lankašir.", "Karolina Änjels, DoroÕi Ôweit LankaÛir."),
            ("W. Dampir.", "wÝron Dampir."),
            ("W Salmon. A Helvet. J D, marven.", "wÝron Salmon. Åder Helvet. jÝam dßlus, marven."),
            ("rÇnÓ [ gimen’en ]?", "rÇnÓ (gimen’en?"),
        ]
        units = {}
        for i,(native,_) in enumerate(cases):
            page = 33+2*i
            key = f"p{page}.4"
            units[key] = Unit(key,native,(Span(page,"abc",0,len(native)),),"","")
        doc = Book(book.id,"parallel",44,units)
        with patch("Speech.book_player.import_book.open_book",return_value=doc) as read:
            lib.index()
            before = lib.rows()
            self.assertIn("Unscored sign U+00F1",lib.plan(0)["blocked"])
            self.assertNotIn("original",lib.plan(3))
            with patch("Speech.book_player.import_book.VOYAGE_EDITIONS",{book.id}):
                lib.index()
                read.reset_mock()
                lib.index()
                read.assert_not_called()
        self.assertEqual(lib.meta("blocked"),[])
        self.assertEqual(lib.status()["errors"],{})
        self.assertEqual(lib.rows(),before)
        for i,(native,expected) in enumerate(cases):
            plan = lib.plan(i)
            self.assertEqual(plan["original"]["native"],native)
            self.assertEqual(plan["recipe"]["reading"],expected)
            self.assertEqual(plan["writtenWidths"],[1]*len(before[i]["words"]))
        self.assertIn("ʧ",lib.plan(0)["cues"][0]["modelInput"])
        self.assertEqual(len(lib.plan(3)["cues"]),1)
        self.assertTrue(lib.plan(5)["cues"][-1]["modelInput"].endswith("?"))

    def test_leviathan_repairs_only_the_reviewed_readings_and_preserves_offsets(self):
        book = self.shelf.add("Third.vay")
        lib = self.shelf.open(book.id)
        cases = [
            ("Godolfín i Godolfínel.", "Godolphin · of · Godolphin(dat.).", "Godolfin i Godolfinel."),
            ("│ │   │ └─ Êers tarennir×,", "│ │   │ └─ By · number,", "Êers tarennir×,"),
            ("  ├─ 1. I hëthfçvenun", "  ├─ 1. · Of · consequence(pl.)", f"{cardinal(1)}. I hëthfçvenun"),
            ("Hagiógrafa Āriōs Püthōn Püthia Küriākē Chürch", "", "Hagiografa Ärißs PëÓßn PëÓia KëriÅk× ÐërÑ"),
            ("zi’1 Ývton zi’2 Ývton", "his-1 · letter · his-2 · letter",
             f"zi’{cardinal(1)} Ývton zi’{cardinal(2)} Ývton"),
        ]
        units = {}
        for page,(native,gloss,_) in zip([3,579,591,3231,3991],cases,strict=True):
            key = f"p{page}.1"
            units[key] = Unit(key,native,(Span(page,"abc",0,len(native)),),gloss,"Source")
        doc = Book(book.id,"parallel",3992,units)
        with patch("Speech.book_player.import_book.open_book",return_value=doc) as read:
            lib.index()
            self.assertEqual(lib.meta("blocked"),list(range(len(cases))))
            self.assertIn("Unscored sign U+00ED",lib.plan(0)["blocked"])
            with patch("Speech.book_player.import_book.LEVIATHAN_EDITIONS",{book.id}):
                lib.index()
                read.reset_mock()
                lib.index()
                read.assert_not_called()
        self.assertEqual(lib.meta("blocked"),[])
        self.assertEqual(lib.status()["errors"],{})
        rows = lib.rows()
        for i,(native,gloss,spoken) in enumerate(cases):
            row,plan = rows[i],lib.plan(i)
            self.assertEqual((row["native"],row["gloss"],row["source"]),(native,gloss,"Source"))
            self.assertEqual(plan["original"]["native"],native)
            self.assertEqual(plan["recipe"]["reading"],spoken)
            self.assertEqual(plan["writtenWidths"],[1]*len(row["words"]))
            self.assertEqual(len(row["words"]),len(spoken.split()))
        words = rows[1]["words"]
        self.assertTrue(words[0]["sentence"])
        self.assertEqual([rows[1]["native"][slice(*w["nativeRange"])] for w in words],["Êers","tarennir×,"])
        self.assertEqual([rows[1]["gloss"][slice(*w["glossRange"])] for w in words],["By","number,"])
        self.assertEqual([g["pauseMs"] for g in lib.plan(4)["cues"][0]["cliticGroups"]],[0,0])

    def test_leviathan_epistle_highlight_survives_a_later_shared_gloss(self):
        book = self.shelf.add("Third.vay")
        lib = self.shelf.open(book.id)
        native = "zi’1 Ývton zethnilfarim’na sßlum"
        gloss = "his-1 · letter · Antichrist"
        unit = Unit("p4047.1",native,(Span(4047,"abc",0,len(native)),),gloss,"his 1 Epist. Antichrist")
        doc = Book(book.id,"parallel",4048,{unit.key:unit})
        with patch("Speech.book_player.import_book.open_book",return_value=doc), \
             patch("Speech.book_player.import_book.LEVIATHAN_EDITIONS",{book.id}):
            lib.index()
            plan = lib.plan(0)
            row, = lib.rows()
            self.assertEqual([gloss[slice(*w["glossRange"])] for w in row["words"]],
                             ["his-1","letter","Antichrist","Antichrist"])
            self.assertEqual(lib.plan(0),plan)
        self.assertTrue(all(w["glossRange"] is None for w in lib.rows()[0]["words"]))

    def test_leviathan_letter_pairs_only_matching_foldout_text(self):
        name = "Leviathan - Letter Print Edition"
        folder = self.root/"Saves"/name
        folder.mkdir()
        (folder/"Leviathan.vay").write_bytes(b"letter")
        book = self.shelf.add(name+"/Leviathan.vay")
        lib = self.shelf.open(book.id)
        other = self.root/"Saves/Leviathan - Four-Column Progressive Edition"
        (other/"Working").mkdir(parents=True)
        (other/"Parallel.vay").write_bytes(b"parallel")
        entries = [dict(id=key,text="Êers tarennir×,",tableId="knowledge-foldout",chapter="Chapter 9")
                   for key in ("number","edited")]
        (other/"Working/ledger.json").write_bytes(dump(dict(units=entries)).encode())
        letter = {e["id"]:Unit(e["id"],e["text"],(Span(59,"abc",0,len(e["text"])),)) for e in entries}
        parallel = {}
        for i,text in enumerate(("│ └─ Êers tarennir×,","│ └─ Êers lßn,")):
            key = f"p579.{i+1}"
            parallel[key] = Unit(key,text,(Span(579,"xyz",0,len(text)),),"│ └─ By · number,","│ └─ By Number,")
        with patch("Speech.book_player.import_book.ROOT",self.root), \
             patch("Speech.book_player.import_book.LEVIATHAN_EDITIONS",{book.id}), \
             patch("Speech.book_player.import_book.open_book",side_effect=[
                 Book(book.id,"letter",472,letter),Book("parallel","parallel",5202,parallel)]):
            lib.index()
        first,second = lib.rows()
        self.assertEqual(first["progressive"],dict(page=579,unit="p579.1"))
        self.assertEqual(first["gloss"][slice(*first["words"][0]["glossRange"])],"By")
        self.assertIsNone(second["progressive"])

    def test_idiom_english_highlight_in_grouped_view(self):
        from . import idioms
        from .import_book import IDIOM_EDITION, passages
        from .study import Study

        def passage(key,text,gloss,source):
            return Unit(key,text,(Span(1,"abc",0,len(text)),),gloss,source)

        units = [
            passage("p1.1","Govis i marjoÙun i giktenv×’en","Book · of · way(pl.) · of · speak(inf.)",
                    "Vayrshemon Idiom Inventory"),
            passage("p1.2","MarjoÙun i giktenv×’en grem ilna’mç Ñet n×Ûem kojowya. "
                    "Elen glÉstvoren ezna ni åv glÉstowya. NorÓaintßfÉben neks govisyëlet i elen gur glÉstowya.",
                    "Way(pl.) · of · speak(inf.) · about · same(mod.) · thing · together · stand(prs.). · "
                    "Each · example · meaning · in · use · show(prs.). · List · first · page · of · each · "
                    "group · show(prs.).","Expressions about the same subject appear together. Each example "
                    "shows how an expression is used. The subject guide gives the opening page of each group."),
            passage("p1.3","Kinem etni ÓÅtus trembÅrun · 9","Space · between · two · hand(pl.) · 9",
                    "The distance between two hands · 9"),
            passage("p1.4","Pel. Vorel.","Child. · Side.","A child. A different expression."),
        ]
        book = Book(IDIOM_EDITION,"parallel",2,{u.key:u for u in units})
        rows = idioms.attach(passages(self.root,book))
        tl = Timeline(rows)
        tl.load({i:dict(length=3000,ranges=[[j*100,j*100+90] for j in range(len(r["words"]))])
                 for i,r in enumerate(rows)})
        study = Study()
        self.addCleanup(study.close)
        def selection(i,j):
            study.show_at(tl,i,tl.sample((i,j)))
            marks = [cell.extraSelections() for cell in study.cells]
            return [m[0].cursor.selectedText() if m else None for m in marks]
        self.assertEqual(selection(1,14),["NorÓaintßfÉben"]*2+["List","subject guide"])
        self.assertEqual([selection(1,j)[3] for j in (13,15,20)],["shows","opening","gives"])
        self.assertEqual(selection(2,0)[3],"distance")
        self.assertEqual(selection(2,4),["9"]*4)
        self.assertEqual(selection(3,1)[3],"A different expression.")
        self.assertIsNone(study.current["sourceRange"])
        self.assertEqual(selection(1,14)[3],"subject guide")
        study.show_at(tl,1,tl.sample((1,14))+95)
        self.assertFalse(any(cell.extraSelections() for cell in study.cells))

    def test_idiom_shared_words_and_repeated_definition(self):
        from . import idioms
        from .import_book import IDIOM_EDITION, passages
        native = "Pel: Ma sßlum Pel. Vorel."
        gloss = "Child: No · person · child. · Side."
        source = "Child — Nobody saw the child. A different expression. (Chapter 1)"
        unit = Unit("p15.1",native,(Span(15,"abc",0,len(native)),),gloss,source)
        book = Book(IDIOM_EDITION,"parallel",16,{unit.key:unit})
        row, = idioms.attach(passages(self.root,book))
        self.assertEqual([source[slice(*s)] if s else None for s in row["sourceRanges"]],
                         ["Child","Nobody","Nobody","child",None])
        self.assertEqual(source[slice(*row["words"][-1]["sourceContext"])],"A different expression.")

    def test_idiom_guide_repairs_only_the_reviewed_edition(self):
        book = self.shelf.add("Third.vay")
        lib = self.shelf.open(book.id)
        units = {}
        for page,text,gloss,source in [
                (1,"Thiril thirav · 17","Net · 19","The net · 19"),
                (19,"Thiril thirav","Net","The net"),
                (21,"yël shalinsilen: Pel.","bench: Child.","Bench — Child."),
                (23,"a · b","a · b","a · b")]:
            key = f"p{page}.1"
            units[key] = Unit(key,text,(Span(page,"abc",0,len(text)),),gloss,source)
        doc = Book(book.id,"parallel",24,units)
        with patch("Speech.book_player.import_book.open_book",return_value=doc) as read:
            lib.index()
            self.assertEqual(lib.meta("blocked"),[0,3])
            self.assertIn("Unscored sign U+00B7",lib.plan(0)["blocked"])
            with patch("Speech.book_player.import_book.IDIOM_EDITION",book.id):
                lib.index()
                read.reset_mock()
                lib.index()
                read.assert_not_called()
        self.assertEqual(lib.meta("blocked"),[3])
        self.assertEqual(lib.status()["errors"],{3:lib.plan(3)["blocked"]})
        rows = lib.rows()
        self.assertEqual(rows[1]["chapter"],"The net")
        self.assertEqual([r["native"] for r in rows],[u.text for u in units.values()])
        self.assertEqual([rows[0]["native"][slice(*w["nativeRange"])] for w in rows[0]["words"]],
                         ["Thiril","thirav ·","17"])
        for row,expected in [(rows[0],["Net","Net","19"]),(rows[2],["bench","bench","Child."])]:
            self.assertEqual([row["gloss"][slice(*w["glossRange"])] for w in row["words"]],expected)
        self.assertEqual(lib.plan(0)["original"]["reading"],f"Thiril thirav, {cardinal(19)}.")
        self.assertEqual(lib.plan(0)["writtenWidths"],[1,1,2])

    def test_grammar_repair_preserves_reference_and_quantity_slots(self):
        book = self.shelf.add("Third.vay")
        lib = self.shelf.open(book.id)
        units = {}
        for page,text,gloss,source in [
                (1,"1. Darvar · 17","1. opening · 19","1. Opening · 19"),
                (19,"1. Darvar","1. opening","1. Opening"),
                (21,"rá · ráget · ráel","I · me · to me","Pronouns"),
                (23,"1:6 0:4get 1get 100’tha","3/2 · 1/3(acc.) · 1(acc.) · 144(abl.)","Calculation"),
                (25,"K k","kēhta (Maxima, Minima)","Chart reading K, k."),
                (27,"fßlemÑã bÅrum · 0:4","one third · one third","One third.")]:
            key = f"p{page}.1"
            units[key] = Unit(key,text,(Span(page,"abc",0,len(text)),),gloss,source)
        doc = Book(book.id,"parallel",28,units)
        with patch("Speech.book_player.import_book.open_book",return_value=doc) as read:
            lib.index()
            old = lib.meta("revision")
            self.assertEqual(lib.meta("blocked"),[0,2,3,5])
            with patch("Speech.book_player.import_book.GRAMMAR_EDITIONS",{book.id}):
                lib.index()
                self.assertNotEqual(lib.meta("revision"),old)
                read.reset_mock()
                lib.index()
                read.assert_not_called()
        self.assertFalse(lib.status()["errors"])
        self.assertFalse(lib.meta("blocked"))
        rows = lib.rows()
        self.assertEqual([r["native"] for r in rows],[u.text for u in units.values()])
        self.assertEqual([r["chapter"] for r in rows],["Opening"]+["1. Opening"]*5)
        for row in rows:
            self.assertNotIn("·",[row["native"][slice(*w["nativeRange"])] for w in row["words"]])
        self.assertEqual([rows[0]["gloss"][slice(*w["glossRange"])] for w in rows[0]["words"]],
                         ["1.","opening","19"])
        self.assertEqual(lib.plan(0)["original"]["reading"],f"{cardinal(1)}. Darvar, {cardinal(19)}.")
        self.assertEqual(lib.plan(0)["writtenWidths"],[1,1,2])
        self.assertEqual(lib.plan(2)["original"]["reading"],"rá, ráget, ráel.")
        self.assertEqual(lib.plan(2)["writtenWidths"],[1,1,1])
        half = spoken_quantity(3,"fraction",2)["form"]
        third = spoken_quantity(1,"fraction",3)["form"]
        self.assertEqual(lib.plan(3)["original"]["reading"],
                         f"{half} {third}get {cardinal(1)}get {cardinal(144)}’tha")
        self.assertEqual(lib.plan(3)["writtenWidths"],[2,2,1,2])
        self.assertEqual(lib.plan(4)["original"]["reading"],"k×hta, k×hta.")
        self.assertEqual(lib.plan(4)["writtenWidths"],[1,1])
        self.assertEqual(lib.plan(5)["original"]["reading"],f"{third}, {third}.")
        self.assertEqual(rows[5]["words"][0]["glossRange"],rows[5]["words"][1]["glossRange"])
        self.assertNotEqual(rows[5]["words"][0]["glossRange"],rows[5]["words"][2]["glossRange"])

    def test_separator_repair_leaves_recorded_revisions_alone(self):
        book = self.shelf.add("Third.vay")
        lib = self.shelf.open(book.id)
        unit = Unit("p1.1","a · b",(Span(1,"abc",0,5),),"a · b","a · b")
        good = Unit("p3.1","Pel.",(Span(3,"abc",0,4),),"child","child")
        doc = Book(book.id,"parallel",4,{unit.key:unit,good.key:good})
        with patch("Speech.book_player.import_book.open_book",return_value=doc):
            lib.index()
        old = lib.meta("revision")
        lib.save(1,(dict(length=200,ranges=[[0,200]],trim=0),"wav","receipt"))
        mark = lib.bookmark(1,12)
        with patch("Speech.book_player.import_book.GRAMMAR_EDITIONS",{book.id}):
            lib.index()
        self.assertEqual(lib.meta("revision"),old)
        self.assertEqual(lib.meta("blocked"),[0])
        self.assertEqual(lib.bookmarks(),[mark])

    def test_whole_fraction_highlights_follow_the_spoken_quantity(self):
        native = "1 threnin tha 5 ilmem threnin’tha 0:2get çzte. 1 threnin tha 26 ilmem threnin dlenÛeminowya."
        gloss = "1/5(abl.) · 1/6(acc.) · take(imp.). · 1/30 · remain(prs.)."
        source = "1/5 − 1/6 = 1/30 (decimal values)."
        unit = Unit("p1.1",native,(Span(1,"abc",0,len(native)),),gloss,source)
        words = written_words(unit,gloss,True,"body",grammar=True)
        row = dict(native=native,gloss=gloss,source=source,words=words,chapter="Opening")
        timeline = Timeline([row])
        timeline.load({0:dict(length=1500,ranges=[[100*j,100*j+95] for j in range(15)])})
        estimates = timeline.display(0)["wordEstimates"]
        self.assertEqual([source[slice(*w["sourceRange"])] if w["sourceRange"] else None for w in estimates],
                         ["1/5"]*6+["1/6",None]+["1/30"]*6+[None])
        self.assertEqual(gloss[slice(*estimates[6]["glossRange"])],"1/6(acc.)")
        self.assertTrue(all(w["glossRange"] is None for w in words))

    def test_compressed_chapters_require_matching_native_words(self):
        book = self.shelf.add("Third.vay")
        lib = self.shelf.open(book.id)
        units = {}
        for page,text in [(1,"Darvar"),(3,"Pel."),(5,"Hçnvar")]:
            key = f"p{page}.1"
            units[key] = Unit(key,text,(Span(page,"abc",0,len(text)),),"","")
        doc = Book(book.id,"parallel",6,units)
        ledger = self.root/"Saves/Working/ledger.json.gz"
        ledger.parent.mkdir()
        entries = [dict(chapter="Chapter 1",text="Darvar"),dict(chapter="Mismatch",text="Edited"),
                   dict(chapter="Chapter 2",text="Hçnvar")]
        ledger.write_bytes(gzip.compress(dump(dict(units=entries)).encode()))
        with patch("Speech.book_player.import_book.ROOT",self.root), \
             patch("Speech.book_player.import_book.open_book",return_value=doc):
            lib.index()
        self.assertEqual([r["chapter"] for r in lib.rows()],["Chapter 1","Chapter 1","Chapter 2"])

    def test_spoken_punctuation_keeps_the_written_anchors(self):
        for native,expected,gloss in [
            ("[ Ðarmian ]: Pel.","(Ðarmian: Pel.",""),
            ("Titinius / Mesala:","Titinius, Mesala:",""),
            ("wït wç.","wit wç.","Owl call."),
            ("wït wç.","wït wç.","Another gloss")]:
            unit = Unit("p1.1",native,(Span(1,"abc",0,len(native)),),gloss,"")
            words = written_words(unit,gloss,True,"body")
            spoken,_,_ = reading(unit,dict(light=[],accents=[]),words)
            self.assertEqual(spoken.text,expected)
            self.assertEqual(len(words),2)
            self.assertEqual(" ".join(native[slice(*w["nativeRange"])] for w in words),native)
