"""Extract the chart's native numeral and logotype outlines from the project face."""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from hashlib import sha256
import json

work = Path(__file__).resolve().parent
root = work.parents[2]
font = root/'data/runtime-fonts/Thimfora_79.ttf'
chart = root/'Inputs/Origins_3_Unta_2.jpg'
face = TTFont(font)
glyphs = face.getGlyphSet()

def native(c):
    name = face.getBestCmap()[ord(c)]
    p = SVGPathPen(glyphs)
    glyphs[name].draw(p)
    return p.getCommands().replace('.0 ', ' ')

numbers = [native(c) for c in '0123456789ÀÁ']
assert len(set(numbers)) == 12 and all(d.count('M') == 2 for d in numbers)
for c in '0123456789ÀÁ':
    g = face['glyf'][face.getBestCmap()[ord(c)]]
    assert (g.xMin,g.yMin,g.xMax,g.yMax) == (20,30,249,288)
# Native heading from the four forms at the top of Origins_3_Unta_2.
# Match the four observed left edges in the 500 px/em chart, including its kerning.
data = dict(numerals=numbers, group=native('.'), signature=[native(c) for c in 'êntÉ'],
            origins=[0,430,667,915])
(work/'outlines.js').write_text('const UntaPaths = '+json.dumps(data, separators=(',',':'))+';\n',encoding='utf-8')
print('Chart',sha256(chart.read_bytes()).hexdigest())
print('Thimfora 79',sha256(font.read_bytes()).hexdigest())
