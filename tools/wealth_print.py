"""Set the complete Vayrshemon Wealth of Nations in the Leviathan Letter format."""
import argparse
from base64 import b64decode
from collections import Counter, defaultdict
from itertools import accumulate, groupby
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from PIL import Image
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject
from PySide6.QtCore import QRectF
from PySide6.QtGui import QPainterPath
from PySide6.QtWidgets import QApplication

from tools import leviathan_print as hobbes
from tools import shakespeare_collected as sc
from tools.compose_historical_book import column_text, texts
from tools.locke_print import LockeVolume
from tools.paradise_lost_print import place_title_art, title_art_metadata
from tools.shakespeare_collected_pdf import render_duplex
from tools.wealth_tables import SEPARATOR, carried


ROOT = sc.ROOT
TITLE = 'The Wealth of Nations'
BOOK = ROOT / 'Saves' / (TITLE + ' - Four-Column Progressive Edition')
WORK = BOOK / 'Working'
SOURCE_BOOK = BOOK / (BOOK.name + '.vay')
REFERENCE = hobbes.DEST / hobbes.NATIVE
DEST = ROOT / 'Saves' / (TITLE + ' - Letter Print Edition')
STAGE = ROOT / '.local/wealth-print'
NATIVE = TITLE + '.vay'
PDF = TITLE + ' - Duplex Print.pdf'
TITLE_ART = ROOT / 'Inputs/Print artwork/The Wealth of Nations Title Page - Approved.png'
TITLE_UNITS = {'smith.title.001'}
LIMIT = 792 - sc.BOTTOM


def checked_source(ledger):
    complete = sc.read(WORK / 'completion-report.json')
    checksum = sc.digest(SOURCE_BOOK)
    assert checksum == complete['nativeSha256']
    assert ledger['status'] == 'complete' and len(ledger['units']) == complete['alignedPassages']
    assert ledger['sourceSha256'] == complete['englishSha256']
    state = sc.unpack(sc.read(SOURCE_BOOK))['state']
    rows = iter(ledger['units'])
    for left, right in zip(state['pages'][::2], state['pages'][1::2], strict=True):
        columns = [texts(frame) for page in (left, right)
                   for frame in sorted(page['frames'], key=lambda f: int(f['x']))]
        assert len(columns) == 4
        for passage in zip(*columns, strict=True):
            row = next(rows)
            assert passage == tuple(column_text(row, f) for f in ('text', 'text', 'gloss', 'source')), row['id']
    assert next(rows, None) is None
    return state['language'], checksum


