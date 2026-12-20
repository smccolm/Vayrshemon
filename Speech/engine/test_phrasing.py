"""The prose, verse and clitic checks use the local manuscript, never the author's takes."""
from dataclasses import replace
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from ..book_player.catalog import BOOK, EDITION
from ..expression import CONNECTED, ORIGINAL, stop_pairs
from ..voice import PHRASE_LIMIT, encode
from .api import Engine, manuscript
from . import composition as music
from .phrasing import score


class TestPhrasing(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.call = Engine(temp.name).call
        self.args = dict(book=BOOK,expectedBook=EDITION,first="pl.00009.004")

    def test_unwritten_stop_and_guard(self):
        old = self.call("plan",self.args)["cues"]
        self.assertEqual(len(old),2)
        self.assertTrue(old[0]["modelInput"].endswith("."))
        spec = dict(mode="joined")
        cue, = self.call("plan",dict(self.args,phrasing=spec))["cues"]
        self.assertEqual(cue["modelInput"],old[0]["modelInput"][:-1]+" "+old[1]["modelInput"])
        self.assertGreater(len(cue["modelInput"]),128)
        with self.assertRaises(ValueError):
            encode(cue["modelInput"],music.vocabulary())
        with self.assertRaises(ValueError):
            encode("ɑ"*(PHRASE_LIMIT+1),music.vocabulary(),phrased=True)
        for bad in (dict(mode="other"),dict(mode="rhythm",light=[14]),
                    dict(mode="expressive",light=[0],accents=[dict(word=0,pitch=1,energy=0,hold=1)]),
                    dict(mode="expressive",speed=2),dict(mode="joined",light=[2])):
            with self.assertRaises(ValueError):
                self.call("plan",dict(self.args,phrasing=bad))
        with self.assertRaises(ValueError):
            self.call("render",dict(self.args,phrasing=spec,directions=[dict(cue=0,speed=.8)]))

    def test_join_only_at_unmarked_spaces(self):
        for phones,timing,hold,expected in (
            ("ɔɪʧ kɑ",CONNECTED,1,True),("ɔɪʧ, kɑ",CONNECTED,1,False),
            ("ɔɪʧ kɑ",ORIGINAL,1,False),("ɔɪʧ kɑ",CONNECTED,1.1,False)):
            i = phones.index(" ")
            stretch = np.ones(len(phones)+2)
            stretch[i] = hold
            partner,center = stop_pairs(phones,stretch,timing,legato=True)
            self.assertEqual(partner[i]==i+1,expected)
            self.assertEqual(bool(center[0,i]),expected)
            self.assertEqual(partner[i+2],i+2)

    def test_long_seams_and_sentence_ends(self):
        unit = manuscript(BOOK).units[self.args["first"]]
        words = unit.text.split()
        long = " ".join((words[10:12]*10) + [words[-1]] + (words[10:12]*8))
        for text in (long,long.replace(",","."),long.replace(",","")):
            cues,_ = score(replace(unit,text=text),dict(mode="expressive"))
            self.assertEqual(len(cues),2)
            self.assertEqual(" ".join(c["native"] for c in cues),text)
            for c in cues:
                self.assertLessEqual(len(c["modelInput"]),PHRASE_LIMIT)
                self.assertEqual(c["native"].endswith("."),c["modelInput"].endswith("."))
            if "." in text or "," in text:
                self.assertTrue(cues[0]["modelInput"].endswith((",",".")))

    def test_model_render_and_verify(self):
        spec = dict(mode="expressive",light=[0,2,7,9],
                    accents=[dict(word=6,pitch=2,energy=.2,hold=1.15)])
        args = dict(self.args,phrasing=spec)
        plan = self.call("plan",args)
        self.assertEqual(plan,self.call("plan",args))
        cue, = plan["cues"]
        self.assertEqual(len(cue["cliticGroups"]),4)
        before = self.call("plan",dict(self.args,phrasing=dict(mode="joined")))["cues"][0]
        for group in cue["cliticGroups"]:
            self.assertEqual(group["pauseMs"],0)
        self.assertEqual(cue["modelInput"].split()[2],before["modelInput"].split()[2])
        new = self.call("render",args)
        ref = dict(take=new["take"])
        self.assertEqual(new["audioSha256"],self.call("verify",ref)["audioSha256"])
        take = self.call("inspect",ref)
        self.assertEqual(take["recipe"]["phrasing"],spec)
        self.assertEqual(len(take["cues"][0]["score"]["frames"]),len(cue["modelInput"])+2)
        self.assertEqual(take["cues"][0]["modelInput"],cue["modelInput"])
