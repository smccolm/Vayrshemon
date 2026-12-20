"""Reference casing respects the lexical role and the exact cited witness."""

import unittest
from unittest.mock import patch

from tools.reference_case import check_case, complete, construction, gloss, guide_case, revise


class ReferenceCase(unittest.TestCase):
    def test_continuation(self):
        self.assertEqual(complete("kin po. Kin po.", "here · it. · here · it."), "here · it. · Here · it.")
        self.assertEqual(complete("Ðetib", "which"), "Which")
        self.assertEqual(complete("Ñetib", "which"), "which")

    def test_abbreviations(self):
        src = "under · St. George · leave(prs.). · in · france · stay(pst.)."
        self.assertEqual(gloss(src), "Under · St. George · leave(prs.). · In · France · stay(pst.).")
        self.assertEqual(gloss("J. · under · C. · and"), "J. · under · C. · and")
        self.assertEqual(gloss(gloss(src)), gloss(src))

    @patch("tools.reference_case.proper_terms", return_value={"jachan"})
    def test_construction(self, _):
        row = dict(
            construction="jachan. man · of · Gad. here · Jachan · be(prs.).",
            definition="sßlum i Gad.",
            example="Kin Jakan r×owya.",
        )
        self.assertEqual(construction("Jakan", row), "Jachan. man · of · Gad. Here · Jachan · be(prs.).")
        self.assertEqual(complete("Kin Yel Jakan", "here · day · jachan"), "Here · day · Jachan")

    def test_lookup(self):
        self.assertEqual(guide_case("Govis 2. j – k.", "Volume 2. j – k."), "Volume 2. j – k.")

    def test_witness(self):
        data = dict(
            rows=[
                dict(id="title", gloss="Title."),
                dict(id="w1.0", gloss="word"),
                dict(id="w1.0x", text="kin", gloss="here", source="here"),
            ],
            print=[dict(id="w1.0x", text="kin")],
        )
        witness = dict(example="kin", exampleGloss="here", gloss="Word")
        revise("dictionary", data, {"w1.0": witness})
        self.assertEqual(data["rows"][-1]["gloss"], "here")
        self.assertEqual(data["print"][0]["text"], "kin")
        witness.update(example="Kin", exampleGloss="Here")
        revise("dictionary", data, {"w1.0": witness})
        self.assertEqual(data["rows"][-1], dict(id="w1.0x", text="Kin", gloss="Here", source="here"))
        self.assertEqual(data["print"][0]["text"], "Kin")

    def test_character_guard(self):
        check_case("Ãa", "Âa", True)
        with self.assertRaises(AssertionError):
            check_case("Ãa", "Áa", True)
        with self.assertRaises(AssertionError):
            check_case("France", "French")
