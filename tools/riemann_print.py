"""Set and verify the reviewed mathematical manuscript as a single Letter volume."""
from collections import Counter, defaultdict
from base64 import b64decode
from functools import lru_cache
import gzip
from itertools import groupby
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

from PySide6.QtCore import QRectF
from PySide6.QtWidgets import QApplication

from tools import shakespeare_collected as sc
from tools.dampier_completion_audit import state_chunks
from tools.editorial_language import EditorialLanguage, TOKEN
from tools.locke_print import LockeVolume
from tools.paradise_lost_print import embed_title_plate, title_art_metadata
from tools.riemann_source import BOOK, ROOT, SOURCE, TITLE, WORK
from tools.shakespeare_collected_pdf import render_duplex
from tools.unta_language import digits as base12

DEST = ROOT/'Saves'/(TITLE+' - Letter Print Edition')
STAGE = ROOT/'.local/riemann-illustrated-print'
NATIVE = TITLE+'.vay'
PDF = TITLE+' - Duplex Print.pdf'
REFERENCE = ROOT/'Saves/Paradise Lost - Letter Print Edition/Paradise Lost.vay'
SOURCE_BOOK = BOOK/(BOOK.name+'.vay')
TITLE_ART = ROOT/'Inputs/Print artwork/Riemann Title Page - Approved.png'
LIMIT = 792-sc.BOTTOM


def gz(path):
    with gzip.open(path,'rt',encoding='utf8') as stream:
        return json.load(stream)


def manuscript():
    summary=sc.read(WORK/'Editorial review/passage-comparison-summary.json')
    for path,key in ((SOURCE_BOOK,'nativeSha256'),(WORK/'ledger.json.gz','ledgerSha256'),(SOURCE,'sourceSha256')):
        assert sc.digest(path)==summary[key],path
    assert summary['compared']==summary['blindReconstructions']==45669
    ledger=gz(WORK/'ledger.json.gz')
    # The progressive book uses a streamed native state. Load its actual language
    # object without materializing the 23,070 four-column pages in memory.
    marker='"language":{"version":"1.0.0","objects":'
    chunks=iter(state_chunks(sc.read(SOURCE_BOOK)['stateEncoding']))
    pending=''
    for chunk in chunks:
        pending+=chunk
        pos=pending.find(marker)
        if pos<0:
            pending=pending[-len(marker):]
            continue
        pending=pending[pos+len('"language":'):]
        while True:
            try:
                language,_=json.JSONDecoder().raw_decode(pending)
                return ledger,language,summary
            except json.JSONDecodeError:
                pending+=next(chunks)
    raise ValueError('Missing progressive language state')


def numeral_ranges(units):
    forms=gz(WORK/'unta-readings.json.gz')
    lang=EditorialLanguage(ROOT/'Saves/Archive/Shakespeare Project 0.13/Language')
    lang.lexicon.update(gz(WORK/'compiled-language.json.gz'))
    compile_token=lru_cache(None)(lambda token,initial:lang.compile(token,initial)['text'])
    ranges={}
    for u in units:
        if not any(k.startswith('unta_') for k in u['keys']):
            continue
        out=[]; at=0; initial=True; spans=[]
        for t in TOKEN.findall(u['analysis']):
            if t in '.,?!;:':
                out.append(t);at+=1
                initial=initial or t in '.!?'
                continue
            if at:out.append(' ');at+=1
            word=compile_token(t,initial);initial=t.endswith(':')
            key=t.split(':')[0]
            if key.startswith('unta_'):
                assert key in forms['forms']
                spans.append((at,at+len(word),key))
            out.append(word);at+=len(word)
        assert ''.join(out)==u['text'],u['id']
        ranges[u['id']]=spans
    assert {(i,k) for i,spans in ranges.items() for _,_,k in spans}==set(map(tuple,forms['occurrences']))
    return ranges,forms['forms']


