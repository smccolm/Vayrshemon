"""Set the illustrated grammar, including a repaginated chapter guide and subject index."""
from base64 import b64decode
from collections import Counter
from dataclasses import dataclass
from math import ceil
from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtWidgets import QApplication

from tools import comprehensive_grammar as grammar
from tools import engraved_title
from tools import shakespeare_collected as sc
from tools.compose_historical_book import texts
from tools.dictionary_corpus import ROOT, sha
from tools.dictionary_lexicon import load_gzip
from tools.dictionary_rows import collate


TITLE = grammar.NAME
TITLE_ART = ROOT / 'Inputs/Print artwork' / (TITLE + ' Title Page - Approved.png')
APPROVED_SHA = 'ae34264e64f2da0d36cca14ef6f3d67c95f5e795e35672fbe94d387b764d9ba7'
TITLE_TEXT_SHA = '59b80fa34e071b17c9152564b3cae5c7b3aa1aa80cb8c224ae1c5266e903098e'
SOURCE = grammar.FOLDER / (grammar.TITLE + '.vay')
DEST = ROOT / 'Saves' / (TITLE + ' - Letter Print Edition')
STAGE = ROOT / '.local/grammar-print'
NATIVE = TITLE + '.vay'
PDF = TITLE + ' - Duplex Print.pdf'
MANIFEST = 'edition-manifest.json'
TOP, BOTTOM = 90, 719


def source_rows():
    """Print the verified edition, even if the live quotation sources have since changed."""
    work = SOURCE.parent / 'Working'
    receipt = sc.read(work / 'publication.json')
    if sha(SOURCE) != receipt['sha256']:
        raise ValueError('Progressive publication has independent changes')
    ledger = work / grammar.ROW_LEDGER
    if not ledger.is_file():
        raise ValueError('Missing grammar rows. Rebuild the progressive grammar with tools.comprehensive_grammar first.')
    rows = load_gzip(ledger)
    if grammar.ledger_digest(rows) != receipt['ledgerSha256']:
        raise ValueError('Grammar rows differ from the progressive publication receipt')
    state = sc.unpack(sc.read(SOURCE))['state']
    verify_source(rows, state, sc.read(work / 'page-index.json'), receipt)
    first_term = next(i for i,r in enumerate(rows) if r['kind']=='index-term')
    assert all(r['kind']=='index-term' for r in rows[first_term:])
    rows[first_term:] = sorted(rows[first_term:],key=lambda r:collate(r['text']))
    return rows, state['language'], receipt


def verify_source(rows, state, spreads, receipt):
    """Check all four columns, including the progressive guide and index page numbers."""
    by_id = {row['id']: row for row in rows}
    ids = list(by_id)
    ids[2:2] = ['guide-'+r['id'] for r in rows if r['kind']=='section']
    keys = [key for spread in spreads for key in spread['ids']]
    if len(by_id)!=len(rows) or keys!=ids or len(keys)!=receipt['rows']:
        raise ValueError('Grammar page index and published row order disagree')
    locations = {k:s['leftPage'] for s in spreads for k in s['ids']}
    if len(state['pages']) != 2*len(spreads):
        raise ValueError('Grammar page index does not cover the entire book')
    for i, spread in enumerate(spreads):
        if (spread['leftPage'],spread['rightPage']) != (2*i+1,2*i+2):
            raise ValueError('Grammar page index is out of sequence')
        pair = state['pages'][spread['leftPage']-1:spread['rightPage']]
        frames = [f for p in pair for f in sorted(p['frames'], key=lambda f:int(f['x']))]
        if [f['name'] for f in frames] != receipt['columns']:
            raise ValueError(f'Unexpected grammar columns on page {spread["leftPage"]}')
        for key, *actual in zip(spread['ids'], *map(texts, frames), strict=True):
            row = by_id[key.removeprefix('guide-')]
            target = row['id'] if key.startswith('guide-') else row.get('pointsTo')
            for column, field, value in zip(receipt['columns'], grammar.FIELDS, actual, strict=True):
                expected = row[field]
                if target:
                    page = locations[target]
                    expected += ' · ' + (sc.digits(page) if field=='text' else str(page))
                if value != expected:
                    raise ValueError(f'Grammar row {key}, {column}, spread {spread["leftPage"]} differs from the published rows')


