"""Regression checks on the issued Bacon readings and the language supplement."""

import gzip
import json
import unittest

from tools.bacon_register import WORK, SW, PACKAGE, read, load_into, sha
from tools.bacon_files import HASH, SOURCE
from tools.editorial_language import load_current
from tools.translation_policy import check_display, check_name, display, validate_edition
from tools.unta_language import quantity, semantic_key


class RevisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ledger = read(WORK / "ledger.json.gz")["units"]
        cls.units = {x["id"][4:]: x for x in cls.ledger}
        cls.lex = read(WORK / "used-vocabulary.json.gz")

    def test_display_policy(self):
        self.assertEqual(display(" [Figure in the printed edition] "), "")
        self.assertEqual(display("¶ Printed for Henrie Tomes"), "Printed for Henrie Tomes")
        self.assertEqual(display("Before [Figure in the printed edition] after"), "Before after")
        self.assertEqual(display("[Note: Historia.]"), "(Note: Historia.)")
        for col in ("analysis", "text", "source", "gloss", "transliteration"):
            for bad in ("[", "¶", "]", "Figure in the printed edition."):
                with self.assertRaises(ValueError):
                    check_display({col: bad})

    @unittest.skipUnless(SOURCE.is_file(), "Original Bacon transcription is local to the author")
    def test_original_source_offsets(self):
        from tools.bacon_proof import source_check
        self.assertEqual(82325, source_check(self.ledger))

    def test_coverage(self):
        report = read(WORK / "completion-report.json")
        self.assertEqual(report["sourceSha256"], HASH)
        self.assertEqual(report["ledgerSha256"], sha(WORK / "ledger.json.gz"))
        self.assertEqual(sum(len(row["source"].split()) for row in self.ledger), 82325)
        self.assertEqual(len(self.units), 3508)
        self.assertNotIn("0011.001", self.units)
        counts = validate_edition(self.ledger, self.lex)
        self.assertEqual(counts["bac_onym_london"], 2)
        with gzip.open(WORK / "Editorial review/passage-comparisons.jsonl.gz") as f:
            ids = [json.loads(line)["id"] for line in f]
        self.assertEqual(len(set(ids)), 3509)
        self.assertEqual(set(ids) - {x["id"] for x in self.ledger}, {"bac.0011.001"})

    def test_hidden_metadata(self):
        from tools.dampier_completion_audit import state_chunks

        for work in (WORK, SW):
            native = work.parent / (work.parent.name + ".vay")
            self.assertEqual(sha(native), read(work / "layout-validation.json")["sha256"])
            data = "".join(state_chunks(read(native)["stateEncoding"]))
            self.assertNotIn("¶", data)
            self.assertNotIn("\\u00b6", data.lower())
            self.assertNotIn("figure in the printed edition", data.lower())
            self.assertNotIn("¶", json.dumps(read(work / "used-vocabulary.json.gz"), ensure_ascii=False))

    def test_names(self):
        for spelling in ("London", "LONDON", "Lōndōn"):
            with self.assertRaises(ValueError):
                check_name(dict(label="London", roman=spelling))
        with self.assertRaises(ValueError):
            check_name(dict(label="Sallust", roman="Salust"), ("Salust",))
        self.assertEqual(self.lex["bac_onym_london"]["roman"], "Nilomvaril")
        for key in ("0007.001", "0602.006"):
            self.assertIn("bac_onym_london", self.units[key]["keys"])
            self.assertIn("London", self.units[key]["source"].title())

    def test_function_and_value(self):
        numbers = read(WORK / "unta-readings.json")
        for k, (n, kind, den, mode, form) in numbers.items():
            self.assertEqual(k, semantic_key(n, kind, den, notation=mode))
            self.assertEqual(form, quantity(n, kind, den, notation=mode)["form"])
        for uid, n, kind, den in [
            ("0043.001", 60, "cardinal", 1),
            ("0243.006", 2500, "cardinal", 1),
            ("0757.002", 10000, "times", 1),
            ("0951.004", 1, "fraction", 10),
            ("0951.005", 1, "fraction", 7),
            ("0009.001", 1605, "cardinal", 1),
            ("0700.011", 7, "ordinal", 1),
        ]:
            self.assertIn([n, kind, den], [numbers[k][:3] for k in self.units[uid]["keys"] if k in numbers])
        self.assertIn("help", self.units["0608.008"]["keys"])
        self.assertNotIn("unta_ordinal_c_over_b", self.units["0608.008"]["keys"])
        self.assertIn("bac_physics", self.units["0385.001"]["keys"])
        self.assertIn("medicine", self.units["0385.001"]["keys"])
        self.assertIn("flow", self.units["0927.010"]["keys"])

    def test_register_and_reciprocal_links(self):
        lang, pointer = load_current()
        prior = {k: e["form"] for k, e in lang.lexicon.items()}
        load_into(lang)
        load_into(lang)
        self.assertTrue(all(lang.lexicon[k]["form"] == v for k, v in prior.items()))
        register = read(SW / "register.json.gz")
        entries = register["entries"]
        self.assertEqual(set(entries), {k for k in self.lex if k.startswith("bac_")})
        full = {**entries, **register["linked"]}
        for k, e in full.items():
            w = e["example"]
            rec = self.units[w["passage"][4:]]
            self.assertIn(k, rec["keys"])
            self.assertEqual(
                (w["text"], w["gloss"], w["english"]), (rec["text"], rec["gloss"], rec["source"])
            )
            self.assertTrue(all(k in full[t]["related"] for t in e["related"]))
            if k in entries:
                self.assertEqual(lang.reading(e["form"]), e["roman"])
                z = lang.lexicon[k]["definition"]
                self.assertEqual(lang.compile(z["analysis"], initial=False)["text"], z["text"])
        for name, digest in read(PACKAGE / "manifest.json")["files"].items():
            self.assertEqual(sha(PACKAGE / name), digest)
        self.assertEqual(sha(WORK / "ledger.json.gz"), register["ledgerSha256"])
        self.assertEqual(len(register["groups"]), 54)
        self.assertEqual(len(register["idioms"]), 19)


if __name__ == "__main__":
    unittest.main()
