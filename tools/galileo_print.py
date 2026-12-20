"""Compose the Galileo Letter reading edition from the published four-column book."""
from base64 import b64encode
from bisect import bisect_right
from functools import lru_cache
from itertools import groupby
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import re
import shutil

from PySide6.QtWidgets import QApplication
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject
from tools import engraved_title, shakespeare_collected as sc
from tools.compose_historical_book import texts
from tools.editorial_language import TOKEN
from tools.galileo_proof import read
from tools.galileo_source import BOOK, ROOT, TITLE, WORK, inventory
from tools.galileo_title_page import edition_units
from tools.galileo_working import Reading
from tools.locke_print import LockeVolume
from tools.riemann_print import RiemannVolume
from tools.shakespeare_collected_pdf import render_duplex

DEST = ROOT/'Saves'/(TITLE+' - Letter Print Edition')
STAGE = ROOT/'.local/galileo-print'
NATIVE = TITLE+'.vay'
PDF = TITLE+' - Duplex Print.pdf'
SOURCE = BOOK/(BOOK.name+'.vay')
REFERENCE = ROOT/'Saves/Paradise Lost - Letter Print Edition/Paradise Lost.vay'
APPENDIX = 'Facsimile leaves'
TITLE_BYLINE = 'gal.9000.001'
PREVIOUS_EDITION = DEST.parent/'Archive/Previous editions/Before Galileo two-line title'/DEST.name


def manuscript():
    report = read('completion-report.json')
    review = read('Editorial review/passage-comparison-summary.json')
    assert sc.digest(SOURCE) == report['sha256'] == review['releasedNativeSha256']
    assert sc.digest(WORK/'ledger.json.gz') == review['ledgerSha256']
    units = edition_units(read('ledger.json.gz')['units'])
    state = sc.unpack(sc.read(SOURCE))['state']
    rows = iter(units)
    for left,right in zip(state['pages'][::2], state['pages'][1::2], strict=True):
        columns = [texts(f) for p in (left,right) for f in sorted(p['frames'],key=lambda f:int(f['x']))]
        for passage in zip(*columns,strict=True):
            row = next(rows)
            assert passage == (row['text'],row['text'],row['gloss'],row['source']),row['id']
    assert next(rows,None) is None and len(units) == report['alignedPassages']
    byline, = [u for u in units if u['id']==TITLE_BYLINE]
    assert byline['chapter']=='Title' and byline['source']=='Galileo Galilei'
    return [u for u in units if u['id']!=TITLE_BYLINE],state['language'],review


def numerals(units,lang):
    numbers = read('unta-readings.json')
    used = read('used-vocabulary.json.gz')
    lang.lexicon.update(used)
    lang.glosses.update({k:v['label'] for k,v in used.items()})
    forms = lru_cache(None)(lambda t:lang.compile(t,initial=False)['text'])
    minima = str.maketrans({v:k for k,v in lang.pairs.items()})
    result = {}
    for r in units:
        if not any(k in numbers for k in r['keys']):
            continue
        text = r['text'].translate(minima)
        position = 0
        spans = []
        for token in TOKEN.findall(r['analysis']):
            key = token.split(':',1)[0]
            if key not in numbers:
                continue
            value = forms(token).translate(minima)
            match = re.search(r'(?<!\w)'+re.escape(value)+r'(?!\w)',text[position:])
            assert match,(r['id'],token,value)
            start,end = position+match.start(),position+match.end()
            spans.append((start,end,key))
            position = end
        assert [k for _,_,k in spans] == [k for k in r['keys'] if k in numbers],r['id']
        result[r['id']] = spans
    return result


