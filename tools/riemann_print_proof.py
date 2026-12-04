"""Test the chapter links in Reader and compare the bound PDF against native pages."""
from concurrent.futures import ThreadPoolExecutor
import subprocess
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageOps
from pypdf import PdfReader
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from Reader import storage
from Reader.app import Window
from Reader.render import Engine, read_image
from tools.riemann_print import DEST, NATIVE, PDF, ROOT, STAGE, TITLE_ART, RiemannVolume, manuscript, sc, verify
from vayrshemon.editor_window import PageCanvas


def workbench_links(native,links):
    book=sc.FileSession(ROOT,recovery=False)
    book.remember=lambda *args:None
    book.log.emit=lambda *args,**kwargs:None
    clicks=0
    try:
        book.open(native,advance_revision=False)
        for mode in ('one','two'):
            for n,rows in sorted(links.items()):
                page=book.state['pages'][n-1]
                book.select_frame(page['frames'][0]['frameId'])
                actions=[]
                canvas=PageCanvas(book,lambda command,**args:actions.append((command,args)))
                canvas.page_mode=mode;book.view['zoom']=.65
                canvas.resize(1450,840);canvas.update_page()
                area=next(rect for p,rect in canvas.display_pages() if p['pageId']==page['pageId'])
                for row in rows:
                    point=(area.topLeft()+QRectF(*row['bounds']).center()*(96/72))*canvas.zoom
                    point+=QPointF(canvas.RULER-canvas.horizontalScrollBar().value(),
                                   canvas.RULER-canvas.verticalScrollBar().value())
                    QTest.mouseClick(canvas.viewport(),Qt.MouseButton.LeftButton,pos=point.toPoint())
                assert actions==[('view.page',dict(page=r['page'])) for r in rows]
                clicks+=len(actions);canvas.close()
    finally:book.finish()
    return clicks


def check_bound_plate(pdf,receipt,state):
    """Check lossless plate pixels, placement, searchable title and the final PDF destinations."""
    links=sc.pe.contents_links(state)
    with PdfReader(pdf) as published, Image.open(TITLE_ART) as original:
        assert len(published.pages)==receipt['pdfPages']
        page=published.pages[1]
        image,=page.images
        assert image.image.size==original.size
        assert image.image.convert('RGB').tobytes()==original.convert('RGB').tobytes()
        content=page.get_contents()
        text=sc.pe.text_of(state['pages'][0]).encode('utf-16-be').hex().encode()
        assert b'/ActualText <FEFF'+text+b'>' in content.get_data()
        x,y,w,h=receipt['titleArtwork']['rectPt']
        placements=[args for args,op in content.operations if op==b'cm']
        assert any(max(abs(float(a)-b) for a,b in zip(row,(w,0,0,h,x,792-y-h)))<.001 for row in placements)
        checked=0
        for n,native in enumerate(state['pages'],1):
            destinations=links.get(native['pageId'],[])
            annotations=published.pages[n].get('/Annots',[])
            for item,target in zip(annotations,destinations,strict=True):
                annot=item.get_object()
                assert annot['/Subtype']=='/Link' and annot['/Dest'][0]==published.pages[target['page']].indirect_reference
                checked+=1
        result=dict(checkedPdfContentsLinks=checked,approvedTitleSha256=sc.digest(TITLE_ART),
                    titlePixelsCompared=list(original.size),titleRectPt=receipt['titleArtwork']['rectPt'])
        if 'previousPdfSha256' in receipt:
            archive=ROOT/'Saves/Archive/Previous editions/Before Riemann illustrated title page'/DEST.name
            previous=next(f/PDF for f in (DEST,archive) if (f/PDF).exists() and sc.digest(f/PDF)==receipt['previousPdfSha256'])
            with previous.open('rb') as previous_bytes, pdf.open('rb') as printed:
                assert all(printed.read(len(chunk))==chunk for chunk in iter(lambda:previous_bytes.read(1<<20),b''))
            with PdfReader(previous) as old:
                assert len(old.pages)==len(published.pages) and old.page_labels==published.page_labels
                for n,(first,last) in enumerate(zip(old.pages,published.pages,strict=True)):
                    if n!=1:
                        assert first.indirect_reference.idnum==last.indirect_reference.idnum
                        assert first.get_contents().get_data()==last.get_contents().get_data(),n+1
                result['identicalOtherPdfDrawingStreams']=len(old.pages)-1
    return result


