"""Letter artwork, typeset entirely with the project's native glyphs."""
import sys, base64, json, re
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QImage, QPainter, QPainterPath
from PySide6.QtWidgets import QApplication
from tools import shakespeare_collected as sc, engraved_title as et
from tools.idiom_print import IdiomVolume
from tools.shakespeare_collected_pdf import render_duplex
from tools.compose_historical_book import texts
from vayrshemon import pages, book_fonts
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject
from translate import HERE, OUT, ROOT, LEDGER, MANUSCRIPT, TEXT, TITLE, sh, units, validate
app=QApplication.instance() or QApplication([])
work=ROOT/'.local'/'hail-mary'
work.mkdir(exist_ok=True)
assert sc.digest(MANUSCRIPT)==sh.read(MANUSCRIPT.parent/'layout-validation.json')['sha256']
manuscript=sc.unpack(sh.read(MANUSCRIPT))['state']
source=[t for page in manuscript['pages'][::2] for t in texts(min(page['frames'],key=lambda f:int(f['x'])))]
assert source==[u['text'] for u in units]==[u['text'] for u in sh.read(LEDGER)['units']]
validate(units)
def segments(s,i):
    words=s.split()
    return [' '.join(words[:i]),' '.join(words[i:])]
lines=[*segments(source[0],2),*source[1:5],*segments(source[5],4),source[6]]
assert ' '.join(lines)==' '.join(source)
v=IdiomVolume(manuscript['language'],{'sha256':sc.digest(TEXT)},title=TITLE,
    document_id='document.hail-mary.letter',ledger_sha=sc.digest(LEDGER))
v.edition['languageVersion']='0.13 with KJV 285 names'
v.state['view'].update(mode='mono',monochromePaper='white') if 'view' in v.state else None
base=deepcopy(v.state)

def setting(style):
    v.state=deepcopy(base)
    v.edition=v.state['printEdition']
    v.records={}
    v.new_page('title',TITLE)
    if style=='A':
        words=lines
        sizes=[84]+[41]*7+[49]
        baselines=[171,218,257,315,355,424,464,504,581]
        mid=146
    elif style=='B':
        words=[*lines[:3],*segments(lines[3],3),*segments(lines[4],5),*lines[5:]]
        sizes=[88]+[48]*9+[53]
        baselines=[136,190,230,286,326,382,422,485,525,565,637]
        mid=114
    elif style in ('D','E'):
        words=lines
        sizes=[84]+[42]*7+[52]
        baselines=[228,275,315,375,415,485,525,565,642]
        mid=202
    else:
        words=lines
        sizes=[80]+[43]*7+[53]
        baselines=[185,229,269,326,366,436,476,516,592]
        mid=154
    assert ' '.join(words)==' '.join(source)
    print(style,[(x,round(v.proof.ink(x,s).width(),1)) for x,s in zip(words,sizes)],flush=True)
    for i,(word,size,y) in enumerate(zip(words,sizes,baselines,strict=True)):
        v.label(f'prayer.{i+1}',word,size,y)
    v.finish_page()
    state=v.state
    page=state['pages'][0]
    state['activeFrameId']=page['frames'][0]['frameId']
    info=et.place(state,[words[0]],size=sizes[0],center_y=mid,has_caption=True)
    content=page['frames'][0]['content']
    for s in content['document']['styles']:
        content.setdefault('styleFeatures',{}).setdefault(s['styleId'],dict(state['features']))
    spec=state['printEdition']['pages'][page['pageId']]
    def poly(pts,role='printer-ornament'):
        path=QPainterPath()
        for i,(x,y) in enumerate(pts):
            (path.moveTo if i==0 else path.lineTo)(x,y)
        path.closeSubpath()
        spec['paths'].append(sc.pe.encode_path(path,role))
    def diamond(x,y,s):
        poly([(x-s,y),(x,y-s),(x+s,y),(x,y+s)])
    def bar(x1,y1,x2,y2):
        poly([(x1,y1),(x2,y1),(x2,y2),(x1,y2)],'printer-rule')
    if style=='D':
        for inset,wt in [(38,.76),(43,.32)]:
            bar(inset,inset,612-inset,inset+wt)
            bar(inset,792-inset-wt,612-inset,792-inset)
            for left in (inset,612-inset-wt):
                bar(left,inset,left+wt,792-inset)
        for x in (38.38,573.62):
            for y in (38.38,753.62):
                diamond(x,y,3.3)
    if style in ('D','E'):
        # A Latin cross with flared ends, cut as four tapered arms around a lozenge.
        cx,cy=306,125
        for dx,dy,length in [(1,0,13),(-1,0,13),(0,-1,13),(0,1,23)]:
            def at(s,t):
                return (cx+dx*s-dy*t,cy+dy*s+dx*t)
            poly([at(t,u) for t,u in ((2.9,0),(1.6,1.3),(length-4,1.65),
                (length,3.65),(length-.8,0),(length,-3.65),(length-4,-1.65),(1.6,-1.3))])
        diamond(cx,cy,1.95)
    if style in ('B','C','D','E'):
        # Tapered hairlines ending at a small four-point lozenge on either side of the assent.
        x,y,w,h=spec['lines'][-1]['bounds']
        m=y+h*.5
        for sign in (-1,1):
            x0=306+sign*(w/2+16)
            for shape in [[(0,0),(3.6,-1.8),(7.2,0),(3.6,1.8)],[(11,-.53),(81,0),(11,.53)]]:
                path=QPainterPath()
                for i,(a,b) in enumerate(shape):
                    (path.moveTo if i==0 else path.lineTo)(x0+sign*a,m+b)
                path.closeSubpath()
                spec['paths'].append(sc.pe.encode_path(path,'printer-ornament'))
    sc.pe.validate(state)
    assert et.verify(state,words[0])==info['assetSha256']
    assert book_fonts.receipt(state)
    return state,info,words
