"""Export the saved collected edition's measured lines at full Letter size."""
import base64
from io import BytesIO
import os
import re
import sys
from pypdf import PdfReader
from PIL import Image
from PySide6.QtCore import QRectF
if os.environ.get('VAYRSHEMON_PDF_LIBS'):
    sys.path.append(os.environ['VAYRSHEMON_PDF_LIBS'])
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader

from tools.shakespeare_collected import (BODY, DEST, MEASURE, STAGE, TITLE, Typesetter, digest,
                                        pe, read, sources, unpack, verify, write)
from vayrshemon.page_numbering import digits


TARGET = DEST.with_name(TITLE + ' - Duplex Print.pdf')


class VectorPrint:
    def __init__(self, canvas, proof):
        self.canvas=canvas
        self.proof=proof
        self.glyphs={}
        self.form_count=0

    def glyph(self, raw, gid, cache):
        if gid not in cache:
            if not gid:
                raise ValueError('Missing PDF glyph')
            path=raw.pathForGlyph(gid)
            b=path.boundingRect()
            name=None
            if not path.isEmpty():
                name=f'g{self.form_count}'
                self.form_count+=1
                c=self.canvas
                c.beginForm(name,b.left()-.01,b.top()-.01,b.right()+.01,b.bottom()+.01)
                p=c.beginPath()
                i=0
                while i<path.elementCount():
                    a=path.elementAt(i)
                    if a.isMoveTo(): p.moveTo(a.x,a.y)
                    elif a.isLineTo(): p.lineTo(a.x,a.y)
                    else:
                        b1,b2=path.elementAt(i+1),path.elementAt(i+2)
                        p.curveTo(a.x,a.y,b1.x,b1.y,b2.x,b2.y)
                        i+=2
                    i+=1
                c.setFillColorRGB(17/255,17/255,17/255)
                c.drawPath(p,stroke=0,fill=1,fillMode=path.fillRule().value)
                c.endForm()
            cache[gid]=(name,b)
        return cache[gid]

    def draw(self,text,size,x,y,word_gap=0):
        c=self.canvas
        layout=self.proof.layout(text,size)
        ascent=layout.lineAt(0).ascent()
        total=QRectF()
        c.addLiteral('/Span << /ActualText <FEFF'+text.encode('utf-16-be').hex()+'> >> BDC')
        c.saveState()
        last_x=last_y=0
        for run in pe.spaced_runs(layout,word_gap):
            raw=run.rawFont()
            cache=self.glyphs.setdefault((raw.familyName(),raw.pixelSize()),{})
            for gid,pos in zip(run.glyphIndexes(),run.positions(),strict=True):
                name,rect=self.glyph(raw,gid,cache)
                if not name: continue
                dx,dy=x+pos.x(),y+pos.y()-ascent
                c.translate(dx-last_x,dy-last_y)
                c.doForm(name)
                last_x,last_y=dx,dy
                total=total.united(rect.translated(dx,dy))
        c.restoreState()
        c.addLiteral('EMC')
        return total