class GalileoVolume(LockeVolume):
    wrap = RiemannVolume.wrap

    def __init__(self,units,language,review):
        assert sc.digest(REFERENCE) == sc.read(REFERENCE.parent/'edition-manifest.json')['nativeSha256']
        self.state = sc.unpack(sc.read(REFERENCE))['state']
        self.prototype = self.state['pages'][6]
        self.proof = sc.Typesetter(sc.book_fonts.production_punctuation(self.state))
        self.edition = dict(version=1,layoutVersion=sc.pe.COLLECTED,typography=dict(sc.pe.COMPACT_TYPE),
                            languageVersion='Reviewed Galileo astronomical prose',sourceSha256=review['releasedNativeSha256'],
                            ledgerSha256=review['ledgerSha256'],assets={},pages={},verses=[],sections=[])
        self.state.update(title=TITLE,documentId='document.galileo.letter',revision=0,language=language,
                          pages=[],printEdition=self.edition)
        self.records,self.folios,self.bookmarks = {},{},{}
        self.page = self.work = None
        self.start_body = 5
        self.groups = {k:list(g) for k,g in groupby(units,key=lambda r:r['chapter'])}
        self.cues = {r['line'] for r in inventory() if r['cue']}
        self.lang = Reading().lang
        self.spans = numerals(units,self.lang)
        self.contents_heading = self.lang.compile('writing:pl/list')['text']
        self.leaf = self.lang.compile('gal_facsimile')['text']
        self.labels = {k:rows[1 if k.endswith('Dialogue') else 0]['text'].rstrip('.')
                       for k,rows in list(self.groups.items())[2:]}
        self.labels['Index'] = self.groups['Index'][0]['text'].split(' i ')[0]
        self.labels[APPENDIX] = self.lang.compile('gal_facsimile:pl')['text']
        self.plates = [p for p in read('facsimile-register.json')['leaves'] if p['role']!='Historical title']

    def passage(self,rows,keep_next=False):
        starts,ends,protected,pieces = [],[],[],[]
        length = 0
        for r in rows:
            start = length + bool(pieces)
            starts.append(start)
            length = start+len(r['text'])
            ends.append(length)
            pieces.append(r['text'])
            protected.extend((start+a,start+b,k) for a,b,k in self.spans.get(r['id'],()))
        text = ' '.join(pieces)
        for a,end,b,size in self.wrap(text,protected,sc.MEASURE,sc.BODY):
            segment = text[a:end]
            bounds = self.proof.ink(segment,size)
            y = max(self.y,self.last_bottom+1-bounds.top())
            reserve = sc.LEADING if keep_next and b==len(text) else 0
            if y+bounds.bottom()+reserve > 792-sc.BOTTOM:
                self.new_page('body',self.work['title'])
                y = max(self.y,sc.TOP-bounds.top())
            if self.source and a==0:
                self.source+='\n'
            start = len(self.source)
            self.source+=text[a:b]
            i = bisect_right(ends,a)
            while i<len(rows) and starts[i]<b:
                row = rows[i]
                self.fragment(row['id'],row['text'],start+max(a,starts[i])-a,start+min(b,ends[i])-a)
                i+=1
            gap = 0
            slack = sc.MEASURE-bounds.width()
            spaces = segment.count(' ')
            if b<len(text) and spaces and slack/spaces<=5 and not any(a<=lo<end and ' ' in text[lo:hi] for lo,hi,_ in protected):
                gap = slack/spaces
                bounds = bounds.adjusted(0,0,slack,0)
            self.place(start,start+len(segment),self.left-bounds.left(),y,size,bounds,gap)
            self.y = y+sc.LEADING
        self.y+=4

    def front(self):
        title, = self.groups['Title']
        self.new_page('title','Title page')
        self.block(title['id'],title['text'],42,265)
        self.new_page('blank','Blank')
        self.new_page('frontispiece','Historical title and epigraphs')
        y = 112
        for row,size,gap in zip(self.groups['Historical title page'],(32,28,28,29,28,29),(30,52,19,35,19,0),strict=True):
            y = self.block(row['id'],row['text'],size,y,width=454,at=16)+gap
        self.new_page('contents','Contents')

    def chapter(self,name,rows):
        self.opening(name)
        groups = iter(list(items) for _,items in groupby(rows,key=lambda r:r['sourceLine']))
        y = 94
        for i in range(3 if name.endswith('Dialogue') else 1):
            row, = next(groups)
            size = (32,43,28)[i] if name.endswith('Dialogue') else 39
            y = self.block(row['id'],row['text'],size,y)+30
        self.y = y+4
        for group in groups:
            row = group[0]
            if row['sourceLine'] in self.cues:
                reply = next(groups)
                assert reply[0]['sourceLine'] not in self.cues
                group+=reply
            index_heading = name=='Index' and len(group)==1 and row['source'].isupper()
            if index_heading:
                self.y+=4
            self.passage(group,keep_next=index_heading)

    def plates_section(self):
        self.opening(APPENDIX)
        for i,plate in enumerate(self.plates):
            leaf = plate['scanLeaf']
            name = f'{plate["role"]} · scan leaf {leaf}'
            if i:
                self.new_page('body',name)
            self.name = name
            raw = (BOOK/'Source figures'/plate['file']).read_bytes()
            assert sc.digest(BOOK/'Source figures'/plate['file'])==plate['sha256']
            w,h = plate['pixels']
            scale = min(sc.MEASURE/w,625/h)
            self.edition['assets'][plate['sha256']] = dict(png=b64encode(raw).decode('ascii'),width=w,height=h)
            self.label(f'nav/leaf/{leaf}',self.leaf+' '+sc.digits(leaf),29,72)
            self.page['images'] = [dict(asset=plate['sha256'],rect=[self.left+(sc.MEASURE-w*scale)/2,90,w*scale,h*scale])]

    def compose(self):
        self.front()
        for name,rows in list(self.groups.items())[2:]:
            self.chapter(name,rows)
            print(name,'through native page',len(self.state['pages'])+1,flush=True)
        self.plates_section()
        self.finish_page()
        pages = self.state['pages']
        self.state['pages'] = pages[:3]
        self.new_page('contents','Contents')
        self.label('nav/contents',self.contents_heading,48,116)
        y = 191
        for name,folio in self.folios.items():
            y0 = y
            y = self.block('nav/toc/'+name,self.labels[name],32,y,width=368,at=20,center=False)+37
            self.label('nav/folio/'+name,sc.digits(folio),29,y0,at=396,width=66,align='right')
        self.finish_page()
        self.state['pages'].extend(pages[4:])
        self.state['activeFrameId'] = pages[0]['frames'][0]['frameId']
        self.edition['verses'].sort(key=lambda r:(r['fragments'][0]['pageId'],r['fragments'][0]['start']))
        words = self.groups['Title'][0]['text'].split()
        # Keep the complete noun phrase for the two chief world systems together.
        self.title_type = engraved_title.place(self.state,[' '.join(words[:4]),' '.join(words[4:])],
                                              size=60,center_y=301)
        return self.state