@dataclass
class Line:
    row: dict
    start: int
    stop: int
    size: int
    inset: int
    ink: object
    gap: float
    justify: bool


def lines_for(proof, row, size, inset=0, gap=3, width=None):
    raw = row['text']
    measure = (sc.MEASURE if width is None else width) - inset
    if row.get('numberSpans'):
        import re
        protected=list(raw)
        for a,b in row['numberSpans']:
            assert ' ' in raw[a:b]
            protected[a:b]=raw[a:b].replace(' ','\u00a0')
        tokens=list(re.finditer(r'[^ ]+',''.join(protected)))
        i=0
        while i<len(tokens):
            j=i+1;start=tokens[i].start()
            while j<len(tokens) and proof.ink(raw[start:tokens[j].end()],size).width()<=measure-4:
                j+=1
            end=tokens[j-1].end();stop=tokens[j].start() if j<len(tokens) else len(raw)
            ink=proof.ink(raw[start:end],size)
            assert ink.width()<=measure,(row['id'],raw[start:end])
            yield Line(row,start,stop,size,inset,ink,gap if i==0 else 3,False)
            i=j
        return
    layout = proof.layout(raw, size, measure-4)
    for i in range(layout.lineCount()):
        segment = layout.lineAt(i)
        start = segment.textStart()
        stop = start + segment.textLength()
        visible = raw[start:stop].strip()
        ink = proof.ink(visible, size)
        if not visible or ink.width() > measure:
            raise ValueError(f'Unprintable line in {row["id"]}: {visible!r}')
        spaces = len(visible.split())-1
        justify = (row['kind']=='exposition' and i+1 < layout.lineCount() and spaces > 0
                   and (measure-ink.width())/spaces < 5)
        yield Line(row, start, stop, size, inset, ink, gap if i==0 else 3, justify)


def body_lines(proof, rows):
    lines = []
    for r in rows:
        kind = r['kind']
        if kind=='section':
            style = (32, 0, 12)
        elif kind=='verse-line':
            style = (27, 22, 5 if r['verseLine']==1 else 2)
        elif kind in ('example','idiom-example','witness','calculation'):
            style = (26, 14, 4)
        elif kind in ('technical-term','idiom-witness'):
            style = (30, 8, 6)
        else:
            style = (26, 0, 4)
        lines.extend(lines_for(proof, r, *style))
    return lines


def flow(lines):
    pages, sheet = [], []
    bottom = TOP
    for i, line in enumerate(lines):
        top = bottom + (line.gap if sheet else 0)
        last = i + 1
        row = line.row
        if line.start==0 and row['kind'] in ('section','index-term'):
            while last < len(lines) and lines[last].row is row:
                last += 1
            if row['kind']=='section':
                last = min(last+1, len(lines))
        next_row = lines[last-1].row
        if line.start==0 and next_row.get('verseLine')==1:
            # Keep a scored stanza on one page, including wrapped verse lines.
            while last < len(lines) and lines[last].row.get('verseLine',0):
                if lines[last].start==0 and lines[last].row is not next_row and lines[last].row['verseLine']==1:
                    break
                last += 1
        need = line.ink.height()+sum(l.gap+l.ink.height() for l in lines[i+1:last])
        if sheet and top+need > BOTTOM:
            pages.append(sheet)
            sheet, top = [], TOP
        if top+need > BOTTOM:
            raise ValueError('A heading or stanza exceeds one page: '+row['id'])
        sheet.append((line,top))
        bottom = top+line.ink.height()
    if sheet:
        pages.append(sheet)
    return pages


def folio_map(pages):
    folios = {}
    for n,sheet in enumerate(pages,1):
        for line,_ in sheet:
            folios.setdefault(line.row['id'],n)
    return folios


