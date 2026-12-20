"""Book font migration is a view over immutable input, never a hash alias."""
from copy import deepcopy
from pathlib import Path
import json
import hashlib
import os
import shutil
import tempfile
import unittest
from unittest.mock import patch

from fontTools.ttLib import TTFont
from PySide6.QtWidgets import QApplication

from Reader import storage
from Reader.render import Engine
from tools.compose_historical_book import body,texts
from tools.book_font_specimen import specimen
from vayrshemon import book_fonts as bf,reading,print_edition
from vayrshemon.file_api import FileSession
from vayrshemon.fonts import FontRegistry

APP=QApplication.instance() or QApplication([])
ROOT=bf.ROOT


class BookFonts(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'.local')
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.enterContext(patch.dict(os.environ,WINDIR=str(self.root/'empty')))
        self.enterContext(patch('Reader.storage.LOCAL',self.root/'reader'))
        self.enterContext(patch('Reader.render.LOCAL',self.root/'reader'))
        self.reg=FontRegistry(ROOT,None)

    def session(self,root=ROOT,recovery=False):
        s=FileSession(root,source_fonts=False,recovery=recovery)
        s.remember=lambda *a:None
        s.log.emit=lambda *a,**k:None
        self.addCleanup(s.finish)
        return s

    def legacy(self):
        s=self.session()
        bf.open_template(s)
        state=s.capture()
        old=bf.source(self.root/'WinSxS'/'old'/'times.ttf',bf.TIMES)
        before=bf.companion_id()
        bf.Selection([old if r['fontId']==before else r for r in state['fontSources']],
                     {before:old},[],[]).apply(state)
        path=self.root/'old.vay'
        raw=dict(format='vayrshemon.document',formatVersion='0.6.0',
                 state=state,history=[],engine=s.fingerprint())
        path.write_text(json.dumps(raw),encoding='utf8')
        return path

    def test_known_revisions_and_wrong_explicit_path(self):
        for sha in (bf.TIMES,bf.TIMES_9818,bf.MALGUN):
            with self.subTest(sha=sha):
                original=bf.source(self.root/'times.ttf',sha)
                state=dict(fontSources=[original],pages=[],paint={'bindings':[{'fontId':original['fontId']}]})
                plan=bf.select(self.reg,state)
                self.assertEqual(plan.sources[0],bf.bundled(bf.ROLES[sha]))
                self.assertNotEqual(plan.sources[0]['fontId'],original['fontId'])
                self.assertTrue(bf.select(self.reg,state,{original['fontId']:plan.sources[0]['path']}).missing)
                bad=deepcopy(state)
                bad['fontSources'][0]['fontId']=bf.font_id('0'*64)
                with self.assertRaisesRegex(ValueError,'FONT_ID_HASH_MISMATCH'):
                    bf.select(self.reg,bad)
        state=dict(fontSources=[bf.source(self.root/'absent.ttf','0'*64)])
        self.assertTrue(bf.select(self.reg,state).missing)

    def test_clean_portable_book_and_combining_marks(self):
        root=self.root
        shutil.copytree(ROOT/'schemas',root/'schemas')
        for d in ('runtime-fonts','book-fonts','orthography'):
            shutil.copytree(ROOT/'data'/d,root/'data'/d)
        shutil.copy2(ROOT/'data/fonts.json',root/'data/fonts.json')
        self.assertEqual(set(bf.verify(root)),{'companion','signs'})
        book=self.session(root)
        literal=bf.open_template(book)
        self.assertFalse((root/'Inputs').exists())
        self.assertTrue(all(Path(f['path']).is_relative_to(root) for f in book.state['fontSources']))
        frame=book.state['pages'][1]['frames'][1]
        roman=reading.font(book,'transliteration')
        st=bf.bundled('signs',root)
        signs=book.fonts.register(st['path'],st['sha256'])
        sample='A\u0304 and 〈〉, λόγος, מֶלֶךְ, می‌روم'
        body(frame,[sample],roman,literal,3,extra_font=signs)
        self.assertEqual(texts(frame),[sample])
        runs=frame['content']['document']['stories'][0]['blocks'][0]['runs']
        self.assertTrue(runs[0]['text'].startswith('A\u0304'))
        self.assertTrue(any(r['styleId']=='style.source-signs' for r in runs))
        with self.assertRaisesRegex(ValueError,'U\\+10FFFF'):
            body(frame,['\U0010ffff'],roman,literal,3)
        Path(st['path']).write_bytes(b'corrupt')
        with self.assertRaisesRegex(ValueError,'BOOK_FONT_BUNDLE_DAMAGED'):
            bf.verify(root)

    def test_print_copy_requires_both_manifest_hashes(self):
        book=self.root/'Example.vay'
        pdf=self.root/'Example.pdf'
        book.write_bytes(b'original')
        pdf.write_bytes(b'%PDF-1.7\nproof')
        record=dict(nativeSha256=hashlib.sha256(book.read_bytes()).hexdigest(),
                    pdfSha256=hashlib.sha256(pdf.read_bytes()).hexdigest())
        (self.root/'edition-manifest.json').write_text(json.dumps(record))
        self.assertEqual(bf.issued_pdf(book),pdf)
        book.write_bytes(b'another edition')
        self.assertIsNone(bf.issued_pdf(book))
        book.write_bytes(b'original')
        pdf.write_bytes(b'%PDF-1.7\nchanged')
        self.assertIsNone(bf.issued_pdf(book))

    def test_exact_original_returns_after_update_and_invalidates_view(self):
        path=self.root/'Fonts'/'times.ttf'
        path.parent.mkdir()
        path.write_bytes(b'changed in place')
        state=dict(fontSources=[bf.source(path,bf.TIMES)],pages=[])
        fallback=bf.select(self.reg,state)
        self.assertTrue(fallback.changes)
        with patch('vayrshemon.book_fonts.matches',side_effect=lambda p,h:Path(p)==path and h==bf.TIMES):
            exact=bf.select(self.reg,state)
        self.assertFalse(exact.changes)
        self.assertEqual(exact.sources,state['fontSources'])
        self.assertNotEqual(exact.key,fallback.key)

    def test_missing_unused_declaration_is_reported_separately(self):
        state=dict(fontSources=[bf.source(self.root/'missing.ttf',bf.MALGUN)],pages=[])
        selection=bf.select(self.reg,state)
        self.assertEqual(selection.omitted,[bf.font_id(bf.MALGUN)])
        self.assertFalse(selection.changes)
        self.assertIn('Unused template font',bf.notice(selection.details()))
        selection.apply(state)
        self.assertEqual(state['fontSources'],[])

    def test_legacy_open_reader_and_workbench_protect_source(self):
        path=self.legacy()
        before=path.read_bytes()
        s=self.session()
        pre=s.preflight(path)
        self.assertFalse(pre['missingFonts'])
        info=s.open(path)
        self.assertEqual(info['migrated'],pre['migrationRequired'])
        self.assertEqual(info['fontCompatibility'],pre['fontCompatibility'])
        self.assertTrue(info['fontCompatibility'])
        self.assertFalse(s.dirty)
        self.assertIsNone(s.saved_path)
        old_id=s.state['documentId']
        with self.assertRaisesRegex(ValueError,'MIGRATION_REQUIRES_NEW_PATH'):
            s.save(path)
        e=Engine(storage.build(path)['cache'])
        try:
            self.assertEqual(e.index.selection.details(),info['fontCompatibility'])
            self.assertFalse(e.render(2,'white','two',.4)['cached'])
            self.assertTrue(e.render(2,'white','two',.4)['cached'])
            self.assertIn(bf.companion_id(),e.book.fonts.faces)
        finally:
            e.index.close()
        new=self.root/'new.vay'
        s.save(new)
        self.assertFalse(s.font_compatibility)
        self.assertNotEqual(s.state['documentId'],old_id)
        self.assertFalse(s.open(new)['fontCompatibility'])
        self.assertEqual(before,path.read_bytes())

    def test_recovery_keeps_original_protected(self):
        path=self.legacy()
        original=path.read_bytes()
        s=self.session(recovery=True)
        s.open(path)
        s.checkpoint()
        s.lock.unlock()
        t=self.session(recovery=True)
        t.recover(s.recovery_path)
        self.assertTrue(t.font_compatibility)
        self.assertIsNone(t.saved_path)
        with self.assertRaisesRegex(ValueError,'MIGRATION_REQUIRES_NEW_PATH'):
            t.save(path)
        self.assertEqual(original,path.read_bytes())

    def test_replacement_is_scoped_and_cache_distinguishes_real_faces(self):
        a,b=bf.bundled('companion'),bf.bundled('signs')
        legacy=bf.source(self.root/'times.ttf',bf.TIMES)
        mapping=bf.Selection([a],{legacy['fontId']:a},[],[])
        self.assertNotEqual(mapping.key,bf.Selection([b],{legacy['fontId']:b},[],[]).key)
        state=dict(fontSources=[legacy],pages=[],styles=[{'format':{'font_id':legacy['fontId']}}],
                   title=legacy['fontId'],paint={'bindings':[dict(fontId=legacy['fontId'])]})
        mapping.apply(state)
        self.assertEqual(state['title'],legacy['fontId'])
        self.assertEqual(state['styles'][0]['format']['font_id'],a['fontId'])
        self.assertEqual(state['paint']['bindings'][0]['fontId'],a['fontId'])
        self.assertEqual(print_edition.literal_font_id([a['fontId']]),a['fontId'])

    def test_production_builders_have_no_machine_font_lookups(self):
        for sha in (bf.TIMES,bf.TIMES_9818):
            state=dict(pages=[],fontSources=[bf.source('displaced.ttf',sha)])
            with self.assertRaisesRegex(ValueError,'Windows book font'):
                bf.receipt(state)
            self.assertEqual(bf.receipt(state,preserve_issued=True)['roles']['companion'],sha)
            bf.production_punctuation(state)
            self.assertEqual(bf.receipt(state)['roles']['companion'],bf.bundled('companion')['sha256'])
        with self.assertRaisesRegex(ValueError,'Windows book font'):
            bf.receipt(dict(fontSources=[bf.source('C:/Windows/Fonts/other.ttf','0'*64)]))
        tools=ROOT/'tools'
        for name in ('compose_historical_book','riemann_layout','dictionary_layout','chaucer_layout',
                     'galileo_layout','bacon_layout','poetic_anthology','dampier_working',
                     'locke_working','paradise_lost_working','shakespeare_collected',
                     'idiom_print','poetic_anthology_print','thesaurus_print','chaucer_print','dictionary_print','galileo_print','leviathan_print',
                     'comprehensive_grammar_print','bacon_print','riemann_print','wealth_print',
                     'paradise_lost_print','boyle_print','dampier_print','locke_print'):
            code=(tools/(name+'.py')).read_text(encoding='utf8')
            if name.endswith('_print'):
                self.assertIn('bookFonts=sc.book_fonts.receipt(',code,name)
            for forbidden in ('times.ttf','malgun.ttf','DRAMA_PUNCT'):
                self.assertNotIn(forbidden,code,name)

    def test_draw_companion_without_system_fallback(self):
        self.assertEqual(set(specimen(self.root/'proof.png')),{'script','transliteration','companion','signs'})
        with TTFont(bf.bundled('companion')['path']) as font:
            for c in '½⅓⅕⅖⅗⅘⅙⅚':
                glyph=font['glyf'][font.getBestCmap()[ord(c)]]
                self.assertLess(abs(glyph.yMin),24)
                self.assertGreater(glyph.yMax,1300)