class SmithVolume(LockeVolume):
    def __init__(self, ledger, language, checksum):
        assert sc.digest(REFERENCE) == sc.read(hobbes.DEST / 'edition-manifest.json')['nativeSha256']
        self.state = sc.unpack(sc.read(REFERENCE))['state']
        self.prototype = self.state['pages'][0]
        self.proof = sc.Typesetter(sc.book_fonts.production_punctuation(self.state))
        self.edition = dict(version=1, layoutVersion=sc.pe.COLLECTED, typography=dict(sc.pe.COMPACT_TYPE),
                            languageVersion=ledger['languageVersion'], sourceSha256=checksum,
                            ledgerSha256=sc.digest(WORK / 'ledger.json'), assets={}, pages={}, verses=[], sections=[])
        self.state.update(title=TITLE, documentId='document.smith.wealth.letter', language=language,
                          pages=[], printEdition=self.edition, revision=0)
        self.records = {}
        self.page = self.work = None
        self.units = ledger['units']
        self.groups = {k: list(v) for k, v in groupby(self.units, lambda r: r['sourceId'])}
        assert sum(map(len, self.groups.values())) == len(self.units)
        structure = sc.read(WORK / 'english-structure.json')
        self.kinds = {b['id']: b['kind'] for b in structure['blocks']}
        self.tables = {t['id']: t for t in sc.read(WORK / 'table-translations.json')['tables']}
        self.toc = [dict(e, key=f'contents{i:02}') for i, e in enumerate(structure['contents'], 1)]
        self.entries = defaultdict(list)
        title_counts = Counter(e['text'] for e in self.toc)
        for item in self.toc:
            name = item['text']
            if title_counts[name] > 1:
                name = self.groups[item['target']][0]['chapter'] + ' · ' + name
            item['bookmark'] = name
            self.entries[item['target']].append(item)
        assert len({e['bookmark'] for e in self.toc}) == len(self.toc)
        self.folios = {}
        self.table_pages = defaultdict(list)
        self.space_widths = {}
        self.plan = self.plan_contents()
        self.contents_pages = len(self.plan) // 2
        self.start_body = 4 + self.contents_pages
        self.start_body += int(self.start_body % 2 == 0)

    def plan_contents(self):
        measured = []
        for item in self.toc:
            row, = self.groups[item['key']]
            indent = min(item['depth'], 3) * 3
            size = 25 if item['depth'] == 0 else 22
            width = 199 - indent
            bottom = 0
            for i, (_, segment) in enumerate(self.lines(row['text'], size, width)):
                rect = self.proof.ink(segment, size)
                baseline = 0 if i == 0 else max(baseline + size * .68, bottom + 1 - rect.top())
                bottom = baseline + rect.bottom()
            measured.append(dict(**item, label=row['text'], size=size, width=width, indent=indent,
                                 height=max(22, bottom + (20 if item['depth'] == 0 else 16))))
        # Balance two facing columns per contents page. A parent stays with its first child.
        totals = [0, *accumulate(row['height'] for row in measured)]
        best = {0: (0, [])}
        for count in range(1, len(measured) + 1):
            next_best = {}
            for end in range(count, len(measured) + 1):
                if end < len(measured) and measured[end]['depth'] > measured[end-1]['depth']:
                    continue
                options = [(max(peak, totals[end] - totals[start]), spans + [(start, end)])
                           for start, (peak, spans) in best.items() if start < end]
                if options:
                    next_best[end] = min(options)
            best = next_best
            if count % 2 == 0 and len(measured) in best and best[len(measured)][0] <= 588:
                return [measured[a:b] for a, b in best[len(measured)][1]]
        raise ValueError('Contents could not be fitted')

    def contents_page(self, index):
        self.new_page('contents', f'Contents {index + 1}')
        self.label(f'nav/contents/{index}', self.groups['contents'][0]['text'], 50, 90)
        for col in range(2):
            x, y = col * 251, 126
            for item in self.plan[index * 2 + col]:
                key = item['key']
                self.block('nav/toc/' + key, item['label'], item['size'], y,
                           width=item['width'], at=x + item['indent'], center=False)
                self.label('nav/folio/' + key, sc.digits(self.folios[key]), 24, y,
                           at=x + 202, width=33, align='right')
                y += item['height']
        boxes = [QRectF(*line['bounds']) for line in self.page['lines'][1:]]
        top, bottom = min(r.top() for r in boxes), max(r.bottom() for r in boxes)
        rule = QPainterPath()
        rule.addRect(QRectF(self.left + sc.MEASURE / 2 - .2, top, .4, bottom - top))
        assert all(not rule.boundingRect().intersects(box) for box in boxes)
        self.page['paths'].append(sc.pe.encode_path(rule, 'contents-column-divider'))

    def front(self):
        short, full, author, chair, imprint = self.units[:5]
        self.new_page('title', 'Title page')
        self.block(short['id'], short['text'], 54, 345)
        self.new_page('blank', 'Blank')
        self.new_page('frontispiece', 'Frontispiece')
        words = full['text'].split()
        parts = [' '.join(words[:2]), ' '.join(words[2:-1]), words[-1]]
        assert ' '.join(parts) == full['text'] and all(parts)
        self.source = full['text']
        self.fragment(full['id'], self.source, 0, len(self.source))
        start = 0
        for i, line in enumerate(parts):
            rect = self.proof.ink(line, 47)
            self.place(start, start + len(line), self.left + (sc.MEASURE-rect.width())/2 - rect.left(),
                       227 + 41*i, 47, rect)
            start += len(line) + 1
        y = self.block(author['id'], author['text'], 31, 388, width=420, at=33)
        self.block(chair['id'], chair['text'], 27, y + 25, width=398, at=44)
        self.block(imprint['id'], imprint['text'], 25, 573, width=380, at=53)

    def section(self, key):
        for item in self.entries.get(key, ()):
            self.folios[item['key']] = self.page['folio']
            self.edition['sections'].append(dict(number=len(self.folios), name=item['bookmark'], pageId=self.pid))

    def opening_for(self, key):
        name = self.entries[key][0]['bookmark']
        if len(name) > 100:
            name = self.groups[key][0]['chapter']
        self.work = dict(title=name)
        self.new_page('opening', name)
        self.y = 96

    def pack_row(self, text, lines):
        """Typeset adjacent cells on one baseline, preserving each original character as a fragment.

        Layout spaces align cell boundaries to within two points. A separate measured
        run starts wherever the face's space advance cannot meet that tolerance.
        """
        groups = []
        padding = {}
        for offset, word, size, x, y in lines:
            rect = self.proof.ink(word, size)
            if groups:
                group = groups[-1]
                gap = text[group['end']:offset]
                if group['size'] == size and group['y'] == y and not gap.strip():
                    prefix = group['text'] + gap
                    layout = self.proof.layout(prefix + word, size)
                    actual = group['x'] + layout.lineAt(0).cursorToX(len(prefix))[0] + rect.left()
                    if size not in self.space_widths:
                        sample = self.proof.layout(' 0', size)
                        self.space_widths[size] = sample.lineAt(0).cursorToX(1)[0]
                    advance = self.space_widths[size]
                    spaces = max(0, round((x - actual) / advance))
                    if abs(actual + spaces * advance - x) <= 2:
                        if spaces:
                            padding[offset] = spaces
                        group.update(text=prefix + ' ' * spaces + word, end=offset+len(word))
                        continue
            groups.append(dict(start=offset, end=offset+len(word), size=size, x=x-rect.left(), y=y, text=word))
        return groups, padding

    def table(self, table):
        widths = {10: (65,65,43,32,65,43,32,65,43,33), 6: (80,75,87,74,66,104),
                  4: (246,100,67,73), 2: (240,246)}[table['width']]
        assert sum(widths) == sc.MEASURE
        edges = [0, *accumulate(widths)]
        plans = []
        for row in table['rows']:
            lines = []
            offset = 0
            for i, cell in enumerate(row['cells']):
                n = cell['column'] - 1
                x = edges[n]
                width = edges[n + cell['colSpan']] - x
                text = carried(cell['text'], cell['isCarry'])
                # A total or carry label can extend left into the preceding empty
                # merged cell. Its amounts still align with the currency columns.
                if i == 1 and row['cells'][0]['colSpan'] > 1 and not row['cells'][0]['text'] and text:
                    label_width = min(x - 10, self.proof.ink(text, 21).width() + 12)
                    if label_width > width:
                        x, width = x + width - label_width, label_width
                if i:
                    lines.append((offset + 1, '│', 21, x - 2, 0))
                    offset += len(SEPARATOR)
                if text:
                    size = 21
                    longest = max(self.proof.ink(word, size).width() for word in text.split())
                    if longest > width - 8:
                        size = max(16, int(size * (width-8) / longest))
                    y = 0
                    numeric = not any(c.isalpha() and c not in 'ÁÀ' for c in text)
                    for j, (a, segment) in enumerate(self.lines(text, size, width-8)):
                        rect = self.proof.ink(segment, size)
                        if j:
                            y = max(y + 15, last + 1 - rect.top())
                        last = y + rect.bottom()
                        if numeric:
                            right_inset = 5 if i + 1 == len(row['cells']) else 12
                            left = x + max(3, width - right_inset - rect.width())
                        else:
                            left = x + 4
                        assert left >= x + 2 and left + rect.width() <= x + width - 2, (table['id'], text)
                        lines.append((offset + a, segment, size, left, y))
                offset += len(text)
            assert offset == len(row['text'])
            top = min(y + self.proof.ink(s, size).top() for _, s, size, _, y in lines)
            bottom = max(y + self.proof.ink(s, size).bottom() for _, s, size, _, y in lines)
            groups, padding = self.pack_row(row['text'], lines)
            plans.append((row, groups, padding, top, bottom))
        # Keep a table on one page wherever it fits, including its currency headings.
        height = sum(bottom - top + 4 for _, _, _, top, bottom in plans)
        self.y = max(self.y, self.last_bottom + 8)
        runs = sum(len(groups) for _, groups, _, _, _ in plans)
        opening_runs = sum(len(groups) for _, groups, _, _, _ in plans[:3])
        opening_height = sum(bottom - top + 4 for _, _, _, top, bottom in plans[:3])
        fits_fresh = height <= LIMIT - sc.TOP - 9 and runs <= 150
        needs_fresh = self.y + height > LIMIT or len(self.page['lines']) + runs > 150
        if ((fits_fresh and needs_fresh) or self.y + opening_height > LIMIT or
                len(self.page['lines']) + opening_runs > 150):
            self.new_page('body', self.work['title'])
        for row, groups, padding, top, bottom in plans:
            start_y = max(sc.TOP + 1, self.last_bottom + 4, self.y - 8)
            if start_y + bottom - top > LIMIT or len(self.page['lines']) + len(groups) > 150:
                self.new_page('body', self.work['title'])
                start_y = sc.TOP + 1
            baseline = start_y - top
            unit, = self.groups[row['id']]
            assert unit['text'] == row['text'] and not unit.get('hierarchyPrefix')
            self.source += '\n' if self.source else ''
            start = len(self.source)
            previous = 0
            for offset in [*padding, len(row['text'])]:
                if offset > previous:
                    begin = len(self.source)
                    self.source += row['text'][previous:offset]
                    self.fragment(unit['id'], row['text'], begin, len(self.source))
                self.source += ' ' * padding.get(offset, 0)
                previous = offset
            for g in groups:
                a = start + g['start'] + sum(n for pos, n in padding.items() if pos <= g['start'])
                b = a + len(g['text'])
                assert self.source[a:b] == g['text']
                self.place(a, b, self.left + g['x'], baseline + g['y'], g['size'],
                           self.proof.ink(g['text'], g['size']))
            self.last_bottom = baseline + bottom
            self.y = self.last_bottom + 12
            if self.pid not in self.table_pages[table['id']]:
                self.table_pages[table['id']].append(self.pid)
        self.y += 6
        if len(self.page['lines']) + max(0, (LIMIT-self.y)/sc.LEADING) + 2 > 160:
            self.y = LIMIT + sc.LEADING

    def compose(self):
        self.front()
        for i in range(self.contents_pages):
            self.new_page('contents', f'Contents {i + 1}')
        if self.start_body > 4 + self.contents_pages:
            self.new_page('blank', 'Blank before text')
        last_heading = False
        last_table = None
        for key, rows in self.groups.items():
            first = rows[0]
            if not key.startswith(('v1-', 'v2-')):
                continue
            kind = self.kinds.get(key)
            if key in self.entries:
                if not last_heading:
                    self.opening_for(key)
                self.section(key)
            if kind == 'heading':
                if key not in self.entries and not last_heading and self.y + 130 > LIMIT:
                    self.new_page('body', self.work['title'])
                size = 40 if first['source'].startswith('BOOK ') else 32 if key in self.entries else 29
                y = max(self.y, self.last_bottom + 29)
                for row in rows:
                    y = self.block(row['id'], row['text'], size, y, width=462, at=12) + 27
                self.y = y
            elif first.get('tableId'):
                table_id = first['tableId']
                if last_table != table_id:
                    self.table(self.tables[table_id])
                last_table = table_id
            else:
                items = [(u['id'], dict(text=column_text(u, 'text'), continuation=u.get('continuesParagraph', False)))
                         for u in rows]
                if first.get('hierarchyPrefix'):
                    self.y += 4
                self.paragraph(items, centered=kind == 'trailer')
            last_heading = kind == 'heading'
        self.finish_page()
        body = self.state['pages'][self.start_body-1:]
        self.state['pages'] = self.state['pages'][:3]
        for i in range(self.contents_pages):
            self.contents_page(i)
        if self.start_body > 4 + self.contents_pages:
            self.new_page('blank', 'Blank before text')
        self.finish_page()
        self.state['pages'].extend(body)
        self.state['activeFrameId'] = self.state['pages'][0]['frames'][0]['frameId']
        self.edition['verses'].sort(key=lambda r: (r['fragments'][0]['pageId'], r['fragments'][0]['start']))
        place_title_art(self.state, artwork=TITLE_ART, title_units=TITLE_UNITS)
        return self.state