class RiemannVolume(LockeVolume):
    def __init__(self,ledger,language,summary):
        assert sc.digest(REFERENCE)==sc.read(REFERENCE.parent/'edition-manifest.json')['nativeSha256']
        self.state=sc.unpack(sc.read(REFERENCE))['state']
        self.prototype=self.state['pages'][0]
        self.proof=sc.Typesetter(sc.book_fonts.production_punctuation(self.state))
        self.edition=dict(version=1,layoutVersion=sc.pe.COLLECTED,typography=dict(sc.pe.COMPACT_TYPE),
                          languageVersion=ledger['languageVersion'],sourceSha256=summary['nativeSha256'],
                          ledgerSha256=summary['ledgerSha256'],pages={},verses=[],sections=[],assets={})
        self.state.update(title=TITLE,documentId='document.riemann.letter',revision=0,pages=[],
                          language=language,printEdition=self.edition)
        self.records={}; self.page=self.work=None; self.folios={}; self.aids={}
        self.units=ledger['units']; self.spans,self.forms=numeral_ranges(self.units)
        self.title, self.contents_title = self.units[:2]
        self.entries=[r for r in self.units if r['kind']=='Contentsentry']
        self.chapters=[list(rows) for k,rows in groupby(self.units,key=lambda u:u['chapter']) if k.startswith('Chapter ')]
        assert len(self.chapters)==len(self.entries)==299
        self.toc=[self.toc_label(n,row) for n,row in enumerate(self.entries,1)]
        self.columns=self.plan_contents()
        self.contents_pages=(len(self.columns)+1)//2
        self.start_body=3+self.contents_pages
        self.start_body+=self.start_body%2==0

    def toc_label(self,n,row):
        text,folio=row['text'].rsplit(', ',1)
        assert text.startswith(sc.digits(n)+'. ') and folio==sc.digits(int(row['source'].split('\t')[-1]))
        return text

    def plan_contents(self):
        rows=[];column_count=1;baseline=119
        for n,label in enumerate(self.toc,1):
            size=23
            while True:
                lines=list(self.lines(label,size,183))
                if all(self.proof.ink(s,size).width()<=183 for _,s in lines):break
                size-=1
            bottom=0
            for j,(_,text) in enumerate(lines):
                rect=self.proof.ink(text,size)
                y=0 if not j else max(y+size*.68,bottom+1-rect.top())
                bottom=y+rect.bottom()
            if baseline+bottom>LIMIT-5:
                column_count+=1;baseline=119
            advance=max(26,bottom+20)
            rows.append((n,label,size,advance,bottom))
            baseline+=advance
        # Use both columns of the last page. Minimize differences in their
        # heights so the final three entries do not sit alone on an empty page.
        column_count+=column_count%2
        total=[0]
        for _,_,_,advance,_ in rows:total.append(total[-1]+advance)
        mean=total[-1]/column_count
        costs={0:0};parent={}
        for col in range(1,column_count+1):
            nxt={}
            for end in range(col,len(rows)+1):
                for start in range(end-1,col-2,-1):
                    height=total[end]-total[start]
                    if 119+height-rows[end-1][3]+rows[end-1][4]>LIMIT-5:break
                    if start not in costs:continue
                    cost=costs[start]+(height-mean)**2
                    if cost<nxt.get(end,float('inf')):
                        nxt[end]=cost;parent[col,end]=start
            costs=nxt
        result=[];end=len(rows)
        for col in range(column_count,0,-1):
            start=parent[col,end];baseline=119;column=[]
            for n,label,size,advance,_ in rows[start:end]:
                column.append((n,label,size,baseline));baseline+=advance
            result.append(column);end=start
        return result[::-1]

    def contents(self,index):
        self.new_page('contents','Contents '+str(index+1))
        self.label('nav/contents/'+str(index),self.contents_title['text'],43,83)
        for col,items in enumerate(self.columns[index*2:index*2+2]):
            x=251*col
            for n,label,size,y in items:
                self.block('nav/toc/'+str(n),label,size,y,width=183,at=x,center=False)
                self.label('nav/folio/'+str(n),sc.digits(self.folios[n]),24,y,at=x+185,width=50,align='right')
        divider=dict(frames=[dict(x=sc.mp(self.left),width=sc.mp(sc.MEASURE))])
        self.page['paths']=[sc.contents_divider(divider,self.page)]

    def wrap(self,text,protected,width,size):
        # Measure natural glyph advances, permitting breaks only at spaces
        # outside the exact, inflected lexical span of a quantity.
        atomic=list(text)
        for a,b,_ in protected:
            for i in range(a,b):
                if atomic[i]==' ':atomic[i]='\u00a0'
        atoms=list(re.finditer(r'[^ ]+',''.join(atomic)))
        layout=self.proof.layout(text,size)
        line=layout.lineAt(0)
        x=lambda pos:line.cursorToX(pos)[0]
        i=0
        while i<len(atoms):
            a=atoms[i].start();j=i+1
            while j<len(atoms) and x(atoms[j].end())-x(a)<=width-2:j+=1
            end=atoms[j-1].end()
            while j>i+1 and self.proof.ink(text[a:end],size).width()>width:
                j-=1;end=atoms[j-1].end()
            used=size
            while self.proof.ink(text[a:end],used).width()>width:
                used-=1
                if used<8:raise ValueError(('Unprintable source word',text[a:end]))
            yield a,end,(atoms[j].start() if j<len(atoms) else len(text)),used
            i=j

    def passage(self,rows):
        pieces=[];protected=[];offset=0
        for row in rows:
            if pieces:pieces.append(' ');offset+=1
            protected.extend((a+offset,b+offset,(row['id'],a,k)) for a,b,k in self.spans.get(row['id'],()))
            pieces.append(row['text']);offset+=len(row['text'])
        text=''.join(pieces)
        key='rh.paragraph.'+str(rows[0]['sourceParagraph'])
        for a,end,b,size in self.wrap(text,protected,sc.MEASURE,sc.BODY):
            visible=text[a:end];rect=self.proof.ink(visible,size)
            inside=[(lo,hi,info) for lo,hi,info in protected if a<=lo<end]
            assert all(hi<=end for _,hi,_ in inside)
            aid=None
            if size<sc.BODY and inside:
                assert len(inside)==1
                uid,start,quantity_key=inside[0][2]
                numerator,kind,denominator,_,_=self.forms[quantity_key]
                assert kind=='cardinal' and denominator==1
                aid=('aid/quantity/'+uid+'/'+str(start),sc.digits(numerator))
            close_set=size<12
            if close_set:
                assert aid and len(inside)==1
                size=12
                rect=self.proof.ink(visible,size)
            baseline=max(self.y,self.last_bottom+.5-rect.top())
            if baseline+rect.bottom()+(25 if aid else 0)>LIMIT:
                self.new_page('body',self.work['title'])
                baseline=max(self.y,sc.TOP-rect.top())
            if aid:
                aid_key,figure=aid
                self.label(aid_key,figure,sc.BODY,baseline,align='left')
                self.aids[aid_key]=dict(value=numerator,figure=figure,pageId=self.pid,wordSizePt=size)
                baseline=max(baseline+20,self.last_bottom+2-rect.top())
            if self.source and (a==0 or aid):self.source+='\n'
            start=len(self.source);self.source+=text[a:b]
            self.fragment(key,text,start,start+b-a)
            gap=0; slack=sc.MEASURE-rect.width(); spaces=visible.count(' ')
            if b<len(text) and spaces and slack/spaces<=5 and not any(' ' in text[lo:hi] for lo,hi,_ in inside):
                gap=slack/spaces;rect=rect.adjusted(0,0,slack,0)
            if close_set:
                # The largest authored reading has 29 words. Set their ink on
                # one baseline at the native format's minimum size with real
                # interword gaps, paired with the ordinary-size digit figure.
                words=list(re.finditer(r'\S+',visible))
                boxes=[self.proof.ink(m[0],size) for m in words]
                spacing=(sc.MEASURE-sum(box.width() for box in boxes))/(len(words)-1)
                assert spacing>=1,(visible,spacing)
                position=self.left
                for word,box in zip(words,boxes,strict=True):
                    self.place(start+word.start(),start+word.end(),position-box.left(),baseline,size,box)
                    position+=box.width()+spacing
                self.last_bottom=baseline+max(box.bottom() for box in boxes)
            else:
                self.place(start,start+len(visible),self.left-rect.left(),baseline,size,rect,gap)
            self.y=baseline+sc.LEADING

    def heading(self,r,size):
        value=r['text']; ranges=self.spans.get(r['id'],())
        lines=list(self.wrap(value,ranges,sc.MEASURE-8,size))
        # Reserve the entire heading and two body lines before placing it.
        height=len(lines)*size*.78+2*sc.LEADING+10
        if self.y+height>LIMIT:self.new_page('body',self.work['title'])
        if self.source:self.source+='\n'
        start=len(self.source);self.source+=value;self.fragment(r['id'],value,start,len(self.source))
        for a,end,_,used in lines:
            bounds=self.proof.ink(value[a:end],used)
            y=max(self.y,self.last_bottom+3-bounds.top())
            self.place(start+a,start+end,self.left+(sc.MEASURE-bounds.width())/2-bounds.left(),y,used,bounds)
            self.y=y+size*.76
        self.y=self.last_bottom+25

    def compose(self):
        self.new_page('title','Title page')
        self.block(self.title['id'],self.title['text'],48,300,width=425,at=30,leading=40)
        self.new_page('blank','Blank')
        for number in range(3,self.start_body):self.new_page('blank','Blank')
        for n,rows in enumerate(self.chapters,1):
            r=rows[0];name=r['source'].split('. ',1)[1]
            self.work=dict(title=r['chapter'])
            self.new_page('opening',r['chapter']+' · '+name)
            self.folios[n]=self.page['folio']
            self.edition['sections'].append(dict(number=n,name='Chapter '+base12(n)+' · '+name,pageId=self.pid))
            self.y=95
            for _,group in groupby(rows,key=lambda u:u['sourceParagraph']):
                group=list(group)
                if group[0]['kind'] in ('Heading1','Heading2'):
                    assert len(group)==1
                    self.heading(group[0],40 if group[0]['kind']=='Heading1' else 31)
                else:
                    self.passage(group);self.y+=5
            if n%25==0:print('Composed chapter',n,'through native page',len(self.state['pages'])+1,flush=True)
        self.finish_page()
        body=self.state['pages'][self.start_body-1:];self.state['pages']=self.state['pages'][:2]
        for i in range(self.contents_pages):self.contents(i)
        if 3+self.contents_pages<self.start_body:self.new_page('blank','Blank')
        self.finish_page();self.state['pages'].extend(body)
        self.state['activeFrameId']=self.state['pages'][0]['frames'][0]['frameId']
        self.edition['verses'].sort(key=lambda r:(r['fragments'][0]['pageId'],r['fragments'][0]['start']))
        engrave(self.state)
        place_approved_art(self.state)
        return self.state


