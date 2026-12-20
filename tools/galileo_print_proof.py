"""Compare the bound Letter PDF with the native Reader and original Galileo plates."""
from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import re
import subprocess

from PIL import Image, ImageDraw, ImageOps
from PySide6.QtWidgets import QApplication
from pypdf import PdfReader
from pypdf.generic import ArrayObject, DictionaryObject, IndirectObject, StreamObject
from Reader import storage
from Reader.render import Engine, read_image
from tools.galileo_print import STAGE, DEST, NATIVE, PDF, APPENDIX, TITLE_BYLINE, PREVIOUS_EDITION, sc
from tools import engraved_title
from tools.riemann_print_proof import workbench_links


def compare_pdf_resource(a,b,checked):
    """Compare all resources a drawing uses, including glyph paths and image data."""
    if isinstance(a,IndirectObject) and isinstance(b,IndirectObject):
        pair=(a.idnum,a.generation,b.idnum,b.generation)
        if pair in checked:
            return
        checked.add(pair)
    a,b=a.get_object(),b.get_object()
    assert type(a)==type(b)
    if isinstance(a,StreamObject):
        assert a.get_data()==b.get_data()
    if isinstance(a,DictionaryObject):
        assert a.keys()==b.keys()
        for key in a:
            compare_pdf_resource(a.raw_get(key),b.raw_get(key),checked)
    elif isinstance(a,ArrayObject):
        for left,right in zip(a,b,strict=True):
            compare_pdf_resource(left,right,checked)
    else:
        assert a==b