def verify(state, ledger, folios):
    sc.pe.validate(state)
    edition = state['printEdition']
    page_text = {p['pageId']: sc.pe.text_of(p) for p in state['pages']}
    records = {r['id']: ''.join(page_text[f['pageId']][f['start']:f['end']] for f in r['fragments'])
               for r in edition['verses']}
    expected = {u['id']: column_text(u, 'text') for u in ledger['units']
                if not u['sourceId'].startswith('contents') and u['id'] not in TITLE_UNITS}
    assert [(k, v) for k, v in records.items() if not k.startswith('nav/')] == list(expected.items())
    assert len(expected) == 13425
    contents = sc.read(WORK / 'english-structure.json')['contents']
    by_id = {r['id']: r for r in edition['verses']}
    links = sc.pe.contents_links(state)
    ordered = []
    for n, page in enumerate(state['pages'], 1):
        spec = edition['pages'][page['pageId']]
        assert spec['side'] == ('center' if n == 1 else 'left' if n % 2 else 'right')
        assert len(spec['lines']) <= 160, (n, len(spec['lines']))
        bounds = [QRectF(*line['bounds']) for line in spec['lines']]
        assert all(not b.intersects(other) for i, b in enumerate(bounds) for other in bounds[i+1:]), (n, page['name'])
        rows = links.get(page['pageId'], [])
        boxes = [QRectF(*link['bounds']) for link in rows]
        assert all(not b.intersects(other) for i, b in enumerate(boxes) for other in boxes[i+1:]), n
        ordered.extend(rows)
    assert len(ordered) == len(contents) == len(folios) == 83
    for i, (e, link) in enumerate(zip(contents, ordered, strict=True), 1):
        key = f'contents{i:02}'
        title, = (u for u in ledger['units'] if u['sourceId'] == key)
        pid = by_id['smith.' + e['target'] + '.001']['fragments'][0]['pageId']
        assert records['nav/toc/' + key] == title['text']
        assert records['nav/folio/' + key] == sc.digits(folios[key])
        assert state['pages'][link['page']-1]['pageId'] == pid
        assert edition['pages'][pid]['folio'] == folios[key]
    front = edition['pages'][state['pages'][2]['pageId']]
    spans = by_id['smith.front1.001']['fragments']
    assert len(spans) == 1 and sum(l['end'] <= spans[0]['end'] for l in front['lines']) == 3
    title_id = state['pages'][0]['pageId']
    plate, = edition['pages'][title_id]['images']
    assert set(edition['assets']) == {plate['asset']} and plate['asset'] == sc.digest(TITLE_ART)
    assert b64decode(edition['assets'][plate['asset']]['png'], validate=True) == TITLE_ART.read_bytes()
    assert not page_text[title_id] and not sc.pe.text_of(state['pages'][1])