def prove():
    receipt=sc.read(STAGE/'edition-manifest.json')
    native=STAGE/NATIVE;pdf=STAGE/PDF
    assert sc.digest(native)==receipt['nativeSha256'] and sc.digest(pdf)==receipt['pdfSha256']
    ledger,language,summary=manuscript()
    volume=RiemannVolume(ledger,language,summary)
    volume.folios={int(k):v for k,v in receipt['chapterFolios'].items()}
    volume.aids=receipt['compactFigureAids']
    state=sc.unpack(sc.read(native))['state']
    assert state['language']==language
    source_check=verify(state,volume)
    plate_check=check_bound_plate(pdf,receipt,state)
    for key,value in source_check.items():
        if key in receipt:assert receipt[key]==value,key
    del state,volume,language,ledger
    output=STAGE/'proofs';output.mkdir(exist_ok=True)
    engine=Engine(storage.build(native)['cache'])
    with patch('Reader.control.Server'):
        window=Window()
    window.meta=engine.index.meta;window.schedule=lambda:None
    window.fit_mode=None;window.zoom=.67;window.resize(1450,840);window.show()
    QApplication.processEvents()
    index={page['pageId']:i for i,page in enumerate(window.meta['headers'],1)}
    links={index[k]:rows for k,rows in window.meta['contentsLinks'].items()}
    assert sum(map(len,links.values()))==299
    clicks=0
    for mode in ('one','two'):
        window.mode=mode
        for toc,rows in sorted(links.items()):
            for row in rows:
                window.navigate(page=toc)
                area=dict(window.canvas.geometry_pages())[toc]
                point=(area.topLeft()+QRectF(*row['bounds']).center()*(96/72))*window.zoom
                point+=window.canvas.page_origin()
                assert window.canvas.link_at(point)==row['page']
                QTest.mouseClick(window.canvas.viewport(),Qt.MouseButton.LeftButton,pos=point.toPoint())
                assert window.page==row['page']
                clicks+=1
    window.meta=None;window.close()
    print('Reader contents clicks',clicks,flush=True)
    workbench_clicks=workbench_links(native,links)
    print('Workbench contents clicks',workbench_clicks,flush=True)
    start=receipt['bodyStartsOnNativePage']
    aids=receipt['compactFigureAids']
    longest=min(aids.values(),key=lambda v:v['wordSizePt'])
    selected=sorted({1,2,min(links),max(links),start,*(start+n-1 for n in (11,12,143,144,1727,1728)
                                                        if start+n-1<=receipt['nativePages']),
                     start+receipt['chapterFolios']['299']-1,receipt['nativePages'],
                     *(index[a['pageId']] for a in aids.values())})
    def render(n):
        subprocess.run(['pdftoppm','-f',str(n+1),'-l',str(n+1),'-r','96','-singlefile','-png',
                        str(pdf),str(output/f'pdf-{n}')],check=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(render,selected))
    for n in selected:
        image=read_image(engine.render(n,'white','two',1)['path'])
        image.save(str(output/f'native-{n}.png'))
        with Image.open(output/f'native-{n}.png') as left,Image.open(output/f'pdf-{n}.png') as right:
            bounds=[ImageOps.invert(p.convert('L')).point(lambda x:255 if x>60 else 0).getbbox() for p in (left,right)]
            assert left.size==right.size,(n,left.size,right.size)
            if n==2:assert bounds==[None,None]
            else:assert max(abs(a-b) for a,b in zip(*bounds))<=2,(n,bounds)
    engine.index.close()
    for start_at in range(0,len(selected),12):
        batch=selected[start_at:start_at+12]
        sheet=Image.new('RGB',(4*235,((len(batch)+3)//4)*318),'#dadada')
        draw=ImageDraw.Draw(sheet)
        for j,n in enumerate(batch):
            with Image.open(output/f'pdf-{n}.png') as page:
                page.thumbnail((227,292))
                x=j%4*235+3;y=j//4*318+3
                sheet.paste(page,(x,y));draw.text((x,y+293),f'Native {n} / PDF {n+1}',fill='#222222')
        sheet.save(output/f'overview-{start_at//12+1}.png')
    sc.write(STAGE/'proof-validation.json',dict(nativeSha256=receipt['nativeSha256'],pdfSha256=receipt['pdfSha256'],
             readerContentsClicks=clicks,workbenchContentsClicks=workbench_clicks,**plate_check,
             comparedNativeAndPdfPages=selected,
             contentsTitleQuantities=source_check['contentsTitleQuantities'],unbrokenContentsFolios=299,
             longestSpokenQuantityNativePage=index[longest['pageId']],visualReview=[]))
    print('Matching Reader and Poppler proofs',selected,flush=True)


if __name__=='__main__':
    app=QApplication.instance() or QApplication([])
    prove()
