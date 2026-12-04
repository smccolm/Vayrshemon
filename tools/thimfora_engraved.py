"""Build the Thimfora Engraved display face from its three registered masters.

Run with fontTools, skia-pathops, OpenCV, NumPy and freetype-py. The companion
proof script also uses HarfBuzz and Pillow. All dimensions below are font units.
"""
import argparse
import hashlib
import json
from copy import deepcopy
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree

import pathops
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.otlLib.builder import buildLookup, buildPairPosGlyphs, buildValue
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates, USE_MY_METRICS
from fontTools.ttLib.tables.ttProgram import Program
from thimfora_engraved_relief import Relief, TONES
from thimfora_engraved_curves import INNER_ARCS, CHARCOAL_EDGES, corrected_glyph


ROOT = Path(__file__).resolve().parents[1]
MASTERS = ROOT / "data" / "runtime-fonts"
SOURCE_FILES = ["Thimfora_79.ttf", "Thimfora_80_Infill.ttf", "Thimfora_81_Fragments.ttf"]
OUTPUT = ROOT / "Inputs" / "font files" / "Thimfora Engraved"
FAMILY = "Thimfora Engraved"
TRIALS = {1: "Graphite", 2: "Gunmetal", 3: "Black Steel",
          4: "Charcoal Etching", 5: "Charcoal Etching", 6: "Charcoal Etching",
          7: "Charcoal Etching", 8: "Charcoal Etching", 9: "Charcoal Etching"}
AUTHOR_MASTERS = {
    7: ("nefron", 110, 249, "7c7eddea2099a1d7ca3c42cf3e38756e2b98471a06e686c3fa6542ffdc917126"),
    8: ("süden", 219, 242, "d1baec561892376af7bafa1a1add2336c3de9fc51f845386f7c97308a5a28c04"),
    9: ("pāter", 112, 289, "b16a15e40f1aaa3043721878bd57cafbb03edd5f57e89e5bb1984ce96d75a09a"),
}
OP = pathops.PathOp
# Maxima alna before Unta zero, eight and nine. A 23-unit advance clears
# their shared upper-left stroke by 14 units, like alna before three or four.
PAIR_CORRECTIONS = {(0x00C4, n): 23 for n in (0x30, 0x38, 0x39)}

# Extra clearance after minima nefron, rounded to the nearest font unit.
# Each value is the change in first horizontal contact with that following
# outline when sliding it toward the 06 shoulder rather than the 05 shoulder.
NEFRON_FOLLOWING = {
    2: "f\xd4", 3: "h\xd0\xde", 5: "3", 6: "Fp\xce\xcf", 7: "q",
    9: "18m", 10: "X", 11: "\xc3", 14: "04579\xc0\xc1\xeb",
    15: "Agluvxy\xc7\xc9",
    16: ("26?CEGHLMNPRSTVYaceijrswz\xc2\xc4\xc5\xc6\xc8\xcc\xcd\xd1"
         "\xd5\xd6\xd7\xd8\xd9\xda\xdb\xdc\xdf\xe0\xe1\xe2\xe3\xe4\xe5\xe6\xe7\xe8\xe9\xea"),
}


def pair_corrections(trial):
    if trial == 6:
        return PAIR_CORRECTIONS | {(ord("n"), ord(c)): delta for delta, chars in NEFRON_FOLLOWING.items() for c in chars}
    if trial >= 7:
        return PAIR_CORRECTIONS | author_nefron_spacing()
    return PAIR_CORRECTIONS


def path_for(glyph_set, name):
    path = pathops.Path()
    glyph_set[name].draw(path.getPen())
    return path


def first_contact(left, right):
    # Sweep first because a detached mark can have disjoint contact intervals.
    def intersects(x):
        return abs(pathops.op(left, right.transform(1,0,0,1,x,0), OP.INTERSECTION).area) > .01
    hi = left.bounds[2] - right.bounds[0] + 1
    limit = left.bounds[0] - right.bounds[2] - 1
    while hi > limit:
        lo = hi - 2
        if intersects(lo):
            for _ in range(15):
                mid = (lo + hi)/2
                if intersects(mid):
                    lo = mid
                else:
                    hi = mid
            return hi
        hi = lo