def replace_pdf_title(previous, rendered, *, artwork=TITLE_ART):
    """Copy the verified new title into the issued duplex PDF at its existing page reference."""
    with TemporaryDirectory(dir=rendered.parent) as scratch:
        target = Path(scratch) / rendered.name
        with PdfReader(previous) as prior, PdfReader(rendered) as fresh:
            assert len(prior.pages) == len(fresh.pages)
            writer = PdfWriter(prior, incremental=True)
            page = writer.pages[1]
            assert page.mediabox == fresh.pages[1].mediabox
            for key in ('/Contents', '/Resources'):
                page[NameObject(key)] = fresh.pages[1].raw_get(key).clone(writer)
            # Only the physical title page may acquire a new version in the original PDF.
            changed = {r.idnum for r in writer.list_objects_in_increment() if r.idnum < prior.trailer['/Size']}
            assert changed == {prior.pages[1].indirect_reference.idnum}, changed
            writer.write(target)
            writer.close()
            with PdfReader(target) as final, Image.open(artwork) as art:
                assert final.page_labels == fresh.page_labels
                assert final.get_destination_page_number(final.open_destination) == 1
                assert final.pages[1].get_contents().get_data() == fresh.pages[1].get_contents().get_data()
                image, = final.pages[1].images
                assert image.image.size == art.size and image.image.convert('RGB').tobytes() == art.convert('RGB').tobytes()
        target.replace(rendered)


