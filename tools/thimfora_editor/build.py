"""Pack the outline workbench and the registered print silhouettes into offline HTML."""
import json
import math
import unicodedata
from pathlib import Path

from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from adobe_outlines import read_minima


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LIBRARY = ROOT / "Inputs/font files/Thimfora Engraved"


def between(a, b, ratio):
    return [x + (y - x) * ratio for x, y in zip(a, b)]


class OutlinePen(BasePen):
    """Elevate each TrueType quadratic to a cubic, including implied nodes."""
    def __init__(self):
        super().__init__(None)
        self.loops = []

    def _moveTo(self, point):
        self.nodes = []
        self.first = point

    def segment(self, c1, c2, end):
        start = self.nodes[-1][3] if self.nodes else self.first
        self.nodes.append((start, c1, c2, end))

    def _lineTo(self, end):
        start = self._getCurrentPoint()
        self.segment(between(start,end,1/3), between(start,end,2/3), end)

    def _qCurveToOne(self, control, end):
        self.segment(between(self._getCurrentPoint(),control,2/3), between(end,control,2/3), end)

    def _curveToOne(self, c1, c2, end):
        self.segment(c1, c2, end)

    def _closePath(self):
        if self.nodes[-1][3] != self.first:
            self._lineTo(self.first)
        loop = []
        for j, (p, outgoing, _, _) in enumerate(self.nodes):
            incoming = self.nodes[j-1][2]
            a = [i-k for i,k in zip(incoming,p)]
            b = [o-k for o,k in zip(outgoing,p)]
            # Classify opposite tangents without rotating either imported handle.
            denom = math.hypot(*a) * math.hypot(*b)
            linked = bool(denom and sum(x*y for x,y in zip(a,b))/denom < -math.cos(math.radians(.5)))
            loop.append([*p,*incoming,*outgoing, int(linked)])
        self.loops.append(loop)


def data():
    chart = json.loads((ROOT / "data/orthography/chart-transcription.json").read_text("utf8"))
    labels = {row[col]: (row[3], kind) for row in chart["letters"]
              for col,kind in ((1,"Uppercase"),(2,"Lowercase"))}
    labels.update({row[1]: (f"{row[0]} · {row[2]}", "Unta") for row in chart["numerals"]})
    fonts = {v: TTFont(LIBRARY / f"{v} - Charcoal Etching" / f"Thimfora Engraved {v} Charcoal Etching.ttf")
             for v in ("04","05","06")}
    latest = fonts["06"]
    records = {}
    for cp, name in latest.getBestCmap().items():
        if name not in latest["COLR"].ColorLayers:
            continue
        label, kind = labels.get(cp, (unicodedata.name(chr(cp)).lower(), "Punctuation"))
        record = {"name": label, "kind": kind, "advance": latest["hmtx"][name][0]}
        solid = f"eng{latest.getGlyphID(name)}.solid"
        for version in ("06","05","04"):
            pen = OutlinePen()
            fonts[version].getGlyphSet()[solid].draw(pen)
            if version == "06" or pen.loops != record["06"]:
                record[version] = pen.loops
        records[cp] = record
    for cp, stem, path_name, sizes, silhouette in [
        (112, "18_Payter", "Minima_Payter", [16,5,10], [0]),
        (110, "29_Nefron", "Minima_Nefron", [18,3,3,4], [0]),
        (219, "32_Suden", "Minima_Sudden", [4,4,4,4], [0,2]),
    ]:
        glyph = latest.getBestCmap()[cp]
        records[cp]["adobe"] = read_minima(ROOT / "Inputs", stem, path_name, sizes, latest["hmtx"][glyph][1])
        records[cp]["silhouetteContours"] = silhouette
    return {"upem": latest["head"].unitsPerEm, "glyphs": records}


if __name__ == "__main__":
    page = (HERE / "editor.html").read_text("utf8")
    for token, content in {
        "/* STYLES */": (HERE / "editor.css").read_text("utf8"),
        "/* GEOMETRY */": (HERE / "geometry.js").read_text("utf8"),
        "/* APPLICATION */": (HERE / "editor.js").read_text("utf8"),
        "/* GLYPH_DATA */": json.dumps(data(), ensure_ascii=False, separators=(",",":")),
    }.items():
        page = page.replace(token, content)
    target = LIBRARY / "Thimfora Outline Editor.html"
    target.write_text(page, encoding="utf8")
    print(target)
