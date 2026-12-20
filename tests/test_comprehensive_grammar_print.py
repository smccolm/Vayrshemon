"""Regression checks for printing a particular edition of the grammar."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import comprehensive_grammar as grammar
from tools import comprehensive_grammar_print as printed
from tools.dictionary_lexicon import save_gzip


class GrammarSourceTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.source = Path(directory.name) / 'grammar.vay'
        self.work = self.source.parent / 'Working'
        self.work.mkdir()
        patcher = patch.object(printed, 'SOURCE', self.source)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.rows = [
            dict(id=key, kind=kind, text='a', gloss=gloss, source=key)
            for key, kind, gloss in [
                ('title', 'title', 'title'), ('guide', 'guide', 'guide'),
                ('ch09', 'section', 'heading'), ('ch09.008', 'witness', 'Only'),
                ('subject-index.002', 'index-term', 'term'),
            ]
        ]
        self.rows[-1]['pointsTo'] = 'ch09.008'
        save_gzip(self.work/grammar.ROW_LEDGER, self.rows)
        self.spreads = [
            dict(leftPage=1, rightPage=2, ids=['title', 'guide', 'guide-ch09']),
            dict(leftPage=3, rightPage=4, ids=['ch09', 'ch09.008', 'subject-index.002']),
        ]
        self.columns = list(grammar.COLUMNS)
        self.pages = []
        for group in (self.rows[:3], self.rows[2:]):
            frames = []
            for i, field in enumerate(grammar.FIELDS):
                values = [row[field] for row in group]
                values[-1] += ' · 3'
                blocks = [dict(runs=[dict(text=v)]) for v in values]
                document = dict(stories=[dict(blocks=blocks)])
                frames.append(dict(name=self.columns[i], x=i%2, content=dict(document=document)))
            self.pages.extend([dict(frames=frames[:2]), dict(frames=frames[2:])])
        self.write_edition()

    def write_edition(self):
        printed.sc.write(self.source, dict(state=dict(pages=self.pages, language={})))
        printed.sc.write(self.work/'page-index.json', self.spreads)
        printed.sc.write(self.work/'publication.json', dict(
            sha256=printed.sha(self.source), ledgerSha256=grammar.ledger_digest(self.rows),
            columns=self.columns, rows=6))

    def test_reprint_uses_issued_rows_and_removes_progressive_page_numbers(self):
        with patch.object(grammar, 'compile_book', side_effect=AssertionError('live sources consulted')):
            rows, _, _ = printed.source_rows()
        self.assertEqual(rows, self.rows)

    def test_case_change_in_published_gloss_is_not_ignored(self):
        self.pages[3]['frames'][0]['content']['document']['stories'][0]['blocks'][1]['runs'][0]['text'] = 'only'
        self.write_edition()
        with self.assertRaisesRegex(ValueError, 'ch09.008, Construction gloss'):
            printed.source_rows()

    def test_ledger_target_tampering_is_detected(self):
        self.rows[-1]['pointsTo'] = 'title'
        save_gzip(self.work/grammar.ROW_LEDGER, self.rows)
        with self.assertRaisesRegex(ValueError, 'publication receipt'):
            printed.source_rows()

    def test_wrong_guide_page_in_english_is_detected(self):
        self.pages[1]['frames'][1]['content']['document']['stories'][0]['blocks'][2]['runs'][0]['text'] = 'ch09 · 1'
        self.write_edition()
        with self.assertRaisesRegex(ValueError, 'guide-ch09'):
            printed.source_rows()

    def test_out_of_order_rows_are_detected(self):
        self.spreads[1]['ids'].reverse()
        self.write_edition()
        with self.assertRaisesRegex(ValueError, 'row order'):
            printed.source_rows()