def build(*, update_title=False):
    STAGE.mkdir(parents=True, exist_ok=True)
    ledger = sc.read(WORK / 'ledger.json')
    language, checksum = checked_source(ledger)
    print('Both source volumes verified against all four native columns.', flush=True)
    volume = SmithVolume(ledger, language, checksum)
    if update_title:
        prior = sc.read(DEST / 'edition-manifest.json')
        assert sc.digest(DEST / NATIVE) == prior['nativeSha256']
        assert sc.digest(DEST / PDF) == prior['pdfSha256']
        assert checksum == prior['sourceProgressiveSha256'] and volume.edition['ledgerSha256'] == prior['ledgerSha256']
        state = sc.unpack(sc.read(DEST / NATIVE))['state']
        volume.folios = prior['chapterAndFrontMatterFolios']
        place_title_art(state, artwork=TITLE_ART, title_units=TITLE_UNITS)
    else:
        state = volume.compose()
    verify(state, ledger, volume.folios)
    print(f'{len(state["pages"])} pages composed and checked.', flush=True)
    book = sc.FileSession(ROOT, recovery=False)
    book.remember = lambda path: None
    book.log.emit = lambda *args, **kwargs: None
    try:
        for font in state['fontSources']:
            book.fonts.register(book.fonts.document_path(font['path'], font['sha256']), font['sha256'])
        book._restore(state, take_ownership=True)
        book._state = book.capture()
        with TemporaryDirectory(dir=STAGE) as scratch:
            native = Path(scratch) / NATIVE
            book.save(native, preview_mode='two')
            before = book.capture()
            book.open(native, advance_revision=False)
            state = book.capture()
            assert state == before and book.saved_page_mode == 'two'
            native.replace(STAGE / NATIVE)
    finally:
        book.finish()
    verify(state, ledger, volume.folios)
    edition = state['printEdition']
    first_spans = {r['id']:r['fragments'][0] for r in edition['verses']}
    section_tops = {}
    for entry in volume.toc:
        span = first_spans['smith.' + entry['target'] + '.001']
        lines = edition['pages'][span['pageId']]['lines']
        section_tops[entry['bookmark']] = next(l['bounds'][1] for l in lines if l['end'] > span['start'])
    physical = render_duplex(state, STAGE / PDF, TITLE, use_printed_folios=True, section_tops=section_tops)
    page_numbers = {p['pageId']: i for i, p in enumerate(state['pages'], 1)}
    if update_title:
        replace_pdf_title(DEST / PDF, STAGE / PDF)
        old_state = sc.unpack(sc.read(DEST / NATIVE))['state']
        assert old_state['pages'][1:] == state['pages'][1:]
        old_edition = old_state['printEdition']
        for page in state['pages'][1:]:
            pid = page['pageId']
            assert old_edition['pages'][pid] == edition['pages'][pid], pid
        assert old_edition['sections'] == edition['sections']
        assert [r for r in old_edition['verses'] if r['id'] not in TITLE_UNITS] == edition['verses']
        tables = prior['tableNativePages']
    else:
        tables = {k: [page_numbers[pid] for pid in pages] for k, pages in volume.table_pages.items()}
    sc.write(STAGE / 'edition-manifest.json', dict(title=TITLE, author='Adam Smith',
             bookFonts=sc.book_fonts.receipt(state,preserve_issued=update_title),
             nativeSha256=sc.digest(STAGE / NATIVE), pdfSha256=sc.digest(STAGE / PDF),
             sourceProgressiveSha256=checksum, englishSourceSha256=ledger['sourceSha256'],
             ledgerSha256=volume.edition['ledgerSha256'], layoutReferenceSha256=sc.digest(REFERENCE),
             nativePages=len(state['pages']), pdfPages=physical, duplexSheets=(physical+1)//2,
             sourceWords=ledger['sourceWords'], exactNonContentsUnits=13425, originalContentsUnits=84,
             titleUnitsInArtwork=len(TITLE_UNITS), titleArtwork=title_art_metadata(state, artwork=TITLE_ART),
             **(dict(previousNativeSha256=prior['nativeSha256'], previousPdfSha256=prior['pdfSha256'],
                     identicalSubsequentPages=len(state['pages']) - 1) if update_title else {}),
             sourceTables=len(tables), tableRows=409, sourceFootnotes=36, tableNativePages=tables,
             firstNumberedNativePage=volume.start_body, contentsNativePages=list(range(4,4+volume.contents_pages)),
             chapterAndFrontMatterFolios=volume.folios, linkedContentsEntries=len(volume.toc),
             openingTitles=[dict(label=item['text'], printedFolio=volume.folios[item['key']]) for item in volume.toc],
             marginsPt=dict(inside=72,outside=54,top=48,bottom=71), typeSizePt=sc.BODY, leadingPt=sc.LEADING,
             saveReopenIdentical=True, bindingBlank=1, duplex='Long edge', printScaling='None'))
    print(f'{physical} duplex PDF pages verified.', flush=True)