def verify(state,units,volume):
    sc.pe.validate(state)
    ed = state['printEdition']
    title_id = state['pages'][0]['pageId']
    title_ranges = []
    position = 0
    for line in volume.title_type['nativeLines']:
        title_ranges.append((position,position+len(line)))
        position+=len(line)+1
    pages = {p['pageId']:sc.pe.text_of(p) for p in state['pages']}
    records = [r for r in ed['verses'] if r['id'].startswith('gal.')]
    quantities = 0
    for r,u in zip(records,units,strict=True):
        spans = r['fragments']
        assert r['id']==u['id'] and ''.join(pages[f['pageId']][f['start']:f['end']] for f in spans)==u['text'],u['id']
        for a,b,key in volume.spans.get(u['id'],()):
            offset = 0
            for f in spans:
                length = f['end']-f['start']
                if offset<=a and b<=offset+length:
                    start = f['start']-offset
                    ranges = [(l['start'],l['end']) for l in ed['pages'][f['pageId']]['lines']]
                    if f['pageId']==title_id:
                        ranges+=title_ranges
                    assert any(lo<=start+a and start+b<=hi for lo,hi in ranges),(u['id'],key)
                    break
                offset+=length
            else:
                raise ValueError(('Quantity broken across pages',u['id'],key))
            quantities+=1
    assert pages[title_id]==units[0]['text'] and all(r['id']!=TITLE_BYLINE for r in records)
    assert engraved_title.verify(state,units[0]['text'])==volume.title_type['assetSha256']
    links, = sc.pe.contents_links(state).values()
    assert [link['page'] for link in links]==[v+volume.start_body-1 for v in volume.folios.values()]
    images = [s['images'][0]['asset'] for s in (ed['pages'][k] for k in pages) if s['kind']!='title' and s['images']]
    assert images == [p['sha256'] for p in volume.plates]
    assert quantities==read('completion-report.json')['untaOccurrences']
    return dict(sourceUnits=len(records),omittedTitleByline=TITLE_BYLINE,unbrokenUntaQuantities=quantities,
                facsimileLeaves=len(images),contentsLinks=len(links))


def replace_title_page(previous,rendered):
    """Carry forward the issued printing and save a clean PDF with the new title."""
    with TemporaryDirectory(dir=rendered.parent) as tmp:
        target = Path(tmp)/rendered.name
        with PdfReader(previous) as prior, PdfReader(rendered) as fresh:
            writer=PdfWriter(clone_from=prior)
            assert len(prior.pages)==len(fresh.pages) and prior.page_labels==fresh.page_labels
            page = writer.pages[1]
            assert page.mediabox==fresh.pages[1].mediabox
            for key in ('/Contents','/Resources'):
                page[NameObject(key)] = fresh.pages[1].raw_get(key).clone(writer)
            writer.compress_identical_objects(remove_duplicates=False,remove_unreferenced=True)
            writer.write(target)
            writer.close()
        target.replace(rendered)


