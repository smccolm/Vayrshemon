"""Precision listening tests. Use scratch storage and a silent output."""
import json
import os
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from ..voice import RATE, LOCAL
from .api import Engine
from .charts import spectral_db, frame, pixel
from .playback import Output
from .ranges import cue_at
from .sound import unpack_wav
from .__main__ import dispatch

os.environ.setdefault("QT_QPA_PLATFORM","offscreen")


class Silent(Output):
    def play(self,start=None,end=None,*,clip=None):
        self.cursor = self.start = self.cursor if start is None else start
        self.end = len(self.pcm) if end is None else end


class RangeTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.api = Engine(tmp.name)
        self.call = self.api.call
        self.args = dict(take="door",sampleRange=[42240,43920])
        self.pcm = unpack_wav(self.api.store.take("door")[1])

    def test_report_survives_reopen_and_mcp(self):
        result = dispatch(self.api,dict(jsonrpc="2.0",method="tools/call",
            params={"name":"speech_report","arguments":dict(self.args,note="A little hiss in rēowya")}))
        saved = json.loads(result["content"][0]["text"])
        self.assertEqual(saved["selection"]["sampleRange"],self.args["sampleRange"])
        self.assertEqual(saved["selection"]["wordEstimates"][0]["word"],"rēowya")
        self.assertEqual(saved["selection"]["durationMs"],70)
        self.assertEqual(saved["selection"]["pcmSha256"],sha256(self.pcm[42240:43920].tobytes()).hexdigest())
        other = Engine(self.api.store.folder)
        review = other.call("review",dict(issue=saved["issue"],version=1))
        self.assertEqual(review["report"],saved)
        self.assertEqual(review["suggestion"]["detail"]["sampleRange"],self.args["sampleRange"])
        self.assertEqual(saved["cue"],0)
        self.assertEqual(saved["position"],42240)
        self.assertEqual(saved["anchor"]["sampleRange"],[4800,58050])
        second = self.call("report",dict(take="door",sampleRange=[263520,265440],note="Return"))
        self.assertEqual(second["cue"],3)
        self.assertEqual(second["selection"]["wordEstimates"][0]["word"],"rēowya")
        self.assertNotEqual(second["anchor"]["unit"],saved["anchor"]["unit"])

    def test_cues_at_range_edges(self):
        info = self.api.store.manifest("door-clear")
        first,second,third,_ = [c["sampleRange"] for c in info["cues"]]
        start = second[0]-1
        self.assertEqual(cue_at(info,start),0)
        self.assertEqual(cue_at(info,start,[first[1],second[0]]),0)
        self.assertEqual(cue_at(info,start,[first[1],second[0]+1]),1)
        # A real piece of the first phrase is still in the range.
        self.assertEqual(cue_at(info,start,[first[1]-1,second[0]+1]),0)
        span = [start,third[0]]
        self.assertEqual(cue_at(info,third[0],span),1)
        self.assertEqual(cue_at(info,third[0]+1,span),2)
        self.assertEqual(cue_at(info,third[0],[start,third[1]]),2)

    def test_boundaries_and_gaps(self):
        for pair in [[0,0],[5,4],[-1,1],[1,len(self.pcm)+1],[10.0,13],[True,12],[3]]:
            for method in ("report","detail"):
                kw = dict(take="door",sampleRange=pair)
                if method=="report":
                    kw["note"] = "Bad selection"
                with self.subTest(pair=pair,method=method),self.assertRaises(ValueError):
                    self.call(method,kw)
        with self.assertRaises(ValueError):
            self.call("report",dict(self.args,expectedAudio="changed",note="Stale"))
        with self.assertRaises(ValueError):
            self.call("report",dict(self.args,position=43920,note="End is exclusive"))
        self.assertFalse(self.call("issues"))
        for a,b,indices in [(0,1,[]),(4800,4801,[0]),(58050,69090,[]),
                            (58049,69091,[0,1]),(len(self.pcm)-1,len(self.pcm),[])]:
            row = self.call("report",dict(take="door",sampleRange=[a,b],note="Test boundary"))
            self.assertEqual(row["selection"]["cues"],indices)
            self.assertEqual(row["selection"]["samples"],b-a)

    def test_observation_does_not_apply_an_automatic_phrase_edit(self):
        row = self.call("report",dict(self.args,note="Too loud"))
        ticket = dict(issue=row["issue"],version=1)
        self.assertTrue(self.call("propose",ticket)["needsAgent"])
        self.assertEqual(self.api.store.issue(row["issue"]),row)
        request = dict(ticket,patch={"gainDb":-1},reason="Lower the whole phrase")
        with self.assertRaisesRegex(ValueError,"scope"):
            self.call("propose",request)
        change = self.call("propose",dict(request,scope="phrase"))
        self.assertEqual(change["selection"],row["selection"])
        self.assertEqual(change["status"],"preview")
        self.assertEqual(self.call("detail",dict(take=change["candidate"]))["wordEstimates"][2]["word"],"rēowya")
        cross = self.call("report",dict(take="door",sampleRange=[58049,69091],note="Pause"))
        with self.assertRaisesRegex(ValueError,"single cue"):
            self.call("propose",dict(request,issue=cross["issue"],scope="phrase"))

    def test_spectrum_and_export(self):
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        tone = np.rint(18000*np.sin(2*np.pi*1500*np.arange(RATE)/RATE)).astype("<i2")
        for window in [4,10,36]:
            db = spectral_db(tone,[1000,20000],100,window)
            self.assertTrue(np.isfinite(db).all())
            self.assertTrue(np.all(db.argmax(axis=1)*12000/(db.shape[1]-1)==1500))
        result = self.call("detail",dict(self.args,export=True,viewRange=[35000,50000]))
        paths = {k:Path(v) for k,v in result["files"].items()}
        self.assertEqual(paths["png"].read_bytes()[:8],b"\x89PNG\r\n\x1a\n")
        self.assertTrue(np.array_equal(unpack_wav(paths["wav"].read_bytes()),self.pcm[42240:43920]))
        self.assertTrue(np.array_equal(unpack_wav(paths["context.wav"].read_bytes()),self.pcm[37920:48240]))
        self.assertEqual(json.loads(paths["json"].read_bytes())["selection"],result["selection"])
        self.assertEqual(result,self.call("detail",dict(self.args,export=True,viewRange=[35000,50000])))
        with self.assertRaises(ValueError):
            self.call("detail",dict(self.args,export=True,viewRange=[1,100]))

    def test_word_scope_limits(self):
        from .rehearsal import door_word_preview
        from .sound import replace_word
        row = self.call("report",dict(self.args,note="Check the transition"))
        args = dict(door_word_preview(),issue=row["issue"],version=1)
        for bad in [dict(synthesisStart=None),dict(patch={"gainDb":-2}),
                    dict(score={"phones":"ɑ ˈeɪɛlmjuː ɹˈiːjowjɑ."}),dict(scope="phrase")]:
            with self.assertRaises(ValueError):
                self.call("propose",dict(args,**bad))
        cross = self.call("report",dict(take="door",sampleRange=[35000,37700],note="Between words"))
        with self.assertRaisesRegex(ValueError,"one word"):
            self.call("propose",dict(args,issue=cross["issue"]))
        with self.assertRaisesRegex(ValueError,"touched"):
            self.call("propose",dict(args,issue=cross["issue"],wordIndex=0))
        raw = self.api.store.take("door")[1]
        with self.assertRaisesRegex(ValueError,"too loud"):
            replace_word(raw,[36595,58050],np.ones(RATE),0,True)
        self.assertEqual(self.api.store.issue(row["issue"]),row)

    def test_corrected_study(self):
        from scipy.signal import butter,sosfilt
        self.call("verify",dict(take="door-corrected"))
        info,raw = self.api.store.take("door-corrected")
        y = unpack_wav(raw)
        words = [w for w in self.call("detail",dict(take="door-corrected"))["wordEstimates"]
                 if w["word"]=="rēowya"]
        self.assertEqual([w["cue"] for w in words],[0,3])
        self.assertEqual([w["modelInput"] for w in words],["ɹˈiːjowjɑ."]*2)
        self.assertEqual([w["sampleRange"] for w in words],[[36595,58050],[256572,280859]])
        self.assertNotEqual(*[x["measurements"]["after"]["pcmSha256"] for x in info["wordRepairs"]])
        band = butter(6,5000,btype="highpass",fs=RATE,output="sos")
        before,after = (sosfilt(band,pcm) for pcm in (self.pcm,y))
        for a,b in [(36572,37714),(42276,44050),(256572,258572),(263520,265440)]:
            self.assertLess(np.linalg.norm(after[a:b]),.35*np.linalg.norm(before[a:b]))

    @unittest.skipUnless((LOCAL/"voice"/"model.onnx").exists(),"Requires acoustic model")
    def test_word_comparison(self):
        from scipy.signal import butter,sosfilt
        from PySide6.QtWidgets import QApplication
        from .desktop import Desk
        from .rehearsal import door_word_preview
        ids = []
        marks = [[36720,38280],[42240,43920],[36572,37714]]
        for span in marks:
            issue = self.call("report",dict(take="door",sampleRange=span,note="Check this sound"))
            args = dict(door_word_preview(),issue=issue["issue"],version=1)
            if len(issue["selection"]["wordEstimates"])>1:
                args["wordIndex"] = 2
            row = self.call("propose",args)
            ids.append(row["candidate"])
            self.assertEqual(row["status"],"preview")
            self.assertEqual(row["selection"]["sampleRange"],span)
        self.assertEqual(len(set(ids)),1)
        key = dict(take=ids[0])
        self.call("verify",key)
        before = self.call("detail",dict(take="door"))["wordEstimates"]
        after = self.call("detail",key)["wordEstimates"]
        self.assertEqual([w["sampleRange"] for w in after],[w["sampleRange"] for w in before])
        self.assertEqual(after[2]["modelInput"],"ɹˈiːjowjɑ.")
        x = self.pcm
        y = unpack_wav(self.api.store.take(ids[0])[1])
        a,b = before[2]["sampleRange"]
        self.assertTrue(np.array_equal(x[:a],y[:a]) and np.array_equal(x[b:],y[b:]))
        # Both marked bursts lose high-frequency energy. A listening check still matters.
        high = butter(6,5000,btype="highpass",fs=RATE,output="sos")
        for start,end in marks:
            energy = lambda v: np.linalg.norm(sosfilt(high,v)[start:end])
            self.assertLess(energy(y),.25*energy(x))
        app = QApplication.instance() or QApplication([])
        w = Desk(self.api,Silent())
        self.addCleanup(w.close)
        w.show()
        w.control("select",issue=issue["issue"])
        app.processEvents()
        self.assertTrue(w.in_detail() and w.word_a.isVisible() and w.word_b.isVisible())
        for button,take in ((w.word_b,ids[0]),(w.word_a,"door")):
            button.click()
            self.assertEqual(w.info["take"],take)
            self.assertEqual(w.precision.plot.span,[a,b])
            self.assertEqual((w.out.start,w.out.end),(a-4320,b+4320))
        w.control("detail",cue=3)
        self.assertFalse(w.word_b.isVisible())

    def test_local_burst_and_progressive_desk(self):
        from PySide6.QtWidgets import QApplication
        from PySide6.QtCore import Qt,QPoint
        from PySide6.QtTest import QTest
        from scipy.signal import butter,sosfilt
        from .desktop import Desk
        from .rehearsal import then_preview
        mark = [161276,169969]
        issue = self.call("report",dict(take="door-corrected",sampleRange=mark,note="Check then"))
        args = dict(then_preview(),issue=issue["issue"],version=1)
        for bad in (dict(scope="phrase"),dict(patch={"gainDb":-1}),dict(reason=" "),
                    dict(deEss=dict(args["deEss"],sampleRange=[161275,163000])),
                    dict(deEss=dict(args["deEss"],sampleRange=[161276,161300])),
                    dict(deEss=dict(args["deEss"],cutoffHz=12000))):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.call("propose",dict(args,**bad))
        self.assertEqual(self.api.store.issue(issue["issue"]),issue)
        preview = self.call("propose",args)
        self.call("verify",dict(take=preview["candidate"]))
        pair = self.call("compare",dict(issue=issue["issue"]))
        self.assertEqual(pair["ranges"][0],pair["ranges"][1])
        old,new = [unpack_wav(self.api.store.take(pair[k])[1]) for k in ("original","candidate")]
        self.assertTrue(np.array_equal(new,unpack_wav(self.api.store.take("door-clear")[1])))
        a,b = args["deEss"]["sampleRange"]
        self.assertTrue(np.array_equal(old[:a+1],new[:a+1]) and np.array_equal(old[b-1:],new[b-1:]))
        high = butter(6,5400,btype="highpass",fs=RATE,output="sos")
        self.assertLess(np.linalg.norm(sosfilt(high,new)[a:b]),.09*np.linalg.norm(sosfilt(high,old)[a:b]))
        app = QApplication.instance() or QApplication([])
        w = Desk(self.api,Silent())
        self.addCleanup(w.close)
        w.show()
        w.control("select",issue=issue["issue"])
        app.processEvents()
        d = w.precision
        cells = d.progressive.cells
        self.assertEqual(w.control("status")["progressive"]["unit"],"p241.4")
        self.assertEqual(w.control("status")["nativeRange"],[0,21])
        self.assertEqual(cells[3].toPlainText(),"The child ate my bread.")
        selection, = cells[2].extraSelections()
        self.assertEqual(selection.cursor.selectedText(),"my-bread(acc.)")
        for button,key in ((w.word_b,"candidate"),(w.word_a,"original")):
            self.assertTrue(button.isVisible())
            button.click()
            self.assertEqual(w.info["take"],pair[key])
            self.assertEqual(d.plot.span,mark)
            self.assertEqual((w.out.start,w.out.end),(mark[0]-4320,mark[1]+4320))
        w.control("detail",cue=0)
        app.processEvents()
        QTest.mouseDClick(cells[1].viewport(),Qt.LeftButton,pos=QPoint(12,14))
        self.assertEqual(d.plot.span,d.plot.words[0]["sampleRange"])
        self.assertEqual(cells[3].toPlainText(),"The door is open.")
        cells[1].selectAll()
        self.assertEqual(cells[1].createMimeDataFromSelection().text(),"Darāel āel’mū rēowya.")
        w.control("detail",take="expressive",cue=4)
        selection, = cells[0].extraSelections()
        self.assertEqual(selection.cursor.selectionStart(),19)
        w.control("detail",cue=5)
        selection, = cells[0].extraSelections()
        self.assertEqual(selection.cursor.selectionStart(),38)

    def test_navigation(self):
        from PySide6.QtWidgets import QApplication
        from PySide6.QtCore import Qt,QPoint
        from PySide6.QtTest import QTest
        from .desktop import Desk
        app = QApplication.instance() or QApplication([])
        w = Desk(self.api,Silent())
        def close():
            w.precision.note.clear()
            w.note.clear()
            w.close()
        self.addCleanup(close)
        w.show()
        app.processEvents()
        self.assertTrue(w.in_detail())
        self.assertFalse(w.out.playing)
        self.assertIsNone(w.precision.plot.span)
        self.assertEqual(w.precision.phrases.currentIndex(),0)
        self.assertEqual(w.info["take"],"door-welcome")
        self.assertTrue(w.precision.progressive.isVisible())
        self.assertFalse(hasattr(w,"wave"))
        w.switch.click()
        self.assertFalse(w.in_detail())
        def drag(view,x,y):
            QTest.mousePress(view,Qt.LeftButton,pos=x)
            QTest.mouseMove(view,y)
            QTest.mouseRelease(view,Qt.LeftButton,pos=y)
            app.processEvents()
        w.switch.click()
        self.assertTrue(w.in_detail())
        d = w.precision
        p = d.plot
        w.control("detail",cue=0)
        app.processEvents()
        width,_ = frame(p.width(),p.height())
        x = round(pixel(46440,p.view,width))
        QTest.mouseClick(p,Qt.LeftButton,pos=QPoint(x,10))
        app.processEvents()
        self.assertEqual(p.span,p.words[2]["sampleRange"])
        self.assertEqual(p.words[2]["word"],"rēowya")
        left,right = p.at(280),p.at(440)
        drag(p,QPoint(440,130),QPoint(280,130))
        self.assertEqual(p.span,[left,right])
        drag(p,QPoint(280,130),QPoint(290,130))
        self.assertEqual(p.span,[p.at(290),right])
        d.edges[0].stepUp()
        self.assertEqual(p.span,[p.at(290)+1,right])
        d.play.click()
        self.assertEqual([w.out.start,w.out.end],p.span)
        d.context.click()
        self.assertEqual([w.out.start,w.out.end],[p.span[0]-4320,p.span[1]+4320])
        d.loop.setChecked(True)
        d.play.click()
        self.assertEqual(w.repeat,tuple(p.span))
        w.control("pause")
        self.assertIsNone(w.repeat)
        view = [34560,54240]
        with self.assertRaisesRegex(ValueError,"changed"):
            w.control("detail",**self.args,expectedAudio="changed")
        w.control("detail",**self.args,viewRange=view,windowMs=4)
        d.note.setPlainText("rēowya has an extra burst here.")
        for change in (lambda:w.control("clearRange"),lambda:w.load("door")):
            with self.assertRaisesRegex(ValueError,"range note"):
                change()
        self.assertEqual(p.span,self.args["sampleRange"])
        d.save.click()
        self.assertTrue(w.in_detail())
        self.assertEqual(p.view,view)
        self.assertEqual(p.span,self.args["sampleRange"])
        self.assertFalse(d.note.toPlainText())
        self.assertEqual(w.issue["selection"]["sampleRange"],self.args["sampleRange"])
        self.assertEqual(w.issue["status"],"open")
        self.assertEqual(w.issue["display"],dict(viewRange=view,windowMs=4))
        w.control("clearRange")
        w.control("detail",cue=3,windowMs=36)
        w.control("passages")
        w.locate.click()
        self.assertEqual(p.span,self.args["sampleRange"])
        self.assertEqual(p.view,view)
        self.assertEqual(p.window,4)
        result = w.control("playRange",issue=w.issue["issue"],contextMs=0)
        self.assertEqual([w.out.start,w.out.end],self.args["sampleRange"])
        self.assertEqual(result["windowMs"],4)
        w.control("detail",sampleRange=[42240,42241],viewRange=[42230,42254])
        app.processEvents()
        self.assertEqual(p.view,[42230,42254])
        self.assertEqual(p.span,[42240,42241])
        self.assertEqual(p.cache.size(),p.size())

    def test_pan_tool(self):
        from PySide6.QtWidgets import QApplication
        from PySide6.QtCore import Qt,QPoint
        from PySide6.QtTest import QTest
        from .desktop import Desk
        app = QApplication.instance() or QApplication([])
        w = Desk(self.api,Silent())
        self.addCleanup(w.close)
        d = w.precision
        self.addCleanup(d.note.clear)
        w.show()
        p = d.plot
        w.control("detail",sampleRange=[36572,37714],viewRange=[34200,41400])
        d.note.setPlainText("Keep the mark here")
        d.hand.click()
        app.processEvents()
        self.assertEqual(p.cursor().shape(),Qt.OpenHandCursor)
        self.assertTrue(p.hand)
        self.assertEqual(w.control("status")["tool"],"hand")
        start = w.out.cursor
        QTest.mousePress(p,Qt.LeftButton,pos=QPoint(450,10))
        self.assertEqual(p.cursor().shape(),Qt.ClosedHandCursor)
        QTest.mouseMove(p,QPoint(200,10))
        QTest.mouseRelease(p,Qt.LeftButton,pos=QPoint(200,10))
        self.assertEqual(p.cursor().shape(),Qt.OpenHandCursor)
        self.assertGreater(p.view[0],34200)
        self.assertEqual(p.view[1]-p.view[0],7200)
        self.assertEqual(p.span,[36572,37714])
        self.assertEqual(w.out.cursor,start)
        self.assertEqual(d.note.toPlainText(),"Keep the mark here")
        self.assertEqual(w.control("pan",offsetSamples=-99999)["viewRange"],[0,7200])
        QTest.keyClick(p,Qt.Key_Escape)
        self.assertFalse(d.hand.isChecked())
        QTest.keyClick(p,Qt.Key_H)
        self.assertTrue(d.hand.isChecked())
        self.assertEqual(w.control("settings",tool="select")["tool"],"select")
        self.assertEqual(w.out.cursor,start)


if __name__=="__main__":
    unittest.main()