def install():
    manifest = sc.read(STAGE / 'edition-manifest.json')
    proof = sc.read(STAGE / 'proof-validation.json')
    for name,key in ((NATIVE,'nativeSha256'),(PDF,'pdfSha256')):
        assert manifest[key] == proof[key] == sc.digest(STAGE / name)
    assert proof['visuallyReviewedPages'] == proof['renderedPages'] and proof['renderedPages']
    assert sc.digest(SOURCE_BOOK) == manifest['sourceProgressiveSha256']
    with TemporaryDirectory(dir=DEST.parent) as scratch:
        folder = Path(scratch) / DEST.name
        folder.mkdir()
        for name in (NATIVE, PDF, 'edition-manifest.json', 'proof-validation.json'):
            shutil.copy2(STAGE / name, folder / name)
        (folder / 'Printing notes.txt').write_text(
            f"{TITLE} — Letter Print Edition\n\n"
            f"{manifest['nativePages']} native pages. The duplex PDF has {manifest['pdfPages']} pages "
            f"and uses {manifest['duplexSheets']} Letter sheets.\n"
            "Print at Actual Size (100%), double-sided, flipping on the long edge. "
            "Keep the leading binding blank to preserve the facing pages and outside folios.\n"
            "The approved illustrated title is on PDF page 2. The three-line frontispiece is on PDF page 4.\n"
            f"The printed folios begin at 1 on PDF page {manifest['firstNumberedNativePage'] + 1}. "
            "The contents use those printed folios.\n", encoding='utf-8')
        if not DEST.exists():
            folder.rename(DEST)
            return
        if (sc.digest(DEST / NATIVE), sc.digest(DEST / PDF)) != (
                manifest.get('previousNativeSha256'), manifest.get('previousPdfSha256')):
            raise ValueError('The staged update must match the current print publication.')
        archive_root = (ROOT / 'Saves/Archive/Previous editions').resolve()
        archive = archive_root / ('Before Wealth of Nations approved title page' if
            'titleArtwork' not in sc.read(DEST / 'edition-manifest.json') else
            'Wealth of Nations title before ' + manifest['nativeSha256'][:12])
        if DEST.resolve().parent != (ROOT / 'Saves').resolve() or archive.resolve().parent != archive_root:
            raise ValueError('Unexpected publication or archive location')
        if archive.exists():
            raise FileExistsError(archive)
        extra = set(p.name for p in DEST.iterdir()) - set(p.name for p in folder.iterdir())
        if extra:
            raise ValueError(f'Existing publication has additional files: {sorted(extra)}')
        DEST.rename(archive)
        try:
            folder.rename(DEST)
        except BaseException:
            archive.rename(DEST)
            raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['build', 'update-title', 'install'])
    args = parser.parse_args()
    if args.operation != 'install':
        app = QApplication([])
        build(update_title=args.operation == 'update-title')
    else:
        install()
