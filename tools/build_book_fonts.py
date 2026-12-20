"""Rebuild the static OFL book companions. No system font is read or installed."""
from hashlib import sha256
from pathlib import Path
import json
import logging
import tempfile

from fontTools import version
from fontTools.merge import Merger
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from vayrshemon.book_fonts import ROOT, VERSION

OUT=ROOT/'data/book-fonts'
SRC=OUT/'sources'
DOC=ROOT/'data/document-fonts'
TEXT=[SRC/'Tinos-Regular.ttf',SRC/'NotoNaskhArabic-Regular.ttf']
SIGNS=[DOC/('NotoSerif'+s+'.ttf') for s in ('JP-Ogura','SC-Shijing','SC-NorthernBallads','TC-Anthology')]
COPYRIGHT='Vayrshemon book fonts, 2026. Additional original punctuation and editorial marks.'
OFL='This Font Software is licensed under the SIL Open Font License, Version 1.1. See https://openfontlicense.org/'
EPOCH=3880483200


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def install(font,char,pen,width):
    code=ord(char)
    name=font.getBestCmap().get(code,'uni%04X'%code)
    glyph=pen.glyph()
    font['glyf'][name]=glyph
    order=list(font.getGlyphOrder())
    if name not in order:
        order.append(name)
    font.setGlyphOrder(order)
    glyph.recalcBounds(font['glyf'])
    font['hmtx'][name]=(width,glyph.xMin)
    if 'vmtx' in font:
        font['vmtx'][name]=(1000,880-glyph.yMax)
    for table in font['cmap'].tables:
        if table.isUnicode() and (code<65536 or table.format==12):
            table.cmap[code]=name


def path(font,chars,width,contours):
    """A tuple of four coordinates is a quadratic control and its end point."""
    for side,c in enumerate(chars):
        pen=TTGlyphPen(None)
        def point(x,y):
            return (width-x if side else x,y)
        for contour in contours:
            pen.moveTo(point(*contour[0]))
            for p in contour[1:]:
                if len(p)==2:
                    pen.lineTo(point(*p))
                else:
                    pen.qCurveTo(point(*p[:2]),point(*p[2:]))
            pen.closePath()
        install(font,c,pen,width)


