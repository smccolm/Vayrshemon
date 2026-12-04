"""Set a native title from the author's engraved display face at 600 dpi."""
import base64
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from PySide6.QtGui import QFont, QFontDatabase, QTextLayout

from vayrshemon.print_edition import text_of

ROOT = Path(__file__).resolve().parents[1]
AUTHOR_FACE = ROOT / 'Inputs/font files/Thimfora Engraved/09 - Charcoal Etching/Thimfora Engraved 09 Charcoal Etching.ttf'
FACE = AUTHOR_FACE if AUTHOR_FACE.is_file() else ROOT/'data/document-fonts'/AUTHOR_FACE.name
FONT_SHA256 = '88f6b390506c3e2648d3b3b2033cf02c97ac7bb5cf97a3ed2a658088c6fd9661'
DPI = 600


def place(state, lines, size=72, center_y=307, *, has_caption=False):
    """Keep the encoded title in its native frame and paint the exact COLR face."""
    page = state['pages'][0]
    title=' '.join(lines)
    source=text_of(page)
    assert source.startswith(title) if has_caption else source==title
    digest = sha256(FACE.read_bytes()).hexdigest()
    assert digest==FONT_SHA256
    if AUTHOR_FACE.exists():
        assert digest==json.loads((AUTHOR_FACE.parent/'Verification.json').read_bytes())['sha256']
    identity = 'font:'+digest+':0'
    fid = QFontDatabase.addApplicationFont(str(FACE))
    family, = QFontDatabase.applicationFontFamilies(fid)
    pixel_size = round(size*DPI/72)
    qt = QFont(family)
    qt.setPixelSize(pixel_size)
    qt.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    qt.setStyleStrategy(QFont.StyleStrategy.NoFontMerging)
    face = ImageFont.truetype(str(FACE),pixel_size)
    stamps = []
    for line in lines:
        layout = QTextLayout(line,qt)
        layout.beginLayout()
        shaped = layout.createLine()
        layout.endLayout()
        runs = layout.glyphRuns(0,len(line),QTextLayout.GlyphRunRetrievalFlag.RetrieveAll)
        stamp = Image.new('RGBA',(round(shaped.naturalTextWidth()+2*pixel_size),2*pixel_size))
        draw = ImageDraw.Draw(stamp)
        for run in runs:
            assert run.rawFont().familyName()==family and all(run.glyphIndexes())
            for index,pos in zip(run.stringIndexes(),run.positions(),strict=True):
                draw.text((pixel_size+pos.x(),pixel_size+pos.y()-shaped.ascent()),line[index],
                          font=face,anchor='ls',embedded_color=True)
        stamps.append(stamp.crop(stamp.getchannel('A').getbbox()))
    gap = round(pixel_size*.20)
    width,height = max(s.width for s in stamps),sum(s.height for s in stamps)+gap*(len(lines)-1)
    assert width*72/DPI <= 490
    paper = Image.new('L',(width,height),255)
    y = 0
    for stamp in stamps:
        paper.paste(stamp.convert('L'),((width-stamp.width)//2,y),stamp.getchannel('A'))
        y += stamp.height+gap
    stream = BytesIO()
    paper.save(stream,format='PNG',dpi=(DPI,DPI))
    raw = stream.getvalue()
    asset = sha256(raw).hexdigest()
    w,h = width*72/DPI,height*72/DPI
    edition = state['printEdition']
    spec = edition['pages'][page['pageId']]
    assert spec['kind']=='title'
    caption=[line for line in spec['lines'] if line['start']>=len(title)]
    assert bool(caption)==has_caption
    spec.update(lines=caption,images=[dict(asset=asset,rect=[(612-w)/2,center_y-h/2,w,h])])
    edition['assets'][asset]=dict(png=base64.b64encode(raw).decode('ascii'),width=width,height=height)
    if not any(f['fontId']==identity for f in state['fontSources']):
        state['fontSources'].append(dict(fontId=identity,sha256=digest,path=str(FACE)))
    document = page['frames'][0]['content']['document']
    # Collected-layout prototypes can share the style and font lists across
    # pages. Assign fresh lists so only the title run receives the face.
    old, = document['styles']
    face_ref=dict(fontId=identity,sha256=digest,faceIndex=0)
    display=dict(old,fontId=identity,fontSizeMicroPoints=str(size*1000000))
    if has_caption:
        display['styleId']='style.title.engraved'
        document['fonts']=[*document['fonts'],face_ref]
        document['styles']=[old,display]
        block=document['stories'][0]['blocks'][0]
        run,=block['runs']
        assert run['text'].startswith(title)
        block['runs']=[dict(run,styleId=display['styleId'],text=title)]
        if run['text'][len(title):]:
            block['runs'].append(dict(run,runId='run.title.caption',text=run['text'][len(title):]))
    else:
        document['fonts']=[face_ref]
        document['styles']=[display]
    return dict(font=family,fontSha256=digest,assetSha256=asset,nativeLines=lines,sizePt=size,dpi=DPI)
