"""Exercise the directed performance, immutable edits and real desktop controls."""
from copy import deepcopy
import json
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
from PySide6.QtCore import Qt,QPoint
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from .__main__ import dispatch
from .api import Engine
from .composition import return_direction
from .desktop import Desk
from .intonation import curve
from .playback import BLOCK,Output
from .sound import unpack_wav
from .test_controls import Device


class Intonation(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.api = Engine(folder.name)
        self.call = self.api.call

    def test_focus_moves_to_open(self):
        old,original = self.api.store.take("door-connected")
        now,audio = self.api.store.take("door-welcome")
        a,b = old["cues"][3]["sampleRange"]
        self.assertEqual(now["cues"][0]["native"],now["cues"][3]["native"])
        self.assertEqual(old["cues"][:3],now["cues"][:3])
        self.assertEqual(old["cues"][3]["sampleRange"],now["cues"][3]["sampleRange"])
        np.testing.assert_array_equal(unpack_wav(original)[:a],unpack_wav(audio)[:a])
        np.testing.assert_array_equal(unpack_wav(original)[b:],unpack_wav(audio)[b:])
        self.call("verify",dict(take="door-welcome"))
        rows = self.call("columns",dict(take="door-welcome"))["rows"]
        def peaks(i):
            track = self.call("contour",dict(take="door-welcome",cue=i,stepMs=5))
            result = []
            for word in rows[i]["wordEstimates"]:
                left,right = word["sampleRange"]
                values = [f for n,f,*_ in track["frames"] if f and left<=n<right]
                result.append(np.percentile(values,95))
            return result
        door,opened,end = peaks(0)
        self.assertGreater(door,1.2*max(opened,end))
        door,opened,end = peaks(3)
        self.assertGreater(opened,1.2*max(door,end))
        self.assertEqual(rows[3]["wordEstimates"][1]["word"],"āel’mū")

    def test_repeat_policy(self):
        phones = "dɑɾˈeɪɛl ˈeɪɛlmjuː ɹˈiːjowjɑ."
        self.assertFalse(return_direction(phones,[],0,4))
        adjacent = return_direction(phones,[2],3,4)
        returning = return_direction(phones,[0],3,4)
        self.assertEqual(returning,return_direction(phones,[0],3,4))
        self.assertLess(adjacent["knots"][1][0],returning["knots"][1][0])
        self.assertGreater(adjacent["knots"][0][1],returning["knots"][0][1]+3)
        self.assertLess(return_direction(phones,[1,2],3,4)["gainDb"],adjacent["gainDb"])

    def test_all_bundled_studies_have_real_guides_and_shared_nodes(self):
        for row in self.call("takes"):
            take = row["take"]
            for i,cue in enumerate(self.call("inspect",dict(take=take))["cues"]):
                plan = self.call("intonation",dict(take=take,cue=i))
                a,b = cue["sampleRange"]
                self.assertEqual(len(plan["wordEstimates"]),len(cue["roman"].split()))
                for lane,points in plan["layers"].items():
                    t = [n for n,_ in points]
                    self.assertEqual(t,sorted(set(t)))
                    self.assertEqual((t[0],t[-1]),(0,b-a))
                    if lane=="words":
                        for word in plan["wordEstimates"]:
                            self.assertTrue(all(n-a in t for n in word["sampleRange"]))
                    np.testing.assert_allclose(curve(points,np.asarray(t),plan["voiceOffsets"]),
                                               [y for n,y in points],atol=1e-8)

    def test_mcp_replace_without_stacking(self):
        def mcp(name,**args):
            result = dispatch(self.api,dict(jsonrpc="2.0",method="tools/call",
                params=dict(name="speech_"+name,arguments=args)))
            self.assertNotIn("isError",result)
            return json.loads(result["content"][0]["text"])
        def save(plan,layers):
            return mcp("tune",take=plan["take"],cue=3,expectedAudio=plan["audioSha256"],
                       layers=layers,reason="Hear the opening lower.")
        plan = mcp("intonation",take="door-welcome",cue=3)
        layers = deepcopy(plan["layers"])
        layers["sentence"][0][1] = -3
        changed = save(plan,layers)
        self.assertNotEqual(changed["audioSha256"],plan["audioSha256"])
        again = mcp("intonation",take=changed["take"],cue=3)
        self.assertEqual((again["baseTake"],again["layers"]),("door-connected",layers))
        restored = save(again,plan["layers"])
        self.assertEqual(restored["audioSha256"],plan["audioSha256"])
        self.call("verify",dict(take=restored["take"]))
        self.assertFalse(self.call("issues"))

    def test_invalid_edits(self):
        plan = self.call("intonation",dict(take="door-connected",cue=3))
        args = dict(take=plan["take"],cue=3,expectedAudio=plan["audioSha256"],reason="test",layers=plan["layers"])
        for n,v in ((1,2),(0,-4),(0,True),(0,float("nan"))):
            invalid = deepcopy(args)
            invalid["layers"]["words"][0] = [n,v]
            with self.assertRaises(ValueError):
                self.call("tune",invalid)
        with self.assertRaises(ValueError):
            self.call("tune",dict(args,expectedAudio="stale"))
        with self.assertRaisesRegex(ValueError,"No audible change"):
            self.call("tune",args)

    def window(self):
        self.app = QApplication.instance() or QApplication([])
        self.device = Device()
        driver = patch("Speech.engine.playback.ct.WinDLL",return_value=self.device,create=True)
        driver.start()
        self.addCleanup(driver.stop)
        w = Desk(self.api,Output())
        self.addCleanup(w.close)
        w.resize(1150,858)
        w.show()
        self.app.processEvents()
        return w

    def test_ellipsis_endpoints_drafts_and_save(self):
        w = self.window()
        d = w.precision
        p = d.pitch
        self.assertTrue(p.isHidden())
        self.assertFalse(p.cache)
        self.assertEqual(d.more.text(),"…")
        w.focus_phrase(3)
        view = d.plot.view.copy()
        d.more.click()
        self.app.processEvents()
        self.assertTrue(p.isVisible())
        self.assertEqual(d.plot.width(),p.graph.width())
        self.assertEqual(d.plot.view,view)
        edges = [node for node in p.graph.handles() if node[3]]
        self.assertEqual(len(edges),6)
        for phrase,key,_,_,center in edges:
            st = phrase.value(key)
            pos = center.toPoint()
            QTest.mousePress(p.graph,Qt.LeftButton,pos=pos)
            QTest.mouseRelease(p.graph,Qt.LeftButton,pos=pos+QPoint(0,-5))
            self.assertEqual(phrase.point,key)
            self.assertGreater(phrase.value(key),st)
        layers = deepcopy(p.current.layers)
        d.more.click()
        self.assertTrue(p.isHidden())
        w.focus_phrase(0)
        d.more.click()
        self.assertFalse(p.current.dirty)
        w.focus_phrase(3)
        self.assertEqual(p.current.layers,layers)
        p.save.click()
        w.job[0].result(timeout=10)
        w.tick()
        self.assertNotEqual(w.info["take"],"door-welcome")
        self.assertEqual(p.current.layers,layers)
        self.assertFalse(p.current.dirty)
        self.assertEqual(d.plot.view,view)
        self.call("verify",dict(take=w.info["take"]))

    def test_live_control_speed_and_zoom(self):
        w = self.window()
        w.focus_phrase(3)
        p = w.precision.pitch
        with patch("Speech.engine.transport.command",side_effect=lambda folder,kw:w.control(**kw)):
            state = self.call("player",dict(action="settings",intonation=True,speed=.5))
            self.assertTrue(state["intonation"])
            self.assertEqual(state["pitchCue"],3)
            state["layers"]["words"][4][1] = -2.
            self.assertFalse(p.current.dirty)
            self.call("player",dict(action="setPitch",pitchCue=3,layers=state["layers"],
                                    expectedAudio=state["audioSha256"]))
            self.assertTrue(p.current.dirty)
            w.precision.plot.zoom(.6)
            view = w.precision.plot.view.copy()
            for action in ("playOriginal","playEdit"):
                self.call("player",dict(action=action))
                w.job[0].result(timeout=10)
                w.tick()
                self.assertTrue(w.out.playing)
                clip = w.clip
                self.device.consume()
                w.play()
                self.assertEqual(w.out.cursor,p.current.a+BLOCK//2)
                w.play()
                np.testing.assert_array_equal(w.out._tempo.pcm,clip[BLOCK//2:])
                self.assertEqual(w.precision.plot.view,view)
                w.pause()
            self.call("player",dict(action="resetPitch"))
            self.assertFalse(p.current.dirty)
            self.call("player",dict(action="settings",intonation=False))
            self.assertTrue(p.isHidden())
