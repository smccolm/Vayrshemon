"""Boundary and name rules for the translated library."""

import unittest
from collections import Counter

from tools.library_capitalization import PAIRS, correct, replace_block


class CaseTests(unittest.TestCase):
    def revise(self, text, gloss, analysis, *, prev="", cont=False, **extra):
        u = dict(text=text, gloss=gloss, analysis=analysis, continuesParagraph=cont, **extra)
        revised = correct("sample", u, prev, {"eve"}, Counter())
        self.assertEqual(
            correct("sample", dict(u, text=revised[0], gloss=revised[1]), prev, {"eve"}, Counter()),
            revised,
        )
        return revised

    def test_chart_not_unicode(self):
        for x, y in PAIRS.items():
            self.assertEqual(self.revise(x + "a", "here", "here"), (y + "a", "Here"))

    def test_continuations_and_colons(self):
        for ch in ",;":
            self.assertEqual(self.revise("kin", "here", "here", prev="a" + ch, cont=True), ("kin", "here"))
        for ch in ".!?:":
            self.assertEqual(self.revise("kin", "here", "here", prev="a" + ch, cont=True), ("Kin", "Here"))
        self.assertEqual(self.revise("kin", "here", "here", prev="[ a. ]", cont=True), ("kin", "here"))

    def test_parenthetical_and_initials(self):
        self.assertEqual(
            self.revise("A. B c", "name. · J. · and", "name. initial_j and")[1], "Name. · J. · and"
        )
        self.assertEqual(
            self.revise("A b c", "go(prs.) · to · eve", "go:pr to eve")[1], "Go(prs.) · to · Eve"
        )

    def test_direction_then_dialogue(self):
        self.assertEqual(
            self.revise("A, [ b ]: åra", "name, · [ · aside · ]: · speak", "name, [ aside ]: speak"),
            ("A, [ b ]: ära", "Name, · [ · aside · ]: · Speak"),
        )

    def test_line_separator_and_clitic(self):
        self.assertEqual(
            self.revise("A:\u2028ãÑ’ne", "say:\u2028and-you", "say: || and/you"),
            ("A:\u2028âÑ’ne", "Say:\u2028And-you"),
        )

    def test_numeric_cell_and_language_label(self):
        self.assertEqual(
            self.revise("10 │ B c", "12 │ year · greek", "num │ year greek"),
            ("10 │ B c", "12 │ Year · Greek"),
        )
        self.assertEqual(
            self.revise("A b c", "a · china dish · gum-arabic", "a b c")[1], "A · china dish · gum-arabic"
        )

    def test_in_place_slots_only(self):
        b = {"runs": [{"sourceText": "Ù"}, {"text": "a"}]}
        replace_block(b, "Øa", 0)
        self.assertEqual(b, {"runs": [{"sourceText": "Ø"}, {"text": "a"}]})
        with self.assertRaises(AssertionError):
            replace_block(b, "Øx", 0)