@lru_cache(maxsize=1)
def author_nefron_spacing():
    # Match the pre-06 optical clearance on either side of the author's cut.
    fonts = [print_silhouettes(i) for i in (5,7)]
    sets = [font.getGlyphSet() for font in fonts]
    cmap = fonts[0].getBestCmap()
    changes = {}
    for cp, name in cmap.items():
        if not fonts[0]["glyf"][name].numberOfContours:
            continue
        for left,right in {(110,cp), (cp,110)}:
            values = [first_contact(path_for(gs,cmap[left]),path_for(gs,cmap[right])) for gs in sets]
            if values != [None,None]:
                delta = round(values[1]-values[0])
                if delta:
                    changes[left,right] = delta
    return changes


def inset(path, distance):
    stroke = pathops.Path(path)
    stroke.stroke(2 * distance, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
    stroke.convertConicsToQuads(0.1)
    return pathops.op(path, stroke, OP.DIFFERENCE)


def face_edge(path, dx, dy, interior):
    """Part of an existing face exposed by light from the opposite direction."""
    translated = path.transform(1, 0, 0, 1, dx, dy)
    return pathops.op(interior, translated, OP.DIFFERENCE)


def hatch_field(bounds, period, width, phase=0):
    # Parallel graver cuts in local design coordinates. Translating a mark,
    # such as a quotation sign, also translates the phase of its engraving.
    x0, y0, x1, y1 = bounds
    slope = 0.54
    field = pathops.Path()
    offset = y0 - slope * (x1 - x0) - period + phase
    while offset <= y1 + period:
        end = offset + slope * (x1 - x0)
        field.moveTo(x0, offset)
        field.lineTo(x1, end)
        field.lineTo(x1, end + width)
        field.lineTo(x0, offset + width)
        field.close()
        offset += period
    return field


def tt_outline(path):
    pen = TTGlyphPen(None)
    oriented = pathops.Path(path)
    # PathOps emits counterclockwise outer boundaries. TrueType's convention
    # is clockwise, including inside a composite with the source outlines.
    oriented.reverse()
    oriented.draw(Cu2QuPen(pen, max_err=0.35))
    return pen.glyph()


def identity_composite(font, names):
    pen = TTGlyphPen(font["glyf"])
    for name in names:
        pen.addComponent(name, (1, 0, 0, 1, 0, 0))
    glyph = pen.glyph()
    glyph.components[0].flags |= USE_MY_METRICS
    return glyph


def family_name(trial):
    return f"{FAMILY} {trial:02} {TRIALS[trial]}" if trial else FAMILY


def trial_directory(trial):
    return OUTPUT / f"{trial:02} - {TRIALS[trial]}" if trial else OUTPUT


def finish_names(font, trial):
    table = font["name"]
    family = family_name(trial)
    ps = family.replace(" ", "") + "-Regular"
    version = f"1.{trial:03}"
    font["head"].fontRevision = float(version)
    values = {
        1: family, 2: "Regular", 3: f"{ps}-{version}",
        4: family, 5: "Version " + version, 6: ps,
        16: family, 17: "Regular",
    }
    for rec in table.names:
        if rec.nameID in values:
            rec.string = values[rec.nameID].encode(rec.getEncoding())
    for key, value in values.items():
        table.setName(value, key, 3, 1, 0x409)
        table.setName(value, key, 1, 0, 0)


def finish_kerning(font, cmap, trial):
    legacy = font["kern"].kernTables[0].kernTable
    additions = {}
    for (left, right), change in pair_corrections(trial).items():
        pair = cmap[left], cmap[right]
        legacy[pair] = legacy.get(pair, 0) + change
        additions[pair] = (buildValue({"XAdvance": change}), None)
    table = font["GPOS"].table
    index = len(table.LookupList.Lookup)
    table.LookupList.Lookup.append(buildLookup(buildPairPosGlyphs(additions, font.getReverseGlyphMap())))
    table.LookupList.LookupCount = index+1
    for record in table.FeatureList.FeatureRecord:
        if record.FeatureTag == "kern":
            record.Feature.LookupListIndex.append(index)
            record.Feature.LookupCount = len(record.Feature.LookupListIndex)


def steel_color(tone):
    # The midtones carry the blue-gray steel cast. Specular highlights
    # approach the color of the paper, as they do on polished metal.
    t = tone / 255
    mid = 4*t*(1-t)
    return (max(0,tone-4-9*mid), tone+1+2*mid, min(255,tone+5+9*mid))


def incised_outline(solid, cuts):
    result = deepcopy(solid)
    count = len(result.coordinates)
    result.coordinates.extend(cuts.coordinates)
    result.flags.extend(cuts.flags)
    result.endPtsOfContours.extend(count+p for p in cuts.endPtsOfContours)
    result.numberOfContours = len(result.endPtsOfContours)
    # The source hints address the phantom points after the original outline.
    result.program = Program()
    result.program.fromBytecode([])
    return result


def author_outline(trial):
    name, cp, advance, digest = AUTHOR_MASTERS[trial]
    master = trial_directory(trial) / f"Lowercase {name} - author master.svg"
    data = master.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Trial {trial:02} requires the author's original SVG export")
    root = ElementTree.fromstring(data)
    model = json.loads(root.find("{*}metadata").text)
    path = root.find("{*}path")
    if (model["codepoint"], model["unitsPerEm"], model["advance"], path.get("transform")) != (cp,1000,advance,"scale(1 -1)"):
        raise ValueError(f"Unexpected {name} registration")
    recorded = RecordingPen()
    for nodes in model["contours"]:
        recorded.moveTo(tuple(nodes[0]["p"]))
        for a, b in zip(nodes, nodes[1:]+nodes[:1]):
            recorded.curveTo(tuple(a["outgoing"]), tuple(b["incoming"]), tuple(b["p"]))
        recorded.closePath()
    drawn = RecordingPen()
    parse_path(path.get("d"), drawn)
    if drawn.value != recorded.value:
        raise ValueError("SVG path disagrees with the editable cubic master")
    return recorded


def print_silhouettes(trial=3):
    fill = TTFont(MASTERS / SOURCE_FILES[1], recalcTimestamp=False)
    for name in (INNER_ARCS.keys() | CHARCOAL_EDGES.keys() if trial>=4 else INNER_ARCS):
        fill["glyf"][name] = corrected_glyph(fill["glyf"][name], name, trial)
    for revision, (_, cp, _, _) in AUTHOR_MASTERS.items():
        if revision > trial:
            continue
        pen = TTGlyphPen(None)
        author_outline(revision).replay(Cu2QuPen(pen, max_err=.15, reverse_direction=True))
        drawing = pen.glyph()
        drawing.recalcBounds(fill["glyf"])
        fill["glyf"][fill.getBestCmap()[cp]] = drawing
    return fill


def join_at_nefron_waist(revised, approved, skip_approved=0):
    """Copy native detail contours, clipping only those spanning both bowls."""
    top_half = pathops.Path()
    top_half.moveTo(-1, 52)
    top_half.lineTo(300, 52)
    top_half.lineTo(300, 250)
    top_half.lineTo(-1, 250)
    top_half.close()
    coords, flags, ends = GlyphCoordinates(), revised.flags[:0], []
    for source, take_lower, skip in ((revised, False, 0), (approved, True, skip_approved)):
        start = 0
        native = pathops.Path()
        source.draw(native.getPen(), None)
        for i, (end, outline) in enumerate(zip(source.endPtsOfContours, native.contours, strict=True)):
            points = source.coordinates[start:end+1]
            controls = source.flags[start:end+1]
            start = end+1
            if i < skip:
                continue
            low, high = min(y for _,y in points), max(y for _,y in points)
            if (take_lower and high <= 52) or (not take_lower and low >= 52):
                coords.extend(points)
                flags.extend(controls)
                ends.append(len(coords)-1)
            elif low < 52 < high:
                clipped = pathops.op(outline, top_half, OP.DIFFERENCE if take_lower else OP.INTERSECTION)
                if outline.clockwise:
                    clipped.reverse()
                pen = TTGlyphPen(None)
                clipped.draw(Cu2QuPen(pen, max_err=.35))
                piece = pen.glyph()
                ends.extend(len(coords)+p for p in piece.endPtsOfContours)
                coords.extend(piece.coordinates)
                flags.extend(piece.flags)
    revised.coordinates, revised.flags, revised.endPtsOfContours = coords, flags, ends
    revised.numberOfContours = len(ends)
    return revised


def build_single_ink(font, fill, trial=3):
    # The actual one-ink cuts and the neutral plates share one set of curves.
    buffer = BytesIO()
    fill.save(buffer)
    buffer.seek(0)
    relief = Relief(buffer, MASTERS / SOURCE_FILES[2], font["head"].unitsPerEm)
    outlines = fill.getGlyphSet()
    order = list(font.getGlyphOrder())
    extra, layers = [], {}
    tones = [11, 15, *TONES]
    if trial >= 4:
        from thimfora_engraved_charcoal import CharcoalFinish
        finish = CharcoalFinish()
        tones = [14,18,*TONES]
    if trial == 6:
        trial05 = TTFont(trial_directory(5) / (family_name(5) + ".ttf"))
    for gid, name in enumerate(order):
        solid = fill["glyf"][name]
        if not solid.numberOfContours:
            continue
        if trial >= 4:
            cut, tonal, left, top, marks = finish.surface(relief,gid,name)
            masks = (cut,)
        else:
            masks, tonal, left, top = relief.gunmetal(gid, single_ink=True)
        paths = []
        for mask in masks:
            glyph = relief.plate(mask, left, top, .5)
            path = pathops.Path()
            glyph.draw(path.getPen(), fill["glyf"])
            paths.append(path)
        # Two widths on the same ruling give a bright and a shadowed face.
        # Their centerlines coincide. Hairlines stay straight between ends.
        ridge = paths[0]
        if trial >= 4:
            dark, light, ruling = [pathops.simplify(p) for p in marks]
        else:
            bounds = path_for(outlines, name).bounds
            ruling = pathops.Path()
            for zone, width in zip(paths[1:],(1.00,1.40)):
                field = hatch_field(bounds, 5.3, width, -width/2)
                cuts = pathops.op(zone, field, OP.INTERSECTION)
                ruling = pathops.op(ruling, cuts, OP.UNION)
        # PathOps produces counterclockwise exterior cuts. They are appended
        # as holes in the clockwise solid, leaving the native Béziers intact.
        pen = TTGlyphPen(None)
        cuts = pathops.op(ridge, ruling, OP.UNION)
        retain_lower_bowl = trial == 6 and name == "n"
        cuts.draw(Cu2QuPen(pen, max_err=.35))
        paper = pen.glyph()
        if retain_lower_bowl:
            paper = join_at_nefron_waist(paper, trial05["glyf"][name], skip_approved=solid.numberOfContours)
        font["glyf"][name] = incised_outline(solid, paper)
        layers[name] = []
        advance = font["hmtx"][name][0]
        def plate(label, glyph, index):
            layer = f"eng{gid}.{label}"
            if retain_lower_bowl and label != "solid":
                glyph = join_at_nefron_waist(glyph, trial05["glyf"][layer])
            glyph.recalcBounds(font["glyf"])
            font["glyf"][layer] = glyph
            font["hmtx"][layer] = (advance, glyph.xMin)
            layers[name].append((layer, index))
            extra.append(layer)
        plate("solid", deepcopy(solid), 0)
        previous = tones[0]
        for i, value in enumerate(tones[1:], 1):
            glyph = relief.plate(tonal, left, top, (previous+value)/2)
            if glyph.numberOfContours:
                plate(f"tone{value}", glyph, i)
            previous = value
        if trial >= 4:
            for index,(label,marks_path) in enumerate((("graphite",dark),("paper",light)),len(tones)):
                mark_glyph = tt_outline(marks_path)
                if mark_glyph.numberOfContours:
                    plate(label,mark_glyph,index)
        else:
            plate("ruling", tt_outline(ruling), len(tones))
    font.setGlyphOrder(order+extra)
    font["COLR"] = buildCOLR(layers, version=0, glyphMap=font.getReverseGlyphMap())
    opaque = [(v/255,)*3+(1.,) for v in tones]
    finish_colors = [(.07,.07,.07,.24),(.78,.78,.78,.25)] if trial>=4 else [(.43,.43,.43,.34)]
    font["CPAL"] = buildCPAL([opaque+finish_colors])


def build(directory, trial=0):
    if trial >= 3:
        font = TTFont(MASTERS/SOURCE_FILES[0], recalcTimestamp=False)
        fill = print_silhouettes(trial)
        build_single_ink(font, fill, trial)
        return save_face(font, fill.getBestCmap(), directory, trial)
    font, fill_font, inset_font = [
        TTFont(MASTERS / file, recalcTimestamp=False) for file in SOURCE_FILES
    ]
    glyph_set, fill_set, inset_set = [f.getGlyphSet() for f in (font, fill_font, inset_font)]
    relief = Relief(MASTERS / SOURCE_FILES[1], MASTERS / SOURCE_FILES[2], font["head"].unitsPerEm)
    order = list(font.getGlyphOrder())
    additions, palette, records = [], [], {}
    for gid, name in enumerate(order):
        if not font["glyf"][name].numberOfContours:
            continue
        rim = path_for(glyph_set, name)
        solid = path_for(fill_set, name)
        recess = path_for(inset_set, name)
        assembled = pathops.op(rim, recess, OP.UNION)
        if abs(pathops.op(assembled, solid, OP.XOR).area) > 0.001:
            raise ValueError(f"Unregistered source geometry for {name}")
        advance, bearing = font["hmtx"][name]
        layers = []

        def add_glyph(suffix, glyph, lsb=None):
            layer_name = f"eng{gid}.{suffix}"
            glyph.recalcBounds(font["glyf"])
            font["glyf"][layer_name] = glyph
            font["hmtx"][layer_name] = (advance, glyph.xMin if lsb is None else lsb)
            additions.append(layer_name)
            return layer_name

        def paint(layer_name, gray, opacity=1.0):
            color = (gray, opacity)
            if color not in palette:
                palette.append(color)
            layers.append((layer_name, palette.index(color)))

        def paint_path(suffix, path, gray, opacity=1.0):
            if abs(path.area) > 1:
                glyph = tt_outline(path)
                if glyph.numberOfContours:
                    paint(add_glyph(suffix, glyph), gray, opacity)

        full_name = add_glyph("solid", deepcopy(fill_font["glyf"][name]), fill_font["hmtx"][name][1])
        rim_name = add_glyph("rim", deepcopy(font["glyf"][name]), bearing)
        paint(full_name, 18)
        inset_name = add_glyph("facet", deepcopy(inset_font["glyf"][name]), inset_font["hmtx"][name][1])
        paint(inset_name, 19)
        if trial == 2:
            values, cuts, left, top = relief.gunmetal(gid)
            cut_face = inset(solid, 4.5)
        else:
            values, left, top = relief.lighting(gid)
        last_value = 18
        for level in TONES:
            if trial == 2 and level == 146:
                # The bright arris is printed over the brushed faces.
                for label, phase, width, gray, opacity in (
                    ("graver", 0, 1.65, 18, .39), ("lip", 1.7, .85, 153, .105)
                ):
                    field = hatch_field(solid.bounds, 7.8, width, phase)
                    paint_path(label, pathops.op(cut_face, field, OP.INTERSECTION), gray, opacity)
            plate = relief.plate(values, left, top, (level+last_value)/2)
            if plate.numberOfContours:
                paint(add_glyph(f"tone{level}", plate), level)
            last_value = level
        if trial == 2:
            paper = relief.plate(cuts, left, top, .5, paper_cut=True)
            font["glyf"][name] = incised_outline(fill_font["glyf"][name], paper)
        else:
            well = inset(recess, 1.7)
            hatch_zone = inset(recess, 3.2)
            etched = pathops.op(inset(solid, 4.5), hatch_field(solid.bounds, 7.25, 1.4), OP.INTERSECTION)
            paint_path("etch", etched, 18, .20)
            ink_hatch = pathops.op(hatch_zone, hatch_field(recess.bounds, 13, 2.4), OP.INTERSECTION)
            ink_shadow = face_edge(recess, -5.6, 4.7, well)
            ink = pathops.op(ink_hatch, ink_shadow, OP.UNION)
            ink_name = add_glyph("ink", tt_outline(ink))
            font["glyf"][name] = identity_composite(font, (rim_name, ink_name))
        records[name] = layers

    font.setGlyphOrder(order + additions)
    font["COLR"] = buildCOLR(records, version=0, glyphMap=font.getReverseGlyphMap())
    colors = []
    for gray, alpha in palette:
        rgb = steel_color(gray) if trial == 2 else (gray, gray, gray)
        colors.append(tuple(value/255 for value in rgb) + (alpha,))
    font["CPAL"] = buildCPAL([colors])
    return save_face(font, fill_font.getBestCmap(), directory, trial)


def save_face(font, cmap, directory, trial):
    # Original bitmap-width and hint-threshold caches only cover the old
    # glyph order. The source TrueType programs remain with the source curves.
    for tag in ("LTSH", "hdmx", "VDMX", "DSIG"):
        if tag in font:
            del font[tag]
    font["gasp"] = newTable("gasp")
    font["gasp"].gaspRange = {65535: 10}
    finish_names(font, trial)
    finish_kerning(font, cmap, trial)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / (family_name(trial) + ".ttf")
    temp = target.with_suffix(".building")
    font.save(temp)
    temp.replace(target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--trial", type=int, choices=(0, *TRIALS), default=0)
    args = parser.parse_args()
    print(build(args.output or trial_directory(args.trial), args.trial))