def session(state):
    b=sc.FileSession(ROOT,source_fonts=False,recovery=False)
    b.log.emit=lambda *a,**k:None
    b.remember=lambda *_:None
    for f in state['fontSources']:
        b.fonts.register(b.fonts.document_path(f['path'],f['sha256']),f['sha256'])
    b._restore(state,take_ownership=True)
    b._state=state
    b.view.update(mode='mono',monochromePaper='white')
    return b
def plate(b,dpi,path):
    # Direct Workbench print composition at full device scale.
    pid=b.state['pages'][0]['pageId']
    image=QImage(round(8.5*dpi),11*dpi,QImage.Format.Format_RGB32)
    image.setDotsPerMeterX(round(dpi/.0254))
    image.setDotsPerMeterY(round(dpi/.0254))
    image.fill(Qt.GlobalColor.white)
    p=QPainter(image)
    try:
        p.scale(dpi/96,dpi/96)
        comp=sc.pe.Composition(b,'mono',pid)
        assert not comp.collision_report()['afterCount']
        comp.paint(p,pid,mode='mono',reading=True)
    finally: p.end()
    assert image.convertToFormat(QImage.Format.Format_Grayscale8).save(str(path),'PNG')
    print(path,image.size(),flush=True)

if __name__=='__main__' and 'trial' in sys.argv:
    for kind in sys.argv[2] if len(sys.argv)>2 else 'ABC':
        state,info,words=setting(kind)
        b=session(state)
        try: plate(b,96,work/(kind+'.png'))
        finally: b.finish()