def render_duplex(state, staged, title, *, use_printed_folios=False, section_tops=None, binding_blank=True,
                  bookmark_letter_openings=False, unta_page_labels=False):
    """Render and verify a collected-layout native book, including physical binding parity."""
    edition = state['printEdition']
    from vayrshemon.book_fonts import proof_source
    proof = Typesetter(proof_source(state))
    pdf=Canvas(str(staged),pagesize=(612,792),pageCompression=1,pdfVersion=(1,6))
    pdf.setTitle(title)
    pdf.setCreator('Vayrshemon Workbench')
    pdf.setViewerPreference('Duplex','DuplexFlipLongEdge')
    pdf.setViewerPreference('PrintScaling','None')
    pdf._doc.Catalog.setPageLayout('TwoPageRight')
    # Sheet 1 recto is the binding blank. Native spreads 1|2, 3|4, ...
    # then occupy facing verso|recto pages both in Acrobat and in the binding.
    offset = int(binding_blank)
    if binding_blank:
        pdf.addPageLabel(0,prefix='Binding blank')
        pdf.showPage()
    if not use_printed_folios:
        pdf.addPageLabel(offset,style='ARABIC',start=1)
    pdf._doc.Catalog.OpenAction=pdf.bookmarkPage('native-title-spread')
    printer=VectorPrint(pdf,proof)
    cfg = state['pageNumbering']
    section_names = {}
    for section in edition['sections']:
        section_names.setdefault(section['pageId'],[]).append(section['name'])
    bookmarks = []
    letter_marks = {}
    links = pe.contents_links(state)
    labels = ['Binding blank'] if binding_blank else []
    for n,page in enumerate(state['pages'],1):
        pid=page['pageId']
        spec=edition['pages'][pid]
        text=pe.text_of(page)
        if use_printed_folios:
            if spec['folio'] is None:
                pdf.addPageLabel(n-1+offset, prefix=page['name'])
                labels.append(page['name'])
            else:
                if unta_page_labels:
                    label=digits(spec['folio']).translate(str.maketrans({'À':'A','Á':'B'}))
                    pdf.addPageLabel(n-1+offset,prefix=label)
                elif spec['folio']==1:
                    pdf.addPageLabel(n-1+offset,style='ARABIC',start=1)
                labels.append(label if unta_page_labels else str(spec['folio']))
            if spec['kind']=='contents':
                section_names[pid]=[page['name']]
        else:
            labels.append(str(n))
        assert spec['side']==('center' if n==1 else 'left' if pdf.getPageNumber()%2==0 else 'right')
        left=int(page['margins']['left'])/1e6
        if pid in section_names:
            pdf.bookmarkPage(pid)
            for name in section_names[pid]:
                bookmarks.append((name,pdf.getPageNumber()-1))
                target=pid
                if section_tops and name in section_tops:
                    target='section-'+str(len(bookmarks))
                    pdf.bookmarkHorizontalAbsolute(target,792-section_tops[name]+4)
                pdf.addOutlineEntry(name,target)
        if bookmark_letter_openings and spec['kind']=='opening':
            name=page['name']
            top=792-min(line['bounds'][1] for line in spec['lines'] if line['baseline']>77)+4
            target='letter-'+pid
            pdf.bookmarkHorizontalAbsolute(target,top)
            pdf.addOutlineEntry(name,target,level=1)
            letter_marks.setdefault(bookmarks[-1],[]).append((name,n-1+offset,top))
        for link in links.get(pid, []):
            x,y,w,h = link['bounds']
            target = state['pages'][link['page']-1]['pageId']
            pdf.linkRect('', target, (x,792-y-h,x+w,792-y), relative=0, thickness=0)
        for item in spec['images']:
            x,y,w,h=item['rect']
            image=edition['assets'][item['asset']]
            raw=BytesIO(base64.b64decode(image['png']))
            description = title + '. Illustrated title page.' if spec['kind']=='title' else page['name']
            alt = description.encode('utf-16-be').hex()
            image_text = pe.illustrated_title_text(spec,text)
            actual = (' /ActualText <FEFF'+image_text.encode('utf-16-be').hex()+'>') if image_text else ''
            pdf.addLiteral('/Figure << /Alt <FEFF'+alt+'>'+actual+' >> BDC')
            pdf.drawImage(ImageReader(raw),x,792-y-h,w,h,mask='auto')
            pdf.addLiteral('EMC')
        pdf.translate(0,792)
        pdf.scale(1,-1)
        bounds=[]
        for rule in spec['paths']:
            pdf.setFillColorRGB(17/255,17/255,17/255)
            if rule['role'] in ('contents-column-divider','dictionary-running-head-rule'):
                x,y,width,height=rule['bounds']
                pdf.rect(x,y,width,height,stroke=0,fill=1)
            else:
                assert rule['role']=='table-hierarchy'
                path=pe.decode_path(rule)
                drawing=pdf.beginPath()
                for i in range(path.elementCount()):
                    element=path.elementAt(i)
                    if element.isMoveTo():
                        drawing.moveTo(element.x,element.y)
                    else:
                        assert element.isLineTo()
                        drawing.lineTo(element.x,element.y)
                pdf.drawPath(drawing,stroke=0,fill=1,fillMode=path.fillRule().value)
        for line in spec['lines']:
            visible=text[line['start']:line['end']]
            size=line.get('sizePt',BODY)
            gap=line.get('wordGapPt',0)
            rect=printer.draw(visible,size,line['x'],line['baseline'],gap)
            assert max(abs(a-b) for a,b in zip(rect.getRect(),line['bounds']))<.01,(n,visible)
            if gap:
                assert abs(rect.right()-left-MEASURE)<.01 and abs(rect.left()-left)<.01,(n,visible)
            bounds.append(rect)
        if spec['folio']:
            value=digits(spec['folio'])
            size=cfg['sizePt']
            rect=proof.ink(value,size)
            position=cfg[spec['side']]
            assert position['visible'] and position['vertical']=='bottom'
            on_left=position['horizontal']=='left'
            assert on_left==(pdf.getPageNumber()%2==0)
            x=cfg['edgeInsetPt']-rect.left() if on_left else 612-cfg['edgeInsetPt']-rect.right()
            y=792-cfg['edgeInsetPt']-rect.bottom()
            obstacle=rect.translated(x,y).adjusted(-4,-4,4,4)
            assert all(not obstacle.intersects(r) for r in bounds), f'Folio overlap on page {n}'
            folio_box=printer.draw(value,size,x,y)
            assert abs((folio_box.left() if on_left else 612-folio_box.right())-cfg['edgeInsetPt'])<.01,n
        pdf.showPage()
        if n%250==0: print(f'{n} PDF pages checked against native ink bounds',flush=True)
    pdf.save()
    check=PdfReader(staged)
    physical_pages=len(check.pages)
    assert physical_pages==len(state['pages'])+offset
    assert check.page_layout=='/TwoPageRight'
    assert check.page_labels==labels
    assert check.get_destination_page_number(check.open_destination)==offset
    assert all(tuple(map(float,p.mediabox))==(0,0,612,792) for p in check.pages)
    top_level=[b for b in check.outline if not isinstance(b,list)]
    assert [(b.title,check.get_destination_page_number(b)) for b in top_level]==bookmarks
    child_marks={}
    for item in check.outline:
        if isinstance(item,list):
            child_marks[parent]=[(b.title,check.get_destination_page_number(b),float(b.top)) for b in item]
        else:
            parent=(item.title,check.get_destination_page_number(item))
    assert child_marks==letter_marks
    for entry in top_level:
        if section_tops and entry.title in section_tops:
            assert abs(float(entry.top)-(792-section_tops[entry.title]+4))<.01
    assert check.viewer_preferences.duplex=='/DuplexFlipLongEdge' and check.viewer_preferences.print_scaling=='/None'
    if binding_blank:
        assert not check.pages[0].extract_text().strip() and not check.pages[2].extract_text().strip()
    title_images=edition['pages'][state['pages'][0]['pageId']]['images']
    for title_art,embedded in zip(title_images, check.pages[offset].images, strict=True):
        asset=edition['assets'][title_art['asset']]
        with Image.open(BytesIO(base64.b64decode(asset['png']))) as original:
            assert original.size==embedded.image.size
            assert original.convert('RGB').tobytes()==embedded.image.convert('RGB').tobytes()
    for page,printed in zip(state['pages'],check.pages[offset:],strict=True):
        spec=edition['pages'][page['pageId']]
        source=pe.text_of(page)
        expected=[source[line['start']:line['end']] for line in spec['lines']]
        if image_text:=pe.illustrated_title_text(spec,source):
            expected.insert(0,image_text)
        if spec['folio']: expected.append(digits(spec['folio']))
        material=printed['/Contents'].get_object().get_data()
        actual=[bytes.fromhex(s.decode()).decode('utf-16-be') for s in re.findall(rb'/ActualText <FEFF([0-9a-f]+)>',material)]
        assert actual==expected,page['pageId']
        annotations = [a.get_object() for a in printed.get('/Annots', [])]
        for annotation, link in zip(annotations, links.get(page['pageId'], []), strict=True):
            assert annotation['/Subtype']=='/Link'
            index = link['page']-1+offset
            assert annotation['/Dest'][0] == check.pages[index].indirect_reference
            if use_printed_folios:
                assert int(labels[index],12 if unta_page_labels else 10) == edition['pages'][state['pages'][link['page']-1]['pageId']]['folio']
    check.close()
    return physical_pages