def verify(state,volume):
    sc.pe.validate(state)
    edition=state['printEdition']; pages={p['pageId']:p for p in state['pages']}
    spec = edition['pages'][state['pages'][0]['pageId']]
    plate, = spec['images']
    asset = edition['assets'][plate['asset']]
    assert not spec['lines'] and plate['asset'] == sc.digest(TITLE_ART)
    assert b64decode(asset['png'], validate=True) == TITLE_ART.read_bytes()
    x,y,w,h = plate['rect']
    assert 0 <= x < x+w <= 612 and 0 <= y < y+h <= 792
    assert abs(w/h-asset['width']/asset['height']) < 1e-10
    page_text={pid:sc.pe.text_of(page) for pid,page in pages.items()}
    lines={pid:spec['lines'] for pid,spec in edition['pages'].items()}
    records={r['id']:r for r in edition['verses']}
    def content(record):
        return ''.join(page_text[f['pageId']][f['start']:f['end']] for f in record['fragments'])
    expected=[u for u in volume.units if u['chapter']!='Contents']
    ordered=[];passage_records={}
    for source_p,items in groupby(expected,key=lambda u:u['sourceParagraph']):
        rows=list(items)
        key='rh.paragraph.'+str(source_p) if rows[0]['kind']=='prose' else rows[0]['id']
        ordered.append(key)
        paragraph=records[key]
        assert content(paragraph)==' '.join(r['text'] for r in rows),key
        start=0
        for u in rows:
            end=start+len(u['text']);offset=0;spans=[]
            for f in paragraph['fragments']:
                extent=f['end']-f['start'];a=max(start,offset);b=min(end,offset+extent)
                if a<b:spans.append(dict(pageId=f['pageId'],start=f['start']+a-offset,end=f['start']+b-offset))
                offset+=extent
            passage_records[u['id']]=dict(fragments=spans);start=end+1
    assert [r['id'] for r in edition['verses'] if r['id'].startswith('rh.')]==ordered
    counts=Counter(); examples={}
    for u in expected:
        rec=passage_records[u['id']]
        assert content(rec)==u['text'],u['id']
        for a,b,k in volume.spans.get(u['id'],()):
            offset=0
            for f in rec['fragments']:
                length=f['end']-f['start']
                if offset<=a and b<=offset+length:
                    x=f['start']+a-offset;y=x+b-a
                    covering=[s for s in lines[f['pageId']] if s['start']<y and s['end']>x]
                    assert len({line['baseline'] for line in covering})==1,(u['id'],k)
                    assert page_text[f['pageId']][x:y]==u['text'][a:b]
                    if ' ' in u['text'][a:b]:
                        assert not any(line.get('wordGapPt') for line in covering),(u['id'],k)
                        counts['multiword']+=1
                    counts['occurrences']+=1
                    if k not in examples:examples[k]=f['pageId']
                    break
                offset+=length
            else:raise ValueError(('Quantity crossed a native page',u['id'],k))
    for ident,aid in volume.aids.items():
        assert content(records[ident])==sc.digits(aid['value'])
        assert records[ident]['fragments'][0]['pageId']==aid['pageId']
    links=sc.pe.contents_links(state);expected_links=defaultdict(list);idx={pid:n for n,pid in enumerate(pages,1)}
    for n,sec in enumerate(edition['sections'],1):
        target=sec['pageId'];p=edition['pages'][target]
        assert p['folio']==volume.folios[n] and p['kind']=='opening'
        r=records['nav/toc/'+str(n)]
        assert content(r)==volume.toc[n-1] and content(r).startswith(sc.digits(n)+'. ')
        frag,=r['fragments']
        for a,b,_ in volume.spans[volume.entries[n-1]['id']]:
            if b<=len(volume.toc[n-1]):
                assert any(line['start']<=frag['start']+a and frag['start']+b<=line['end']
                           for line in lines[frag['pageId']]),n
                counts['toc']+=1
        folio_record=records['nav/folio/'+str(n)]
        folio=content(folio_record)
        f,=folio_record['fragments']
        assert any(line['start']==f['start'] and line['end']==f['end'] for line in lines[f['pageId']])
        assert folio==sc.digits(p['folio'])
        assert int(folio.translate(str.maketrans({'À':'A','Á':'B'})),12)==p['folio']
        expected_links[r['fragments'][0]['pageId']].append(idx[target])
    assert {k:[v['page'] for v in rows] for k,rows in links.items()}==dict(expected_links)
    for pid,rows in links.items():
        boxes=[QRectF(*r['bounds']) for r in rows]
        assert all(not a.intersects(b) for j,a in enumerate(boxes) for b in boxes[j+1:]),pid
    assert len(edition['sections'])==299
    return dict(sourceUnits=len(expected),chapterLinks=299,bodyQuantityOccurrences=counts['occurrences'],
                unbrokenMultiwordQuantities=counts['multiword'],distinctBodyQuantityKeys=len(examples),
                contentsTitleQuantities=counts['toc'],unbrokenContentsFolios=299,compactFigureAids=volume.aids)