def publish():
    state,info,words=setting('D')
    native=OUT/'Hail Mary.vay'
    target=OUT/'Hail Mary - Print.png'
    pdf=OUT/'Hail Mary - Print.pdf'
    view=HERE/'Hail Mary - Preview.png'
    b=session(state)
    with TemporaryDirectory(dir=work) as tmp:
        tmp=Path(tmp)
        try:
            b.save(tmp/native.name,preview_mode='one')
            before=b.capture()
            b.open(tmp/native.name,advance_revision=False)
            saved=b.capture()
            assert before==saved and b.saved_page_mode=='one'
            assert len(saved['pages'])==1
            sc.pe.validate(saved)
            page=saved['pages'][0]
            spec=saved['printEdition']['pages'][page['pageId']]
            printed=sc.pe.text_of(page)
            assert printed=='\n'.join(words)
            assert printed.replace('\n',' ')==' '.join(source)
            reopened=deepcopy(units)
            w=printed.split()
            for row in reopened:
                n=len(row['text'].split())
                row['text']=' '.join(w[:n])
                del w[:n]
            assert not w and reopened==units
            validate(reopened)
            assert et.verify(saved,words[0])==info['assetSha256']
            boxes=[QRectF(*spec['images'][0]['rect'])]+[QRectF(*line['bounds']) for line in spec['lines']]
            assert all(abs(q.center().x()-306)<.001 and q.left()>63 and q.right()<549 for q in boxes)
            gaps=[b.top()-a.bottom() for a,b in zip(boxes,boxes[1:])]
            assert min(gaps)>10
            assert not any(QRectF(*p['bounds']).intersects(q) for p in spec['paths'] for q in boxes)
            shaped=[]
            for word,line in zip(words[1:],spec['lines'],strict=True):
                layout=v.proof.layout(word,line['sizePt'])
                for run in layout.glyphRuns():
                    assert all(run.glyphIndexes())
                    family=run.rawFont().familyName()
                    face=v.proof.fonts.by_family[family]
                    assert face.sha256 in book_fonts.receipt(saved)['fonts']
                    shaped.append(dict(font=face.sha256,glyphs=len(run.glyphIndexes())))
            b.view.update(mode='mono',monochromePaper='white')
            plate(b,600,tmp/target.name)
            plate(b,120,tmp/view.name)
        finally: b.finish()
        # The collected PDF driver calls its general straight-edged path mode table-hierarchy.
        # Preserve the saved semantic roles, mapping only the in-memory print instructions.
        for_pdf=deepcopy(saved)
        for path in for_pdf['printEdition']['pages'][page['pageId']]['paths']:
            assert all(a[0] in (0,1) for a in path['elements'])
            path['role']='table-hierarchy'
        raw=tmp/'press.pdf'
        assert render_duplex(for_pdf,raw,TITLE,binding_blank=False)==1
        original=PdfReader(raw)
        writer=PdfWriter(clone_from=original)
        writer.root_object[NameObject('/PageLayout')]=NameObject('/SinglePage')
        writer.root_object['/ViewerPreferences'][NameObject('/Duplex')]=NameObject('/Simplex')
        writer.write(tmp/pdf.name)
        check=PdfReader(tmp/pdf.name)
        page,=check.pages
        assert tuple(page.mediabox)==(0,0,612,792)
        assert check.viewer_preferences.print_scaling=='/None'
        assert page.get_contents().get_data()==original.pages[0].get_contents().get_data()
        assert page.images[0].image.tobytes()==original.pages[0].images[0].image.tobytes()
        original.close()
        check.close()
        receipt=dict(title=TITLE,language='Vayrshemon',sourceSha256=sc.digest(TEXT),ledgerSha256=sc.digest(LEDGER),
            nativeSha256=sc.digest(tmp/native.name),pdfSha256=sc.digest(tmp/pdf.name),imageSha256=sc.digest(tmp/target.name),
            previewSha256=sc.digest(tmp/view.name),physicalPages=1,nativePages=1,bindingBlank=False,
            format='US Letter',dpi=600,pixels=[5100,6600],shapedBodyRuns=shaped,bookFonts=book_fonts.receipt(saved),
            engravedSalutation=info,bodyPt=42,assentPt=52,bodyGapsPt=gaps,
            nativeReopenIdentical=True,allSevenPassagesVerified=True,sourceProofSha256=sc.digest(MANUSCRIPT),
            pdfTextAndGeometryVerified=True)
        manifest=OUT/'edition-manifest.json'
        last=sh.read(manifest) if manifest.exists() else {}
        for key,path in [('nativeSha256',native),('pdfSha256',pdf),('imageSha256',target),('previewSha256',view)]:
            if path.exists(): assert sc.digest(path)==last.get(key),path
        for path in (native,pdf,target,view):
            (tmp/path.name).replace(path)
        sh.write(manifest,receipt)
        assert book_fonts.issued_pdf(native)==pdf
        print('Published',native,target,pdf,flush=True)

if __name__=='__main__' and 'trial' not in sys.argv:
    publish()
