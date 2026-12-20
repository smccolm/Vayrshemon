"""The later vocabulary must coexist with the older witnesses and word IDs."""
import gzip
import json
import unittest

from tools.automation_register import BOOK, PARENT, REGISTER, ROOT, load_into, sha
from tools.editorial_language import EditorialLanguage, load_current


def read(path):
    return json.loads(path.read_bytes())


class AutomationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lang, cls.pin = load_current()
        cls.entries = read(REGISTER)["entries"]
        cls.work = BOOK / "Working"

    def test_parent_and_forms(self):
        self.assertEqual(read(REGISTER)["parentHead"], PARENT)
        historical = EditorialLanguage(ROOT / "data/language/later-dramatic-0.13")
        self.assertTrue(self.entries.keys().isdisjoint(historical.lexicon))
        self.assertEqual(self.entries, read(self.work / "dictionary-additions.json")["entries"])
        expected = {
            "automation": "ef’irdãth", "automaton": "irdajzhsünal",
            "robot": "irdãthsünal", "artificial_intelligence": "irdãthsünalvesnapônevpel",
        }
        load_into(historical)
        load_into(historical)
        for k, spelling in expected.items():
            e = self.entries[k]
            self.assertEqual(e, self.lang.lexicon[k])
            self.assertEqual(e["form"], historical.word(e["formation"])[0])
            self.assertEqual(spelling, self.lang.reading(e["form"]))
            for part in ("definition", "example"):
                x = e[part]
                c = self.lang.compile(x["analysis"])
                self.assertEqual((x["text"], x["gloss"]), (c["text"], c["gloss"]))
                self.assertEqual(x["roman"], self.lang.reading(c["text"]))
        self.assertIn("AI", self.entries["artificial_intelligence"]["aliases"])
        self.assertNotIn("ai", self.entries)

    def test_endings(self):
        for how, expected in [
            ("robot:pl", "irdãthsünalun"), ("automaton:pl", "irdajzhsünalun"),
            ("automation:g", "ef’irdãth’i"),
            ("artificial_intelligence:pl:a", "irdãthsünalvesnapônevpelunget"),
        ]:
            self.assertEqual(expected, self.lang.reading(self.lang.word(how)[0]))

    def test_register_and_grammar(self):
        package = REGISTER.parent
        meta = read(package / "manifest.json")
        for file, digest in meta["files"].items():
            self.assertEqual(sha(package/file), digest)
        self.assertEqual(read(package/"grammar.json")["rules"].keys(),self.entries.keys())
        self.check_grammar(self.lang)

    @unittest.skipUnless((ROOT / 'Saves/Archive/Shakespeare Project 0.13/Language').is_dir(),
                         'Rebuilding the dictionary requires the local Shakespeare archive')
    def test_rebuilt_dictionary_grammar(self):
        from tools.dictionary_lexicon import language_set
        common, _ = language_set()
        self.check_grammar(common)

    def check_grammar(self, common):
        from tools.comprehensive_grammar import WORK, grammar_source
        lines = grammar_source()
        for line in (WORK/"automation-index.txt").read_text("utf8").splitlines():
            _, key, anchor = line.split(" | ")
            source, = [row for row in lines if row.startswith("E | ") and row.split(" | ")[2].startswith(anchor)]
            entry = self.entries[key]
            self.assertEqual(common.word(key)[0],entry["form"])
            self.assertEqual(common.compile(source.split(" | ")[1])["text"],entry["example"]["text"])

    def test_word_choice_and_reciprocal_lookup(self):
        from tools.automation_indexes import PAGES
        senses = json.loads(gzip.decompress((PAGES["dictionary"].parent /
                                           "Working/automation-senses.json.gz").read_bytes()))
        self.assertEqual({e["form"] for e in self.entries.values()}, {e["form"] for e in senses["entries"]})
        for kind, page in PAGES.items():
            index = read(page.parent / "Working/automation-index.json")
            self.assertEqual(sha(REGISTER), index["register"])
            self.assertIn('data-reference="'+kind+'"', page.read_text("utf8"))
            for key, e in self.entries.items():
                item = index["entries"][key]
                self.assertEqual(item["headword"], e["roman"])
                for other in e["related"]:
                    back = index["entries"][other]["related"]
                    self.assertIn([item["id"], item["headword"]], back)
            if kind == "thesaurus":
                self.assertEqual(4,len(index["examples"]))

    def test_speech_and_font(self):
        from fontTools.ttLib import TTFont
        from Speech.engine.composition import reading, roman
        sounds = read(REGISTER.with_name("pronunciation.json"))
        self.assertEqual(sha(REGISTER), sounds["register"])
        with TTFont(BOOK.parent/"Vayrshemon Dictionary/Index data/Thimfora.ttf") as font:
            chars = font.getBestCmap()
            for key, e in self.entries.items():
                self.assertEqual(roman(e["form"]),e["roman"])
                phones,slots = reading(e["form"])
                self.assertEqual(sounds["entries"][key],dict(roman=e["roman"],ipa=phones,slots=slots))
                for text in (e["form"],e["definition"]["text"],e["example"]["text"]):
                    self.assertFalse(set("[]") & set(text))
                    self.assertFalse({c for c in text if ord(c) not in chars and not c.isspace()})

    def test_native_and_print_receipts(self):
        from pypdf import PdfReader
        from tools.shakespeare_collected import read as read_native, unpack
        from vayrshemon.language import dataset, validate_data
        release = read(self.work / "publication.json")
        self.assertEqual(release["register"],sha(REGISTER))
        self.assertEqual(read(self.work/"forge-reference.json")["registerSha256"],sha(REGISTER))
        self.assertEqual(release["locations"].keys(), self.entries.keys())
        for relative, expected in release["files"].items():
            path = BOOK / relative
            self.assertEqual(sha(path),expected)
            if path.suffix == ".pdf":
                pages = PdfReader(path).pages
                for loc in release["locations"].values():
                    self.assertEqual(loc["pdf"], loc["letter"]+1)
                    self.assertLessEqual(loc["pdf"],len(pages))
            else:
                state=unpack(read_native(path))["state"]
                self.assertGreaterEqual(len(state["pages"]),3)
                records = dataset(state["language"])
                validate_data(records)
                self.assertEqual({e["roman"] for e in self.entries.values()},
                                 {e["pronunciation"] for e in records["lexicon"]})
                self.assertEqual({e["example"]["text"] for e in self.entries.values()},
                                 {x["text"] for x in records["corpus"]})
