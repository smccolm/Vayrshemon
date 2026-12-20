"""Run from the repository root with python -m unittest Speech.test_speech."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

import numpy as np

from .comparison import CLIPS, excerpt
from .direction import GROUPS, directions, groups
from .expression import ExpressiveVoice, controls, perform_groups
from .listening import index, script
from .native import (BREAK, FONTS, ROOT, Book, Span, Unit, _parallel_units, _print_units,
                     digest, open_book)
from .score import CARDS, HINE, phones, score
from .verify import verify
from .voice import HERE, encode


def print_fixture():
    page = {"pageId": "one", "frames": [{"frameId": "a", "content": {"document": {
        "stories": [{"blocks": [{"runs": [{"type": "unicode", "languageId": "language.vayrshemon",
                                          "text": "aÙ"}]},
                               {"runs": [{"type": "unicode", "languageId": "language.vayrshemon",
                                          "text": "z"}]}]}]}}}]}
    row = {"id": "u", "sha256": digest("aÙz"), "fragments": [
        {"pageId": "one", "start": 0, "end": 2},
        {"pageId": "one", "start": 3, "end": 4}]}
    return [page], {"layoutVersion": "letter-collected.1", "verses": [row]}


def spread():
    def frame(name, role):
        run = dict(type="legacy", languageId="language.vayrshemon", sourceText="Pelena.",
                   sourceFontSha256=FONTS[role],
                   mappingProfileRef={"profileId": "thimfora-79.chart-2", "revision": "0.1.0"})
        story = dict(blocks=[dict(runs=[run])])
        return dict(name=name, frameId=name, content=dict(document=dict(stories=[story])))
    def right(name, text):
        story = dict(blocks=[dict(runs=[dict(type="unicode", text=text)])])
        return dict(name=name, content=dict(document=dict(stories=[story])))
    return [{"frames": [frame("Vayrshemon", "script-master"),
                         frame("Transliteration 7", "transliteration")]},
            {"frames": [right("Construction gloss", "Gloss"), right("Source text", "Source")]}]


class StudyTests(unittest.TestCase):
    def test_dictionary_spread_preserves_the_definition_and_checks_both_tracks(self):
        pages = spread()
        left,right = (page["frames"] for page in pages)
        right[1]["name"] = "English definition and source"
        row, = _parallel_units(pages)
        self.assertEqual((row.text,row.gloss,row.source),("Pelena.","Gloss","Source"))
        self.assertEqual(row.spans,(Span(1,"Vayrshemon",0,7),))
        right[1]["name"] = "Other definition"
        with self.assertRaisesRegex(ValueError,"Unrecognized spread on page 1"):
            list(_parallel_units(pages))
        right[1]["name"] = "English definition and source"
        left[1]["content"]["document"]["stories"][0]["blocks"][0]["runs"][0]["sourceText"] = "Changed."
        with self.assertRaisesRegex(ValueError,"Parallel texts disagree on page 1"):
            list(_parallel_units(pages))

    def test_kjv_opening_title_is_separate_from_the_verses(self):
        from copy import deepcopy
        pages = spread()
        left,right = (p["frames"] for p in pages)
        right[1]["name"] = "KJV source"
        title = deepcopy(left[0])
        title.update(name="Book title",frameId="book")
        title["content"]["document"]["stories"][0]["blocks"][0]["runs"][0]["sourceText"] = "Pá"
        left.append(title)
        opening,following = _parallel_units(pages+deepcopy(spread()))
        self.assertEqual((opening.key,opening.text,opening.source),("p1.1","Pelena.","Source"))
        self.assertEqual((opening.spans[0].start,following.key),(0,"p3.1"))
        left.pop()
        self.assertEqual(list(_parallel_units(pages)),[opening])
        left.append(title)
        right[1]["name"] = "Source text"
        with self.assertRaisesRegex(ValueError,"Unrecognized spread"):
            list(_parallel_units(pages))
        right[1]["name"] = "KJV source"
        title["name"] = "Unexpected annotation"
        with self.assertRaisesRegex(ValueError,"Unrecognized spread"):
            list(_parallel_units(pages))
        title["name"] = "Book title"
        title["content"]["document"]["stories"][0]["blocks"].clear()
        with self.assertRaisesRegex(ValueError,"Invalid book title"):
            list(_parallel_units(pages))

    def test_layout_clitic_profile_keeps_the_character_in_both_columns(self):
        pages = spread()
        pages[1]["frames"][1]["name"] = "KJV source"
        for frame in pages[0]["frames"]:
            block = frame["content"]["document"]["stories"][0]["blocks"][0]
            run, = block["runs"]
            block["runs"] = [dict(run,sourceText="Pe"),
                             dict(run,sourceText="l",languageId="language.vayrshemon.phrase-clitic-break"),
                             dict(run,sourceText="’mç.")]
        row, = _parallel_units(pages)
        self.assertEqual(row.text,"Pel’mç.")
        self.assertEqual(row.spans[0].end,len(row.text))
        boundary = block["runs"][1]
        boundary["sourceText"] = "x"
        with self.assertRaisesRegex(ValueError,"disagree"):
            list(_parallel_units(pages))
        boundary["sourceText"] = "ll"
        with self.assertRaisesRegex(ValueError,"font mismatch"):
            list(_parallel_units(pages))
        boundary.update(sourceText="l",sourceFontSha256="0"*64)
        with self.assertRaisesRegex(ValueError,"font mismatch"):
            list(_parallel_units(pages))

    def test_parallel_once(self):
        row, = _parallel_units(spread())
        self.assertEqual((row.text, row.gloss, row.source), ("Pelena.", "Gloss", "Source"))
        pages = spread()
        pages[1]["frames"][1]["content"]["document"]["stories"][0]["blocks"].clear()
        with self.assertRaisesRegex(ValueError, "Unaligned"):
            list(_parallel_units(pages))

    def test_divergence(self):
        pages = spread()
        pages[0]["frames"][1]["content"]["document"]["stories"][0]["blocks"][0]["runs"][0][
            "sourceText"] = "Pelenas."
        with self.assertRaisesRegex(ValueError, "disagree"):
            list(_parallel_units(pages))

    def test_unlabelled_legacy_run_is_checked_against_its_pair(self):
        pages = spread()
        pages[1]["frames"][1]["name"] = "Shakespeare source"
        def first_run(frame):
            return frame["content"]["document"]["stories"][0]["blocks"][0]["runs"][0]
        script,roman = map(first_run,pages[0]["frames"])
        script["mappingProfileRef"] = None
        row, = _parallel_units(pages)
        self.assertEqual((row.text,row.source),("Pelena.","Source"))
        roman["sourceText"] = "Pel."
        with self.assertRaisesRegex(ValueError,"disagree"):
            list(_parallel_units(pages))
        roman["sourceText"] = script["sourceText"]
        script["sourceFontSha256"] = "0"*64
        with self.assertRaisesRegex(ValueError,"font mismatch"):
            list(_parallel_units(pages))
        script["sourceFontSha256"] = FONTS["script-master"]
        script["mappingProfileRef"] = dict(profileId="unrelated",revision="0.1.0")
        with self.assertRaisesRegex(ValueError,"Unknown native mapping"):
            list(_parallel_units(pages))

    def test_empty_final_transliteration_paragraph(self):
        pages = spread()
        pages[1]["frames"][1]["name"] = "John Locke · English source"
        blocks = pages[0]["frames"][1]["content"]["document"]["stories"][0]["blocks"]
        blocks.append(dict(runs=[]))
        row, = _parallel_units(pages)
        self.assertEqual(row.text,"Pelena.")
        blocks[-1]["runs"].append(dict(type="unicode",text="extra"))
        with self.assertRaisesRegex(ValueError, "disagree"):
            list(_parallel_units(pages))

    def test_mislabeled_frame(self):
        pages = spread()
        pages[0]["frames"].reverse()
        with self.assertRaises(ValueError):
            list(_parallel_units(pages))

    def test_fragment_join(self):
        unit, = _print_units(*print_fixture())
        self.assertEqual(unit.text, "aÙz")
        self.assertEqual(unit.spans[-1].start, 3)

    def test_invalid_fragments(self):
        for bad in ({"end": 6}, {"start": -1}, {"pageId": "missing"}, {"start": 3}):
            pages, edition = print_fixture()
            edition["verses"][0]["fragments"][0].update(bad)
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                list(_print_units(pages, edition))

    def test_print_hash(self):
        pages, edition = print_fixture()
        edition["verses"][0]["sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError, "mismatch"):
            list(_print_units(pages, edition))

    def test_non_native(self):
        pages, edition = print_fixture()
        pages[0]["frames"][0]["content"]["document"]["stories"][0]["blocks"][0]["runs"][0][
            "languageId"] = "language.en"
        with self.assertRaises(ValueError):
            list(_print_units(pages, edition))

    def test_file_rejections(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "test.vay"
            for raw in [b'{"bad":1,"bad":2}', b'{"x":NaN}', b'{}',
                        b'{"format":"vayrshemon.document","formatVersion":"0.7.0"}']:
                path.write_bytes(raw)
                with self.assertRaises(ValueError):
                    open_book(path)
                self.assertEqual(path.read_bytes(), raw)

    def test_no_skipped_sounds(self):
        for value in ("$", "x", "a"*129, ""):
            with self.assertRaises(ValueError):
                encode(value, {"a": 42})
        with self.assertRaises(ValueError):
            phones("New unreviewed text.")

    def test_repetition(self):
        book = Book("test", "letter", 1, {k: Unit(k, t, ()) for k, _, t in HINE})
        for card in ("spoken", "cadence", "expressive"):
            calls = score(book, card)[-3:]
            self.assertEqual(len(set(t.start for t in calls)), 3)
            self.assertEqual(BREAK.join(t.unit.text[t.start:t.end] for t in calls), HINE[-1][-1])
        book.units[HINE[0][0]] = replace(book.units[HINE[0][0]], text="different")
        for card in ("spoken", "expressive"):
            with self.assertRaises(ValueError):
                score(book, card)

    def test_repeats_keep_every_phone(self):
        for card in GROUPS:
            book = Book("test", "letter", 1, {k: Unit(k, t, ()) for k, _, t in CARDS[card]})
            takes = score(book, card)
            repeated = takes[-3:] if card == "expressive" else takes
            self.assertEqual(len(set(t.intent for t in repeated)), len(repeated))
            marks = str.maketrans("", "", "ˌˈ,.! ")
            for t in repeated:
                original = phones(t.unit.text[t.start:t.end])
                self.assertEqual(t.phones.translate(marks), original.translate(marks))
            for group, text in groups(takes, card):
                c = controls(len(text), group.knots)
                self.assertEqual(c.shape, (len(text)+2, 3))
                np.testing.assert_array_equal(c[[0, -1]], [[1, 0, 0]]*2)
                self.assertTrue((np.ptp(c, axis=0) > 0).all())
                for pos, shift, energy, stretch in group.knots:
                    np.testing.assert_allclose(c[pos], [stretch, shift, energy], atol=1e-10)
            changed = directions(card)
            changed[0]["knots"][0][1] = 100
            self.assertNotEqual(changed, directions(card))
            takes[0] = replace(takes[0], phones="a")
            with self.assertRaisesRegex(ValueError, "Model input changed"):
                list(groups(takes, card))

    def test_timing_change_stops_edits(self):
        card = "cradle"
        book = Book("test", "letter", 1, {k: Unit(k, t, ()) for k, _, t in CARDS[card]})
        voice = Mock()
        voice.perform.return_value = np.ones(24000), np.ones(10)
        with self.assertRaisesRegex(ValueError, "timing changed"):
            list(perform_groups(score(book, card), card, voice))
        voice.perform.assert_called_once()

    def test_expression_limits_before_inference(self):
        voice = Mock()
        voice._inputs.return_value = {}
        for row in [(1,0), (1,np.nan,0), (1,7,0), (.1,0,0), (1,0,-2)]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                ExpressiveVoice.perform(voice, "a", .75, [row]*3)
        voice.session.run.assert_not_called()

    def test_actual_call_dynamics_and_excerpts(self):
        import wave
        folder = HERE / "Listening"
        evidence = json.loads((folder / "calls.json").read_bytes())
        for card, name in CLIPS.items():
            receipt = json.loads((folder / (card + ".json")).read_bytes())
            raw = (folder / (card + ".wav")).read_bytes()
            clip, start = excerpt(raw, receipt, 3)
            self.assertEqual(clip, (folder / (name + ".wav")).read_bytes())
            self.assertEqual(start, evidence[name]["startSampleInMaster"])
            self.assertEqual(sha256(clip).hexdigest(), evidence[name]["clipSha256"])
        with wave.open(str(folder / "expressive.wav"), "rb") as f:
            pcm = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").astype(float)
        calls = evidence["three-calls"]["calls"]
        levels, duration, peaks = [], [], []
        for call in calls:
            a, b = call["sourceSampleRange"]
            x = pcm[a:b]/32768
            levels.append(10*np.log10(np.mean(x**2)))
            duration.append(b-a)
            self.assertAlmostEqual(levels[-1], call["rmsDbFS"], places=2)
            # Find the strongest 100 ms interval, independent of pitch.
            energy = np.cumsum(np.r_[0., x*x])
            peaks.append((np.argmax(energy[2400:] - energy[:-2400]) + 1200)/len(x))
        self.assertGreater(levels[1] - levels[0], 2)
        self.assertGreater(levels[0] - levels[2], 3)
        self.assertTrue(duration[1] < duration[0] < duration[2])
        self.assertTrue(peaks[0] < .32 < peaks[1] < .62 < peaks[2])

    def test_audible_difference_is_scored(self):
        self.assertEqual(phones("ma’vute."), "mɑ"+phones("vute."))

    def test_recorded_manifest(self):
        for card in CARDS:
            info = json.loads((HERE / "Listening" / (card + ".json")).read_bytes())
            raw = (HERE / "Listening" / (card + ".wav")).read_bytes()
            self.assertEqual(info["audioSha256"], sha256(raw).hexdigest())
            self.assertEqual(info["study"], card)


class LibraryTests(unittest.TestCase):
    def test_recordings_and_both_editions(self):
        def source(glob):
            paths = list((ROOT / "Saves").glob(glob + "/*.vay"))
            if not paths:
                self.skipTest("Private manuscripts are not installed")
            self.assertEqual(len(paths), 1)
            return paths[0]
        folder = HERE / "Listening"
        def study_edition(name,card,archive):
            # The WAV receipts identify the Letter files used at recording time.
            # Also compare their readings with both currently published editions.
            path = source(name+" - Letter*")
            current = open_book(path)
            receipt = json.loads((folder/(card+".json")).read_bytes())
            if current.sha256==receipt["bookSha256"]:
                return current,current
            original = ROOT/"Saves/Archive/Previous editions"/archive/path.parent.name/path.name
            return open_book(original),current
        anth,active_anth = study_edition("Poetic Anthology","spoken","Before library capitalization review")
        grammar,active_grammar = study_edition("Comprehensive Vayrshemon Grammar","commands","Before Grammar engraved title")
        self.assertEqual(script(index(anth,grammar,folder)),
                         (folder / "cues.js").read_text(encoding="utf-8"))
        for pair, current, name, cards in [
                (anth,active_anth,"Poetic Anthology",["spoken","cadence","springbok",*GROUPS]),
                (grammar,active_grammar,"Comprehensive Vayrshemon Grammar",["commands","echo"])]:
            other = open_book(source(name + " - Four*"))
            for card in cards:
                result = verify(pair, card, folder)
                self.assertGreater(result["seconds"], 5)
                def selection(book):
                    return [(t.unit.text[t.start:t.end], t.phones) for t in score(book, card)]
                self.assertEqual(selection(pair), selection(current))
                self.assertEqual(selection(pair), selection(other))
        self.assertIn("hinelullaby.8", [u.key for u in anth.at(816)])
        with self.assertRaises(ValueError):
            anth.at(0)


if __name__ == "__main__":
    unittest.main()