def engrave(state):
    from tools.engraved_title import place
    words=sc.pe.text_of(state['pages'][0]).split()
    assert len(words)==8
    return place(state,[' '.join(words[:2]),' '.join(words[2:5]),' '.join(words[5:])])


def place_approved_art(state):
    page=state['pages'][0]
    edition=state['printEdition']
    spec=edition['pages'][page['pageId']]
    assert spec['kind']=='title' and not spec['lines'] and sc.pe.text_of(page)
    embed_title_plate(edition,spec,TITLE_ART)


def build(*, update_title=False):
    STAGE.mkdir(parents=True,exist_ok=True)
    ledger,language,summary=manuscript()
    volume=RiemannVolume(ledger,language,summary)
    if update_title:
        prior=sc.read(DEST/'edition-manifest.json')
        assert sc.digest(DEST/NATIVE)==prior['nativeSha256'] and sc.digest(DEST/PDF)==prior['pdfSha256']
        assert prior['sourceProgressiveSha256']==summary['nativeSha256'] and prior['ledgerSha256']==summary['ledgerSha256']
        state=sc.unpack(sc.read(DEST/NATIVE))['state']
        volume.folios={int(k):v for k,v in prior['chapterFolios'].items()}
        volume.aids=prior['compactFigureAids']
        place_approved_art(state)
    else:
        state=volume.compose()
    check=verify(state,volume)
    print('Native source, contents and quantity spans verified',flush=True)
    book=sc.FileSession(ROOT,recovery=False)
    book.remember=lambda *args:None
    book.log.emit=lambda *args,**kwargs:None
    try:
        for f in state['fontSources']:
            book.fonts.register(book.fonts.document_path(f['path'],f['sha256']),f['sha256'])
        book._restore(state,take_ownership=True); book._state=book.capture()
        with TemporaryDirectory(dir=STAGE) as tmp:
            native=Path(tmp)/NATIVE
            book.save(native,preview_mode='two')
            before=book.capture()
            book.open(native,advance_revision=False);state=book.capture()
            assert state==before and state['language']==language and book.saved_page_mode=='two'
            native.replace(STAGE/NATIVE)
    finally:book.finish()
    assert verify(state,volume)==check
    print('Saved and reopened',len(state['pages']),'pages',flush=True)
    physical=render_duplex(state,STAGE/PDF,TITLE,use_printed_folios=True,unta_page_labels=True)
    if update_title:
        from tools.wealth_print import replace_pdf_title
        replace_pdf_title(DEST/PDF,STAGE/PDF,artwork=TITLE_ART)
    manifest=dict(title=TITLE,sourceProgressiveSha256=summary['nativeSha256'],ledgerSha256=summary['ledgerSha256'],
                  sourcePassages=summary['expectedPassages'],**check,bookFonts=sc.book_fonts.receipt(state,preserve_issued=update_title), nativeSha256=sc.digest(STAGE/NATIVE),
                  pdfSha256=sc.digest(STAGE/PDF),nativePages=len(state['pages']),pdfPages=physical,
                  duplexSheets=(physical+1)//2,bodyStartsOnNativePage=volume.start_body,
                  contentsPages=volume.contents_pages,chapterFolios=volume.folios,saveReopenIdentical=True,
                  numeralRadix=12,layoutReferenceSha256=sc.digest(REFERENCE),
                  titleArtwork=title_art_metadata(state,artwork=TITLE_ART))
    if update_title:
        manifest.update(previousNativeSha256=prior['nativeSha256'],previousPdfSha256=prior['pdfSha256'],
                        identicalSubsequentNativePages=len(state['pages'])-1,identicalOtherPdfPages=physical-1)
    sc.write(STAGE/'edition-manifest.json',manifest)
    print('Verified duplex master:',physical,'pages',flush=True)