def marks(f):
    # Shared 2048-unit grid. Full-size marks sit on the optical centre of the lower case.
    path(f,'()',682,[[(606,1442),(110,1173,110,525),(110,-116,606,-401),
                      (631,-358),(264,-94,264,525),(264,1151,631,1398)]])
    path(f,'[]',682,[[(602,1387),(174,1387),(174,-372),(602,-372),(602,-310),
                      (352,-310,336,-260),(336,1279),(352,1325,602,1325)]])
    path(f,'/',569,[[(-10,-58),(78,-58),(580,1424),(492,1424)]])
    for c,w,y,h,gap in [('-',682,480,142,69),('–',1024,491,101,14),('—',2048,491,98,0),('−',1155,563,107,75)]:
        path(f,c,w,[[(gap,y-h//2),(gap+19,y+h//2),(w-gap,y+h//2),(w-gap-19,y-h//2)]])
    path(f,'=',1155,[[(77,y),(77,y+96),(1078,y+96),(1078,y)] for y in (376,706)])
    path(f,'+',1155,[[(526,65),(526,513),(78,513),(78,615),(526,615),(526,1063),
                      (628,1063),(628,615),(1076,615),(1076,513),(628,513),(628,65)]])
    def dot(x,y,r):
        return [(x+r,y),(x+r,y-r,x,y-r),(x-r,y-r,x-r,y),
                (x-r,y+r,x,y+r),(x+r,y+r,x+r,y)]
    path(f,'·',682,[dot(341,551,122)])
    path(f,'…',2048,[dot(x,97,105) for x in (339,1024,1709)])
    # The calligraphic tail of each mark turns toward the text.
    for double,width in [(False,682),(True,909)]:
        for close,c in enumerate('“”' if double else '‘’'):
            shapes=[]
            for x in ([237,641] if double else [332]):
                a=[(87,1418),(-133,1293,-133,1092),(-133,941,-7,941),
                   (95,941,95,1043),(95,1125,7,1147),(-68,1162,-43,1216),
                   (-4,1301,113,1370)]
                sign=-1 if close else 1
                shapes.append([tuple((x+sign*v if j%2==0 else (2359-v if close else v))
                                     for j,v in enumerate(row)) for row in a])
            path(f,c,width,shapes)
    # Compose additional fractions from the OFL superior and inferior forms.
    for c,a,b in [('⅕',1,5),('⅖',2,5),('⅗',3,5),('⅘',4,5),('⅙',1,6),('⅚',5,6)]:
        pen=TTGlyphPen(f.getGlyphSet())
        for char,x,y in [('⁰¹²³⁴⁵'[a],0,0),('⁄',596,0),('₀₁₂₃₄₅₆'[b],875,420)]:
            pen.addComponent(f.getBestCmap()[ord(char)],(1,0,0,1,x,y))
        install(f,c,pen,1536)


def merge(role,paths):
    if role!='companion':
        return Merger().merge(paths)
    # The merger creates a locl substitution for conflicting cmaps. Keep
    # European digits and punctuation in the Latin design even in mixed text.
    with tempfile.TemporaryDirectory() as work:
        path=Path(work)/'Arabic.ttf'
        with TTFont(paths[0]) as latin, TTFont(paths[1]) as arabic:
            shared=set(latin.getBestCmap()).intersection(arabic.getBestCmap())
            for table in arabic['cmap'].tables:
                if table.isUnicode():
                    for code in shared:
                        table.cmap.pop(code,None)
            arabic.save(path)
        return Merger().merge([paths[0],path])


def build(role,name,paths):
    f=merge(role,paths)
    f.recalcTimestamp=False
    f['head'].created=f['head'].modified=EPOCH
    f['head'].fontRevision=1.0
    copyrights=[]
    for p in paths:
        with TTFont(p) as src:
            copyrights.append(src['name'].getDebugName(0))
    if role=='companion':
        with TTFont(paths[0]) as latin:
            for table,keys in [('hhea',['ascent','descent','lineGap']),
                               ('OS/2',['sTypoAscender','sTypoDescender','sTypoLineGap','usWinAscent','usWinDescent'])]:
                for k in keys:
                    setattr(f[table],k,getattr(latin[table],k))
        marks(f)
    else:
        install(f,' ',TTGlyphPen(None),250)
        path(f,'〈〉',1000,[[(774,865),(519,384),(774,-97),(851,-97),(608,384),(851,865)]])
    notice='\n'.join(dict.fromkeys(copyrights+[COPYRIGHT]))
    ps=name.replace(' ','')+'-Regular'
    names=f['name']
    names.names=[r for r in names.names if r.nameID>=256]
    for k,v in {0:notice,1:name,2:'Regular',3:'1.000;VAYR;'+ps,4:name+' Regular',
                5:'Version 1.000',6:ps,13:OFL,14:'https://openfontlicense.org/'}.items():
        names.setName(v,k,3,1,0x409)
    dest=OUT/(ps+'.ttf')
    f.save(dest)
    with TTFont(dest) as check:
        cmap=check.getBestCmap()
        assert all(n in check['hmtx'].metrics for n in cmap.values())
        return dict(role=role,file=dest.name,sha256=digest(dest),bytes=dest.stat().st_size,
                    version='1.000',coverage=len(cmap),license='OFL-1.1',proof=VERSION+'-'+role,
                    sources=[dict(file=p.relative_to(ROOT).as_posix(),sha256=digest(p)) for p in paths])


def main():
    logging.getLogger('fontTools.merge').setLevel(logging.ERROR)
    fonts=[build('companion','Vayrshemon Companion',TEXT),build('signs','Vayrshemon Source Signs',SIGNS)]
    data=dict(version=VERSION,fontTools=version,fonts=fonts)
    (OUT/'manifest.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
    for r in fonts:
        print(r['file'],r['coverage'],r['sha256'])


if __name__=='__main__':
    main()
