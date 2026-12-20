"""Set a native title from the author's engraved display face at 600 dpi."""
import base64
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from PySide6.QtGui import QFont, QFontDatabase, QTextLayout

from vayrshemon.print_edition import illustrated_title_text, text_of

ROOT = Path(__file__).resolve().parents[1]
AUTHOR_FACE = ROOT / 'Inputs/font files/Thimfora Engraved/09 - Charcoal Etching/Thimfora Engraved 09 Charcoal Etching.ttf'
FACE = AUTHOR_FACE if AUTHOR_FACE.is_file() else ROOT/'data/document-fonts'/AUTHOR_FACE.name
FONT_SHA256 = '88f6b390506c3e2648d3b3b2033cf02c97ac7bb5cf97a3ed2a658088c6fd9661'
DPI = 600


def verify(state, expected):
    """Verify the editable title and its full-resolution engraved impression."""
    page = state['pages'][0]
    edition = state['printEdition']
    spec = edition['pages'][page['pageId']]
    assert illustrated_title_text(spec, text_of(page)) == expected
    identity = 'font:'+FONT_SHA256+':0'
    assert any(font['fontId']==identity and font['sha256']==FONT_SHA256
               for font in state['fontSources'])
    document = page['frames'][0]['content']['document']
    styles = {s['styleId']:s['fontId'] for s in document['styles']}
    engraved_blocks = [''.join(run['text'] for run in block['runs'] if styles[run['styleId']]==identity)
                       for block in document['stories'][0]['blocks']]
    assert '\n'.join(filter(None,engraved_blocks)) == expected
    image, = spec['images']
    asset = edition['assets'][image['asset']]
    raw = base64.b64decode(asset['png'], validate=True)
    assert sha256(raw).hexdigest() == image['asset']
    x, y, w, h = image['rect']
    with Image.open(BytesIO(raw)) as pixels:
        assert pixels.size == (asset['width'], asset['height'])
        assert pixels.size == (round(w*DPI/72), round(h*DPI/72))
    assert x >= 0 and y >= 0 and x+w <= 612 and y+h <= 792
    assert all(y+h <= line['bounds'][1] for line in spec['lines'])
    return image['asset']


def engraved_lines(lines, size):
    """Shape the native text and print each line with the display face's own layers."""
    assert sha256(FACE.read_bytes()).hexdigest()==FONT_SHA256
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
    return family, stamps


def place(state, lines, size=72, center_y=307, *, has_caption=False):
    """Keep the encoded title in its native frame and paint the exact COLR face."""
    page = state['pages'][0]
    title=' '.join(lines)
    source=text_of(page)
    assert source.startswith(title) if has_caption else source==title
    digest=FONT_SHA256
    if AUTHOR_FACE.exists():
        assert digest==json.loads((AUTHOR_FACE.parent/'Verification.json').read_bytes())['sha256']
    identity = 'font:'+digest+':0'
    family, stamps=engraved_lines(lines,size)
    gap = round(round(size*DPI/72)*.20)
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


def engrave_byline(state):
    """Print a title's existing single-line byline in the same engraved face."""
    page = state['pages'][0]
    edition = state['printEdition']
    spec = edition['pages'][page['pageId']]
    line, = spec['lines']
    source = text_of(page)
    byline = source[line['start']:line['end']]
    title = source[:line['start']].rstrip()
    assert source == title+'\n'+byline
    previous = verify(state,title)
    placement, = spec['images']
    x,y,w,h = placement['rect']
    size = line['sizePt']
    family,(stamp,) = engraved_lines([byline],size)
    with Image.open(BytesIO(base64.b64decode(edition['assets'][previous]['png']))) as main:
        # Keep the title's original pixels at their original page coordinates.
        # Center the new byline on the ink center of its existing typeset line.
        bx,by,bw,bh = line['bounds']
        left = round((bx+bw/2-x)*DPI/72-stamp.width/2)
        top = round((by+bh/2-y)*DPI/72-stamp.height/2)
        assert 0<=left<=main.width-stamp.width and top>main.height
        paper = Image.new('L',(main.width,top+stamp.height),255)
        paper.paste(main,(0,0))
        paper.paste(stamp.convert('L'),(left,top),stamp.getchannel('A'))
    stream = BytesIO()
    paper.save(stream,format='PNG',dpi=(DPI,DPI))
    raw = stream.getvalue()
    asset = sha256(raw).hexdigest()
    edition['assets'][asset] = dict(png=base64.b64encode(raw).decode('ascii'),width=paper.width,height=paper.height)
    placement.update(asset=asset,rect=[x,y,w,paper.height*72/DPI])
    if not any(i['asset']==previous for s in edition['pages'].values() for i in s['images']):
        del edition['assets'][previous]
    spec['lines'] = []
    doc = page['frames'][0]['content']['document']
    title_run,caption_run = [run for block in doc['stories'][0]['blocks'] for run in block['runs']]
    assert title_run['text']==title and caption_run['text'].lstrip('\n')==byline
    style = next(s for s in doc['styles'] if s['styleId']==title_run['styleId'])
    caption_style = dict(style,styleId='style.title.engraved.byline',fontSizeMicroPoints=str(size*1000000))
    doc['styles'] = [*doc['styles'],caption_style]
    caption_run['styleId'] = caption_style['styleId']
    assert verify(state,source)==asset
    return dict(assetSha256=asset,byline=byline,bylineSizePt=size,bylineFont=family,bylineFontSha256=FONT_SHA256)