def install():
    m=sc.read(STAGE/'edition-manifest.json');v=sc.read(STAGE/'proof-validation.json')
    assert sc.digest(SOURCE_BOOK)==m['sourceProgressiveSha256']
    for name,key in ((NATIVE,'nativeSha256'),(PDF,'pdfSha256')):
        assert sc.digest(STAGE/name)==m[key]==v[key]
    assert v['readerContentsClicks']==v['workbenchContentsClicks']==2*m['chapterLinks']
    assert v['checkedPdfContentsLinks']==m['chapterLinks'] and v['visualReview']
    assert v['approvedTitleSha256']==m['titleArtwork']['sha256']==sc.digest(TITLE_ART)
    assert v['titlePixelsCompared']==m['titleArtwork']['pixels']
    previous=None
    if DEST.exists():
        old=sc.read(DEST/'edition-manifest.json')
        if old['nativeSha256']==m['nativeSha256'] and old['pdfSha256']==m['pdfSha256']:return
        assert sc.digest(DEST/NATIVE)==old['nativeSha256'] and sc.digest(DEST/PDF)==old['pdfSha256']
        assert old['sourceProgressiveSha256']==m['sourceProgressiveSha256']
        if 'previousPdfSha256' in m:
            assert m['previousPdfSha256']==old['pdfSha256'] and m['previousNativeSha256']==old['nativeSha256']
            assert v['identicalOtherPdfDrawingStreams']==m['pdfPages']-1
        previous=ROOT/'Saves/Archive/Previous editions/Before Riemann illustrated title page'/DEST.name
        if previous.exists():raise FileExistsError(previous)
        before=sc.unpack(sc.read(DEST/NATIVE))['state']
        after=sc.unpack(sc.read(STAGE/NATIVE))['state']
        assert before['pages']==after['pages']
        assert before['printEdition']['verses']==after['printEdition']['verses']
        assert before['printEdition']['sections']==after['printEdition']['sections']
        assert all(before['printEdition']['pages'][p['pageId']]==after['printEdition']['pages'][p['pageId']]
                   for p in before['pages'][1:])
        assert sc.pe.text_of(before['pages'][0])==sc.pe.text_of(after['pages'][0])
    notes=(f"{TITLE} — Letter print edition\n\n"
           f"The book has {m['nativePages']:,} native pages. The single duplex master has {m['pdfPages']:,} physical pages "
           f"and uses {m['duplexSheets']:,} US Letter sheets. These printer counts are decimal.\n\n"
           "Print at Actual Size (100%) on both sides and flip on the long edge. Keep the leading binding blank. "
           "It places the two-page spreads and outside folios in their intended positions.\n\n"
           f"Printed folio 1 begins on physical PDF page {m['bodyStartsOnNativePage']+1}. Chapter numerals in the contents "
           "and all printed folios use base-12 Unta. The PDF page selector uses A for ten and B for eleven. "
           "The contents link to the printed chapter openings.\n\n"
           "The author's finished illustrated title page is on physical PDF page 2. Each Unta quantity stays on one line. "
           "An unusually long spoken quantity has a full-size equivalent in Unta digits directly above its word form.\n")
    with TemporaryDirectory(dir=DEST.parent) as scratch:
        directory=Path(scratch)/DEST.name;directory.mkdir()
        for name in (NATIVE,PDF,'edition-manifest.json','proof-validation.json'):
            shutil.copy2(STAGE/name,directory/name)
        (directory/'Printing notes.txt').write_text(notes,encoding='utf8')
        if previous:
            previous.parent.mkdir(parents=True,exist_ok=True)
            DEST.rename(previous)
        try:directory.rename(DEST)
        except OSError:
            if previous:previous.rename(DEST)
            raise
    print(DEST,flush=True)


if __name__=='__main__':
    app=QApplication.instance() or QApplication([])
    if sys.argv[1:]==['--install']:install()
    elif sys.argv[1:]==['--update-title']:build(update_title=True)
    elif not sys.argv[1:]:build()
    else:raise SystemExit('Use --update-title to replace the published plate, no arguments to compose, or --install after proofing.')