def build(*,update_byline=False):
    STAGE.mkdir(parents=True,exist_ok=True)
    units,language,review = manuscript()
    volume = GalileoVolume(units,language,review)
    revision = {}
    if update_byline:
        prior = sc.read(DEST/'edition-manifest.json')
        assert sc.digest(DEST/NATIVE)==prior['nativeSha256'] and sc.digest(DEST/PDF)==prior['pdfSha256']
        assert prior['sourceProgressiveSha256']==review['releasedNativeSha256'] and prior['ledgerSha256']==review['ledgerSha256']
        revision = dict(previousNativeSha256=prior['nativeSha256'],previousPdfSha256=prior['pdfSha256'])
    state = volume.compose()
    checks = verify(state,units,volume)
    book = sc.FileSession(ROOT,recovery=False)
    book.remember=lambda *args:None
    book.log.emit=lambda *args,**kwargs:None
    try:
        for f in state['fontSources']:
            book.fonts.register(book.fonts.document_path(f['path'],f['sha256']),f['sha256'])
        book._restore(state,take_ownership=True)
        book._state=book.capture()
        with TemporaryDirectory(dir=STAGE) as tmp:
            native = Path(tmp)/NATIVE
            book.save(native,preview_mode='two')
            before = book.capture()
            book.open(native,advance_revision=False)
            state = book.capture()
            assert before==state and state['language']==language and book.saved_page_mode=='two'
            native.replace(STAGE/NATIVE)
    finally:
        book.finish()
    assert verify(state,units,volume)==checks
    print('Reopened native manuscript',len(state['pages']),flush=True)
    physical = render_duplex(state,STAGE/PDF,TITLE,use_printed_folios=True,unta_page_labels=True)
    if update_byline:
        replace_title_page(DEST/PDF,STAGE/PDF)
    sc.write(STAGE/'edition-manifest.json',dict(title=TITLE,author='Galileo Galilei',**checks,
             bookFonts=sc.book_fonts.receipt(state),
             nativeSha256=sc.digest(STAGE/NATIVE),pdfSha256=sc.digest(STAGE/PDF),
             sourceProgressiveSha256=review['releasedNativeSha256'],ledgerSha256=review['ledgerSha256'],
             nativePages=len(state['pages']),pdfPages=physical,duplexSheets=(physical+1)//2,
             chapterFolios=volume.folios,titleTypography=volume.title_type,saveReopenIdentical=True,**revision))
    print('Verified PDF',physical,flush=True)


def install():
    m = sc.read(STAGE/'edition-manifest.json')
    proof = sc.read(STAGE/'proof-validation.json')
    assert sc.digest(SOURCE)==m['sourceProgressiveSha256']
    for name,key in ((NATIVE,'nativeSha256'),(PDF,'pdfSha256')):
        assert sc.digest(STAGE/name)==m[key]==proof[key]
    assert proof['visuallyReviewedPages'] == proof['renderedNativePages'] and proof['pdfFacsimilePixelMatches']==m['facsimileLeaves']
    notes = (f"{TITLE} — Galileo Galilei\n\nUS Letter, {m['pdfPages']} physical pages, {m['duplexSheets']} sheets. "
             "Print at Actual Size (100%), on both sides, flipping on the long edge. Keep the leading binding blank.\n\n"
             "Printed folio 1 begins on physical PDF page 6. The contents give this edition’s Unta folios. "
             "Historical references in Galileo’s index retain Salusbury’s pagination. "
             "The appendix reproduces the source leaves in scan order. The number at the head of each leaf "
             "is the scan reference used in the text. The number at the foot is the current printed folio.\n")
    archive = None
    if DEST.exists():
        if not (m.get('previousNativeSha256')==sc.digest(DEST/NATIVE) and m.get('previousPdfSha256')==sc.digest(DEST/PDF)):
            raise FileExistsError(DEST)
        assert proof['identicalOtherNativePages']==m['nativePages']-1 and proof['identicalOtherPdfPages']==m['pdfPages']-1
        archive = PREVIOUS_EDITION
        assert archive.resolve().is_relative_to((ROOT/'Saves/Archive/Previous editions').resolve())
        if archive.exists():
            raise FileExistsError(archive)
    with TemporaryDirectory(dir=DEST.parent) as tmp:
        directory = Path(tmp)/DEST.name
        directory.mkdir()
        for name in (NATIVE,PDF,'edition-manifest.json','proof-validation.json'):
            shutil.copy2(STAGE/name,directory/name)
        (directory/'Printing notes.txt').write_text(notes,'utf8')
        if archive:
            archive.parent.mkdir(parents=True,exist_ok=True)
            DEST.rename(archive)
        try:
            directory.rename(DEST)
        except OSError:
            if archive:
                archive.rename(DEST)
            raise


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('operation',choices=['build','install'])
    cli.add_argument('--update-title','--update-byline',dest='update_byline',action='store_true',
                     help='Replace the issued title page with the engraved title alone.')
    args=cli.parse_args()
    app=QApplication([]) if args.operation=='build' else None
    if app:
        build(update_byline=args.update_byline)
    else:
        install()