class GrammarVolume(sc.Volume):
    def __init__(self, language, receipt):
        template = ROOT/'Saves/Vayrshemon Idiom Inventory - Letter Print Edition/Vayrshemon Idiom Inventory.vay'
        self.state = sc.unpack(sc.read(template))['state']
        old = self.state['printEdition']
        heading = next(r for r in old['verses'] if r['id']=='nav/contents-1')
        pages = {p['pageId']:p for p in self.state['pages']}
        self.contents_title = ''.join(sc.pe.text_of(pages[f['pageId']])[f['start']:f['end']]
                                      for f in heading['fragments'])
        self.prototype = next(p for p in pages.values() if old['pages'][p['pageId']]['kind']=='body')
        self.proof = sc.Typesetter(sc.book_fonts.production_punctuation(self.state))
        self.edition = dict(version=1,layoutVersion=sc.pe.COLLECTED,typography=dict(sc.pe.COMPACT_TYPE),
                            languageVersion=TITLE,sourceSha256=receipt['sha256'],ledgerSha256=receipt['ledgerSha256'],
                            assets={},pages={},verses=[],sections=[])
        self.state.update(title=TITLE,documentId='document.comprehensive-grammar.letter',
                          language=language,revision=0,pages=[],printEdition=self.edition)
        self.page, self.records, self.start_body = None, {}, 1

    def draw_line(self, line, top, key=None):
        raw = line.row['text']
        if self.source and line.start==0:
            self.source += '\n'
        a = len(self.source)
        part = raw[line.start:line.stop]
        self.source += part
        self.fragment(key or line.row['id'],raw,a,len(self.source))
        visible = part.strip()
        start = a+len(part)-len(part.lstrip())
        ink = line.ink
        x, baseline = self.left+line.inset-ink.left(), top-ink.top()
        extra = sc.MEASURE-ink.width() if line.justify else 0
        gap = extra/(len(visible.split())-1) if line.justify else 0
        self.place(start,start+len(visible),x,baseline,line.size,ink.adjusted(0,0,extra,0),gap)

    def compose(self, rows):
        from tools.idiom_print import header_rule

        title, guide, *body = rows
        cut = next(i for i,r in enumerate(body) if r['id']=='subject-index')
        main_lines = body_lines(self.proof,body[:cut])
        folios = folio_map(flow(main_lines))
        for r in body[cut+1:]:
            r['text'] += ' · '+sc.digits(folios[r['pointsTo']])
        book = flow(main_lines + body_lines(self.proof,body[cut:]))
        folios = folio_map(book)
        sections = [r for r in body if r['kind']=='section']
        self.new_page('title','Title page')
        self.label('title',title['text'],56,317)
        self.new_page('blank','Blank')
        self.make_contents(sections,guide,folios)
        self.start_body = len(self.state['pages'])+2
        full_sections, tops = [], {}
        for n,sheet in enumerate(book,1):
            first = sheet[0][0].row
            self.new_page('opening' if any(line.row['kind']=='section' for line,_ in sheet) else 'body',first['reference'])
            assert self.page['folio']==n
            self.label(f'nav/running-title/{n}',title['text'],20,65,align='left')
            first_section,last_section = first['section'],sheet[-1][0].row['section']
            if first_section=='subject-index':
                label=sections[-1]['text']
            else:
                label=sc.digits(int(first_section[2:]))
                if last_section=='subject-index':
                    label+=' · '+sections[-1]['text']
                elif last_section!=first_section:
                    label+=' · '+sc.digits(int(last_section[2:]))
            self.label(f'nav/running-section/{n}',label,20,65,align='right')
            header_rule(self,77)
            for line,top in sheet:
                r = line.row
                if r['kind']=='section' and line.start==0:
                    name = r['reference']
                    full_sections.append(dict(name=name,number=len(full_sections)+1,pageId=self.pid))
                    tops[name] = top
                self.draw_line(line,top)
        self.finish_page()
        # Older readers store up to 100 native opening pages. Adjacent chapters
        # sharing a page use a single page destination and separate contents rows.
        for s in full_sections:
            if not self.edition['sections'] or self.edition['sections'][-1]['pageId']!=s['pageId']:
                self.edition['sections'].append(s.copy())
        self.state['activeFrameId']=self.state['pages'][0]['frames'][0]['frameId']
        return sections,full_sections,tops,folios,len(book)

    def make_contents(self, sections, guide, folios):
        from tools.idiom_print import header_rule

        num_pages = 0
        def new_contents():
            nonlocal num_pages
            num_pages += 1
            self.new_page('contents',f'Chapter guide {num_pages}')
            self.label(f'nav/contents/{num_pages}',self.contents_title,42,78)
            header_rule(self,91)
            return 103
        y = new_contents()
        for line in lines_for(self.proof,guide,25):
            self.draw_line(line,y)
            y += line.ink.height()+3
        y += 7
        for r in sections:
            number = sc.digits(folios[r['id']])
            lines = list(lines_for(self.proof,r,25,width=sc.MEASURE-42))
            number_box = self.proof.ink(number,24)
            heights = [max(lines[0].ink.height(),number_box.height()),*[l.ink.height() for l in lines[1:]]]
            if y+sum(heights)+3*(len(lines)-1)>BOTTOM:
                y=new_contents()
            first_y = y
            for line,h in zip(lines,heights,strict=True):
                self.draw_line(line,y,'nav/toc/'+r['id'])
                y += h+3
            self.label('nav/folio/'+r['id'],number,24,first_y-number_box.top(),
                       at=sc.MEASURE-36,width=36,align='right')
            y += 2