def export():
    state = unpack(read(DEST))['state']
    count = verify(state, sources())
    staged=STAGE/TARGET.name
    physical_pages=render_duplex(state,staged,TITLE)
    edition=state['printEdition']
    title_art,=edition['pages'][state['pages'][0]['pageId']]['images']
    asset=edition['assets'][title_art['asset']]
    staged.replace(TARGET)
    write(DEST.parent/'edition-manifest.json',dict(title=TITLE, nativeSha256=digest(DEST),
          pdfSha256=digest(TARGET), typeSizePt=BODY, leadingPt=18, marginsPt=dict(inside=72,outside=54,top=48,bottom=71),
          pages=len(state['pages']), physicalPrintPages=physical_pages, sheets=(physical_pages+1)//2,
          leadingBindingBlanks=1, plays=38, poetryWorks=4,
          sourceUnits=count, contentsNumbers='Unta folios of all 42 work openings', bodyAlignment='Justified wrapped lines; natural paragraph endings',
          titleArtwork=dict(sha256=title_art['asset'],rectPt=title_art['rect'],pixels=[asset['width'],asset['height']]),
          folios='Outside in native spreads and physical duplex order', sources=[
              dict(title=w['title'], file=w['output'], sha256=w['sha256']) for w in sources()]))
    print(f'Passed duplex PDF checks for {len(state["pages"])} pages and {count} native source units.',flush=True)