def verify_title_revision(state, manifest):
    previous = next(d for d in (DEST,PREVIOUS_EDITION) if (d/NATIVE).exists() and sc.digest(d/NATIVE)==manifest['previousNativeSha256'])
    assert sc.digest(previous/PDF)==manifest['previousPdfSha256']
    old = sc.unpack(sc.read(previous/NATIVE))['state']
    assert old['pages'][1:]==state['pages'][1:]
    first = state['pages'][0]['pageId']
    before,after = old['printEdition'],state['printEdition']
    assert before['pages'].keys()==after['pages'].keys()
    assert all(before['pages'][pid]==after['pages'][pid] for pid in after['pages'] if pid!=first)
    assert before['verses']==after['verses'] and before['sections']==after['sections']
    assert all(r['id']!=TITLE_BYLINE for r in after['verses'])
    source = sc.pe.text_of(state['pages'][0])
    previous_title = sc.pe.text_of(old['pages'][0])
    setting=manifest['titleTypography']
    first_line,second_line=setting['nativeLines']
    assert previous_title==source==first_line+' '+second_line and not after['pages'][first]['lines']
    assert engraved_title.verify(state,source)==manifest['titleTypography']['assetSha256']
    def impression(edition):
        placement, = edition['pages'][first]['images']
        return placement['rect'],Image.open(BytesIO(b64decode(edition['assets'][placement['asset']]['png'])))
    oldrect,oldimage = impression(before)
    newrect,newimage = impression(after)
    with oldimage,newimage:
        assert abs(oldrect[0]+oldrect[2]/2-newrect[0]-newrect[2]/2)<.001
        assert abs(oldrect[1]+oldrect[3]/2-newrect[1]-newrect[3]/2)<.001
        assert oldrect[3]>newrect[3] and oldrect[2]<newrect[2]
        family,stamps=engraved_title.engraved_lines([first_line,second_line],setting['sizePt'])
        assert family==setting['font'] and newimage.width==max(s.width for s in stamps)
        lower_top=newimage.height-stamps[1].height
        assert lower_top>stamps[0].height
        gap=newimage.crop((0,stamps[0].height,newimage.width,lower_top))
        assert gap.getextrema()==(255,255)
        for y,stamp in zip((0,lower_top),stamps,strict=True):
            expected=Image.new('L',(newimage.width,stamp.height),255)
            expected.paste(stamp.convert('L'),((expected.width-stamp.width)//2,0),stamp.getchannel('A'))
            assert expected.tobytes()==newimage.crop((0,y,newimage.width,y+stamp.height)).tobytes()
    with PdfReader(previous/PDF) as prior, PdfReader(STAGE/PDF) as current:
        assert len(prior.pages)==len(current.pages) and prior.page_labels==current.page_labels
        checked=set()
        for n,(a,b) in enumerate(zip(prior.pages,current.pages,strict=True)):
            if n!=1:
                assert a.mediabox==b.mediabox and a.rotation==b.rotation
                assert a.get_contents().get_data()==b.get_contents().get_data(),n
                compare_pdf_resource(a.raw_get('/Resources'),b.raw_get('/Resources'),checked)
        stream=current.pages[1].get_contents().get_data()
        assert re.findall(rb'/ActualText <FEFF([0-9a-f]+)>',stream)==[source.encode('utf-16-be').hex().encode()]
    return dict(identicalOtherNativePages=len(state['pages'])-1,identicalOtherPdfPages=manifest['pdfPages']-1,
                centeredEngravedTitleLines=2,titlePageContainsOnlyTitle=True,otherPdfDrawingStreamsAndResourcesMatch=True)


def prove():
    native,pdf = STAGE/NATIVE,STAGE/PDF
    m = sc.read(STAGE/'edition-manifest.json')
    state = sc.unpack(sc.read(native))['state']
    assert sc.digest(native)==m['nativeSha256'] and sc.digest(pdf)==m['pdfSha256']
    revision = verify_title_revision(state,m) if 'previousNativeSha256' in m else {}
    ed = state['printEdition']
    page_numbers = {p['pageId']:n for n,p in enumerate(state['pages'],1)}
    links = {page_numbers[pid]:rows for pid,rows in sc.pe.contents_links(state).items()}
    number_links = sum(map(len,links.values()))
    plates = 0
    with PdfReader(pdf) as bound:
        assert len(bound.pages)==m['nativePages']+1
        for p in state['pages']:
            n = page_numbers[p['pageId']]
            spec = ed['pages'][p['pageId']]
            if not spec['images']:
                continue
            img, = bound.pages[n].images
            entry, = spec['images']
            with Image.open(BytesIO(b64decode(ed['assets'][entry['asset']]['png']))) as original:
                assert img.image.size==original.size and img.image.convert('RGB').tobytes()==original.convert('RGB').tobytes(),n
            if n>1:
                plates+=1
        for n,rows in links.items():
            for ref,row in zip(bound.pages[n]['/Annots'],rows,strict=True):
                assert ref.get_object()['/Dest'][0]==bound.pages[row['page']].indirect_reference
    assert plates==m['facsimileLeaves'] and number_links==m['contentsLinks']
    clicks = workbench_links(native,links)
    assert clicks==number_links*2
    folios = m['chapterFolios']
    selected = {1,2,3,4,5,6,*(f+4 for f in folios.values()),folios['Index']+3,
                *range(folios[APPENDIX]+4,m['nativePages']+1)}
    # Include the restored folios, parallax calculations, ship cabin and final index text.
    for row in ed['verses']:
        if row['id'] in {'gal.10001.001','gal.4596.001','gal.4964.001','gal.2935.001','gal.5237.001'}:
            selected.add(page_numbers[row['fragments'][0]['pageId']])
    selected=sorted(selected)
    out=STAGE/'proofs'
    out.mkdir(exist_ok=True)
    def render(n):
        subprocess.run(['pdftoppm','-f',str(n+1),'-l',str(n+1),'-r','96','-singlefile','-png',str(pdf),str(out/f'pdf-{n}')],check=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(render,selected))
    engine = Engine(storage.build(native)['cache'])
    try:
        for n in selected:
            with Image.open(out/f'pdf-{n}.png') as printed:
                im=read_image(engine.render(n,'white','two',1)['path'])
                assert im.save(str(out/f'native-{n}.png'))
                with Image.open(out/f'native-{n}.png') as saved:
                    assert saved.size==printed.size
                    bounds=[ImageOps.invert(p.convert('L')).point(lambda x:255 if x>65 else 0).getbbox() for p in (saved,printed)]
                    if n==2:
                        assert bounds==[None,None]
                    else:
                        assert max(abs(a-b) for a,b in zip(*bounds))<=2,(n,bounds)
    finally:
        engine.index.close()
    for i in range(0,len(selected),9):
        batch=selected[i:i+9]
        sheet=Image.new('RGB',(3*270,((len(batch)+2)//3)*362),'#e0e0e0')
        draw=ImageDraw.Draw(sheet)
        for j,n in enumerate(batch):
            with Image.open(out/f'pdf-{n}.png') as im:
                im.thumbnail((257,332))
                x=j%3*270+6
                y=j//3*362+5
                sheet.paste(im,(x,y))
                draw.text((x,y+336),f'Native {n} / PDF {n+1}',fill='black')
        sheet.save(out/f'sheet-{i//9+1}.jpg',quality=90)
    sc.write(STAGE/'proof-validation.json',dict(nativeSha256=m['nativeSha256'],pdfSha256=m['pdfSha256'],
             workbenchContentsClicks=clicks,pdfContentsLinks=number_links,pdfFacsimilePixelMatches=plates,
             engravedTitlePixelsMatch=True,renderedNativePages=selected,readerAndPdfInkBoundsMatch=True,visuallyReviewedPages=[],**revision))
    print('Proof pages',selected,flush=True)


if __name__=='__main__':
    app=QApplication([])
    prove()
