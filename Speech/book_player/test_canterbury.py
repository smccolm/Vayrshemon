"""Check the study columns without opening a speaker or writing listening state."""
from contextlib import closing
import gzip
import json
import os
import re
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication

from . import canterbury, english
from .library import Audiobook, HOME, Library
from .study import Study, group_text, passage_group
from .timeline import Timeline

BOOK = Audiobook(canterbury.EDITION,"The Canterbury Tales","")
CACHE = HOME/"books"/BOOK.id/"expressive-v1"/"performance.sqlite3"


def passage(native,gloss,source):
    words = [dict(nativeRange=list(m.span()),glossRange=None,page=15,sentence=i==0)
             for i,m in enumerate(re.finditer(r"\S+",native))]
    return dict(chapter="Group A",kind="verse",progressive=None,
                native=native,gloss=gloss,source=source,words=words)


class TestCanterbury(unittest.TestCase):
    def test_page_15_source_selection(self):
        # Neighbouring lines use the same spelling for a verb and an adjective.
        rows = [
            passage("prodna’mç prodfÅw’mç sëvenn×nenget t×yßbßkeldeÛon’en,",
                    "holy(mod.) · blessed(mod.) · martyr(acc.) · seek(inf.),",
                    "The holy blisful martir for to seke,"),
            passage("falib zemget m×sowfu, vin zem mur r×izya.",
                    "who · they(pl.)(acc.) · help(prs.pf.), · when · they(pl.) · ill · be(pst.).",
                    "That hem hath holpen, whan that they were seke."),
        ]
        with gzip.open(canterbury.INDEX,"rt",encoding="utf8") as stream:
            index = json.load(stream)
        self.assertEqual(index["edition"],BOOK.id)
        self.assertEqual(len(index["passages"]),21028)
        for row,record in zip(rows,index["passages"][77:79],strict=True):
            self.assertTrue(canterbury.apply_row(row,record))
        tl = Timeline(rows)
        tl.load({i:dict(length=1000,ranges=[[100*j,100*j+90] for j in range(len(r["words"]))])
                 for i,r in enumerate(rows)})
        app = QApplication.instance() or QApplication([])
        study = Study()
        self.addCleanup(study.close)
        study.resize(1600,450)
        study.show()
        app.processEvents()

        def selection(i,j):
            study.show_at(tl,i,tl.sample((i,j))+50)
            mark, = study.cells[3].extraSelections()
            self.assertEqual(mark.format.background().color().name(),"#ccebdd")
            return mark.cursor.selectedText(),mark.cursor.selectionStart()

        first = selection(0,3)
        self.assertEqual(first[0],"seke")
        self.assertEqual([selection(1,j)[0] for j in range(7)],
                         ["That","hem","holpen","whan","they","seke","were"])
        self.assertGreater(selection(1,5)[1],first[1])
        self.assertEqual(selection(1,2)[0],"holpen")
        self.assertTrue(all(cell.extraSelections() for cell in study.cells))
        study.show_at(tl,1,tl.sample((1,2))+90)
        self.assertFalse(any(cell.extraSelections() for cell in study.cells))
        self.assertEqual(selection(0,3),first)

    def test_shared_gloss_punctuation_and_stale_text(self):
        r = passage("a b c","April · — · in","in Aprille")
        digest = canterbury.signature(r["native"],r["gloss"],r["source"])
        record = [digest,[1,None,0],[2,0,1]]
        self.assertFalse(canterbury.apply_row(dict(r,source="in March"),record))
        self.assertFalse(canterbury.apply_row(r,[digest,[1,None,2],[2,0,1]]))
        self.assertTrue(all(w["glossRange"] is None for w in r["words"]))
        self.assertTrue(canterbury.apply_row(r,record))
        self.assertEqual(english.align(r),[[3,10],[3,10],[0,2]])
        self.assertEqual([w["glossRange"] for w in r["words"]],[[0,5],[0,5],[12,14]])

    def test_previous_line_requires_verified_context(self):
        a = passage("a","now","Iamque post aspera gentis")
        b = passage("b c","battle · after","Prelia, laurigero")
        record = [canterbury.signature(b["native"],b["gloss"],b["source"]),[0,-3],None]
        self.assertFalse(canterbury.apply_row(b,record,dict(a,chapter="Earlier")))
        self.assertTrue(canterbury.apply_row(b,record,a))
        tl = Timeline([a,b])
        tl.load({0:dict(length=100,ranges=[[0,90]]),1:dict(length=200,ranges=[[0,90],[100,180]])})
        self.assertIsNone(tl.display(1,include_lead=False)["wordEstimates"][1]["sourceRange"])
        merged,_ = group_text(tl,passage_group(tl,1))
        self.assertEqual(merged["source"],a["source"]+"\n"+b["source"])
        self.assertEqual(merged["source"][slice(*merged["wordEstimates"][-1]["sourceRange"])],"post")

    def test_missing_display_index_uses_general_matching(self):
        r = passage("a","help","help")
        with patch.object(canterbury,"INDEX",canterbury.INDEX.with_suffix(".missing")):
            with self.assertWarns(UserWarning):
                canterbury.attach([r])
        self.assertEqual(english.align(r),[[0,4]])

    @unittest.skipUnless(CACHE.is_file(),"Import the Canterbury four-column edition first")
    def test_cached_study_groups(self):
        with closing(sqlite3.connect(CACHE.resolve().as_uri()+"?mode=ro",uri=True)) as db:
            rows = [json.loads(s) for s, in db.execute("SELECT row FROM scores ORDER BY id")]
            ready = {i:json.loads(s) for i,s in db.execute("SELECT id,timing FROM audio")}
        if len(rows)!=21028:
            self.skipTest("The book has not finished indexing")
        with TemporaryDirectory() as home:
            lib = Library(home,book=BOOK)
            with patch.object(lib,"scored_rows",return_value=rows):
                tl = Timeline(lib.rows())
        self.assertTrue(all("sourceRanges" in r for r in rows))
        self.assertTrue(all(w["glossRange"] for r in rows for w in r["words"]))
        self.assertEqual(len(tl.units["Word"]),173594)
        # Use the real word clock wherever audio has been prepared.
        for i,r in enumerate(rows):
            if i not in ready:
                times = [[j,j+1] for j in range(len(r["words"]))]
                ready[i] = dict(length=len(times),ranges=times)
        tl.load(ready)
        covered = 0
        for i in range(len(rows)):
            group = passage_group(tl,i)
            if i!=group.start:
                continue
            merged,_ = group_text(tl,group)
            self.assertEqual(merged["source"],"\n".join(rows[j]["source"] for j in group))
            words = iter(merged["wordEstimates"])
            for j in group:
                single = tl.display(j)
                self.assertEqual(len(single["wordEstimates"]),len(rows[j]["words"]))
                for word in single["wordEstimates"]:
                    display = next(words)
                    self.assertEqual(display["sampleRange"],word["sampleRange"])
                    a,b = word["sourceRange"],display["sourceRange"]
                    if a is None:
                        self.assertIsNone(b)
                        continue
                    source = single["source"][slice(*a)]
                    self.assertTrue(canterbury.TOKEN.fullmatch(source))
                    self.assertEqual(merged["source"][slice(*b)],source)
                    covered += 1
            self.assertIsNone(next(words,None))
        self.assertEqual(covered,173584)