def place_title(state):
    """Keep the searchable engraved line and place the approved composition over it."""
    from tools.paradise_lost_print import embed_title_plate

    page = state['pages'][0]
    edition = state['printEdition']
    spec = edition['pages'][page['pageId']]
    line, = spec['lines']
    _, top, _, height = line['bounds']
    text = sc.pe.text_of(page)
    setting = engraved_title.place(state, [text], size=line['sizePt'], center_y=top+height/2)
    if engraved_title.verify(state, text) != TITLE_TEXT_SHA:
        raise ValueError('The engraved lettering differs from the approved Grammar title')
    if sha(TITLE_ART) != APPROVED_SHA:
        raise ValueError('The approved Grammar title artwork has changed')
    embed_title_plate(edition, spec, TITLE_ART)
    return setting


def verify(state, rows, folios, sections):
    sc.pe.validate(state)
    edition = state['printEdition']
    title = state['pages'][0]
    spec = edition['pages'][title['pageId']]
    assert not spec['lines'] and spec['kind']=='title'
    assert sc.pe.illustrated_title_text(spec, sc.pe.text_of(title))==rows[0]['text']
    plate, = spec['images']
    assert plate['asset']==APPROVED_SHA==sha(TITLE_ART)
    assert b64decode(edition['assets'][APPROVED_SHA]['png'], validate=True)==TITLE_ART.read_bytes()
    pages = {p['pageId']:sc.pe.text_of(p) for p in state['pages']}
    fragments = {r['id']:r['fragments'] for r in edition['verses']}
    rebuilt = {k:''.join(pages[f['pageId']][f['start']:f['end']] for f in fs) for k,fs in fragments.items()}
    expected = {r['id']:r['text'] for r in rows}
    assert {k:v for k,v in rebuilt.items() if k in expected}==expected
    assert [k for k in rebuilt if k in expected]==list(expected)
    for i,r in enumerate(rows[2:],2):
        f = fragments[r['id']][0]
        assert edition['pages'][f['pageId']]['folio']==folios[r['id']]
        if 'pointsTo' in r:
            assert rebuilt[r['id']].rsplit(' · ',1)[1]==sc.digits(folios[r['pointsTo']])
        if r['kind']=='section':
            assert folios[r['id']]==folios[rows[i+1]['id']]
        if r.get('verseLine')==1:
            last = rows[i+r['verseLength']-1]['id']
            assert f['pageId']==fragments[last][-1]['pageId']
    terms = [r['text'].rsplit(' · ',1)[0] for r in rows if r['kind']=='index-term']
    assert terms==sorted(terms,key=collate)
    by_folio = {edition['pages'][pid]['folio']:n for n,pid in enumerate(pages,1)}
    links = sc.pe.contents_links(state)
    assert [l['page'] for pid in pages for l in links.get(pid,[])]==[by_folio[folios[r['id']]] for r in sections]
    for r in sections:
        assert rebuilt['nav/toc/'+r['id']]==r['text']
        assert rebuilt['nav/folio/'+r['id']]==sc.digits(folios[r['id']])


def build():
    from tools.paradise_lost_print import title_art_metadata
    from tools.shakespeare_collected_pdf import render_duplex

    app = QApplication.instance() or QApplication([])
    rows,language,receipt = source_rows()
    volume = GrammarVolume(language,receipt)
    sections,full_sections,tops,folios,body_pages = volume.compose(rows)
    title_setting = place_title(volume.state)
    STAGE.mkdir(parents=True,exist_ok=True)
    print(f'Set {body_pages} body folios, {len(sections)} guide rows.',flush=True)
    with TemporaryDirectory(dir=STAGE) as temp:
        work = Path(temp)
        session = sc.FileSession(ROOT,source_fonts=False,recovery=False)
        session.remember = lambda *a,**kw:None
        session.log.emit = lambda *a,**kw:None
        try:
            for font in volume.state['fontSources']:
                session.fonts.register(session.fonts.document_path(font['path'],font['sha256']),font['sha256'])
            session._restore(volume.state,take_ownership=True)
            session._state = volume.state
            session.save(work/NATIVE,preview_mode='two')
            before = session.capture()
            session.open(work/NATIVE,advance_revision=False)
            saved = session.capture()
            assert before==saved and session.saved_page_mode=='two'
            verify(saved,rows,folios,sections)
        finally:
            session.finish()
        # PDF outlines can also target the exact heights of multiple chapter
        # headings on one sheet. All painted pages come from the reopened master.
        pdf_state = saved | {'printEdition':saved['printEdition'] | {'sections':full_sections}}
        physical = render_duplex(pdf_state,work/PDF,TITLE,use_printed_folios=True,section_tops=tops)
        assert sha(SOURCE)==receipt['sha256']
        kinds = Counter(r['kind'] for r in rows)
        report = dict(title=TITLE,sourceSha256=receipt['sha256'],bookFonts=sc.book_fonts.receipt(saved), nativeSha256=sha(work/NATIVE),pdfSha256=sha(work/PDF),
                      publication='Native text and examples',titleSetting=title_setting,
                      titleArtwork=title_art_metadata(saved, artwork=TITLE_ART),
                      nativePages=len(saved['pages']),physicalPages=physical,
                      bindingBlank=1,duplexSheets=ceil(physical/2),bodyFolios=body_pages,nativeReopenIdentical=True,
                      verifiedProgressiveRows=receipt['rows'],verifiedPrintContentRows=len(rows),rowKinds=dict(kinds),
                      verifiedIndexEntries=kinds['index-term'],indexFiling='Thimfora, letter by letter',
                      verifiedContentsLinks=len(sections),
                      pdfTextAndGeometryVerified=True,chapterGuide=[dict(chapter=r['id'],heading=r['reference'],
                      folio=folios[r['id']]) for r in sections],
                      subjectIndex=[dict(entry=r['id'],term=r['source'],target=r['pointsTo'],
                      folio=folios[r['pointsTo']]) for r in rows if 'pointsTo' in r])
        sc.write(work/MANIFEST,report)
        DEST.mkdir(parents=True,exist_ok=True)
        old = sc.read(DEST/MANIFEST) if (DEST/MANIFEST).exists() else {}
        for name,key in ((NATIVE,'nativeSha256'),(PDF,'pdfSha256')):
            if (DEST/name).exists() and sha(DEST/name)!=old.get(key):
                raise ValueError('Independent edits in '+str(DEST/name))
        for name in (NATIVE,PDF,MANIFEST):
            (work/name).replace(DEST/name)
        print(f'Published {len(saved["pages"])} native pages and {physical} PDF pages.',flush=True)


if __name__=='__main__':
    build()
