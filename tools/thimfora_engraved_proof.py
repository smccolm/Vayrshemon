"""Verify shaping and geometry, and typeset specimens directly from the saved TTF."""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path

import freetype as ft
import numpy as np
import pathops
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

from thimfora_engraved import (AUTHOR_MASTERS, FAMILY, MASTERS, OP, OUTPUT, pair_corrections, ROOT, SOURCE_FILES,
                              TRIALS, family_name, path_for, trial_directory, print_silhouettes)
from thimfora_engraved_curves import INNER_ARCS, CHARCOAL_EDGES


CHART = ROOT / "data/orthography/chart-transcription.json"
LEDGER = ROOT / "Saves/The Wealth of Nations - Four-Column Progressive Edition/Working/ledger.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def registered_images(stamps):
    # FreeType may allocate transparent rows up to a quadratic control point.
    # Compare ink at the true baseline and origin across different renderers.
    left = min(x for im, x, y in stamps)
    top = max(y for im, x, y in stamps)
    right = max(x+im.width for im, x, y in stamps)
    bottom = min(y-im.height for im, x, y in stamps)
    for im, x, y in stamps:
        canvas = Image.new("RGBA", (right-left, top-bottom))
        canvas.paste(im, (x-left, top-y))
        yield np.asarray(canvas)


class Typesetter:
    def __init__(self, path):
        self.ft = ft.Face(str(path))
        face = hb.Face(path.read_bytes())
        self.font = hb.Font(face)
        hb.ot_font_set_funcs(self.font)
        self.em = face.upem
        self.font.scale = (self.em, self.em)

    def shape(self, text, kern=True):
        b = hb.Buffer()
        b.add_str(text)
        b.direction, b.script, b.language = "ltr", "Latn", "en"
        hb.shape(self.font, b, {"kern": kern})
        return [(g.codepoint, g.cluster, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
                for g, p in zip(b.glyph_infos, b.glyph_positions)]

    def glyph(self, gid, color):
        flags = ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_RENDER
        self.ft.load_glyph(gid, flags | (ft.FT_LOAD_COLOR if color else 0))
        slot = self.ft.glyph
        bm = slot.bitmap
        if not bm.rows or not bm.width:
            return None, 0, 0
        raw = ctypes.string_at(bm._FT_Bitmap.buffer, bm.rows * bm.pitch)
        pixels = np.frombuffer(raw, np.uint8).reshape(bm.rows, bm.pitch)
        if color:
            require(bm.pixel_mode == ft.FT_PIXEL_MODE_BGRA, "Missing color rendering")
            pix = pixels[:, :4*bm.width].reshape(bm.rows, bm.width, 4)
            a = pix[:, :, 3]
            # FreeType returns premultiplied BGRA.
            rgb = pix[:, :, 2::-1].astype(np.float32)
            straight = np.rint(rgb*255 / np.maximum(a[:,:,None], 1)).clip(0,255).astype(np.uint8)
            image = Image.fromarray(np.dstack((straight, a)))
        else:
            image = Image.new("RGBA", (bm.width, bm.rows), (0, 0, 0, 255))
            image.putalpha(Image.fromarray(pixels[:, :bm.width]))
        return image, slot.bitmap_left, slot.bitmap_top

    def setting(self, text, size, color=True):
        """Transparent ink as shaped by HarfBuzz, with its baseline in the crop."""
        self.ft.set_pixel_sizes(0, size)
        placements = []
        x, y = 0, 0
        for gid, _, ax, ay, ox, oy in self.shape(text):
            glyph, left, top = self.glyph(gid, color)
            if glyph:
                placements.append((glyph, round((x+ox)*size/self.em) + left,
                                   -round((y+oy)*size/self.em) - top))
            x, y = x+ax, y+ay
        x0 = min(x for g, x, y in placements)
        y0 = min(y for g, x, y in placements)
        x1 = max(x+g.width for g, x, y in placements)
        y1 = max(y+g.height for g, x, y in placements)
        image = Image.new("RGBA", (x1-x0, y1-y0))
        for glyph, x, y in placements:
            image.alpha_composite(glyph, dest=(x-x0, y-y0))
        return image, -y0


def verify(target, chart, source, engraved, trial=0):
    master = TTFont(MASTERS / SOURCE_FILES[0])
    fill = TTFont(MASTERS / SOURCE_FILES[1])
    facet = TTFont(MASTERS / SOURCE_FILES[2])
    print_design = trial >= 3
    intended = print_silhouettes(trial) if print_design else fill
    revised_names = INNER_ARCS.keys() | (CHARCOAL_EDGES.keys() if trial>=4 else set())
    font = TTFont(target, checkChecksums=2)
    for tag in font.reader.keys():
        font.reader[tag]
    tags = ["cmap", "GDEF", "OS/2"]
    for tag in tags:
        require(master.reader[tag] == font.reader[tag], f"{tag} differs")
    for attr in ["ascent", "descent", "lineGap", "advanceWidthMax", "caretSlopeRise", "caretSlopeRun"]:
        require(getattr(font["hhea"], attr) == getattr(master["hhea"], attr), attr)
    order = master.getGlyphOrder()
    cmap = master.getBestCmap()
    author_glyphs = {cmap[cp] for rev, (_, cp, _, _) in AUTHOR_MASTERS.items() if rev <= trial}
    require(font.getGlyphOrder()[:len(order)] == order, "Original glyph IDs changed")
    for name in order:
        require(master["hmtx"][name] == font["hmtx"][name], name + " metrics")
    letters = [i for row in chart["letters"] for i in row[1:3]]
    numerals = [row[1] for row in chart["numerals"]]
    marks = sorted(set(cmap) - set(letters + numerals + [32, 160]))
    require((len(set(letters)), len(set(numerals)), len(marks), len(cmap)) == (94, 12, 13, 121), "Coverage")
    visible = [cmap[i] for i in letters + numerals + marks]
    require(set(visible) == set(font["COLR"].ColorLayers), "Missing visible engraving")
    raw_fill = Typesetter(MASTERS / SOURCE_FILES[1])
    for f in [raw_fill, source, engraved]:
        f.ft.set_pixel_sizes(0, 768)
    max_color_outside = 0
    max_color_missing = 0
    max_mono_outside = 0
    max_mono_rim_loss = 0
    min_tone_range = 255
    min_tones = 256
    designs = font.getGlyphSet()
    internal_vectors = 0
    variants = {}
    if print_design:
        require(all(c.red == c.green == c.blue for pal in font["CPAL"].palettes for c in pal),
                "Chromatic paint in the print master")
    for n in visible:
        gid = font.getGlyphID(n)
        base = font["glyf"][n]
        rim_name = f"eng{gid}.rim"
        if trial >= 2:
            # Every control point, on-curve flag and contour end of the
            # original silhouette precedes the new interior paper cuts.
            outline = intended["glyf"][n]
            length = len(outline.coordinates)
            require(base.coordinates[:length] == outline.coordinates[:] and
                    base.flags[:length] == outline.flags and
                    base.endPtsOfContours[:outline.numberOfContours] == outline.endPtsOfContours,
                    n + " altered single-ink silhouette")
            require(base.numberOfContours > outline.numberOfContours, n + " missing paper cuts")
        else:
            require(base.components[0].glyphName == rim_name and
                    all(c.getComponentInfo()[1] == (1, 0, 0, 1, 0, 0) for c in base.components), n + " transform")
        checks = [(f"eng{gid}.solid", intended)]
        if not print_design:
            checks += [(rim_name, master), (f"eng{gid}.facet", facet)]
        for name, other in checks:
            require(font["glyf"][name].compile(font["glyf"], recalcBBoxes=False) ==
                    other["glyf"][n].compile(other["glyf"], recalcBBoxes=False), n + " source outline")
        author_shape = n in author_glyphs
        extent = intended["glyf"][n] if author_shape else master["glyf"][n]
        for attr in ["xMin", "yMin", "xMax", "yMax"]:
            require(getattr(extent, attr) == getattr(base, attr), n + " bounds")
        silhouette = path_for(designs, f"eng{gid}.solid")
        if print_design and n in revised_names and not author_shape:
            old = path_for(fill.getGlyphSet(), n)
            require(abs(pathops.op(old, silhouette, OP.DIFFERENCE).area) < .001, n+" lost weight")
            require(silhouette.area > old.area and
                    len(list(silhouette.contours)) == len(list(old.contours)), n+" counter or stroke topology changed")
            variants[n] = round(100*(silhouette.area/old.area-1), 2)
        details = [v.name for v in font["COLR"].ColorLayers[n][1:]]+[n if trial>=2 else f"eng{gid}.ink"]
        for layer in details:
            beyond = pathops.op(path_for(designs, layer), silhouette, OP.DIFFERENCE)
            require(abs(beyond.area) < .00001, layer + " extends outside the master")
            internal_vectors += 1
        ref = engraved.glyph(font.getGlyphID(f"eng{gid}.solid"), False) if print_design else raw_fill.glyph(gid, False)
        original, paint, single, original_rim = registered_images(
            [ref, engraved.glyph(gid, True), engraved.glyph(gid, False), source.glyph(gid, False)])
        alpha = original[:, :, 3]
        mono = single[:, :, 3]
        opaque, blank = alpha == 255, alpha == 0
        max_color_outside = max(max_color_outside, int(paint[:, :, 3][blank].max(initial=0)))
        max_color_missing = max(max_color_missing, int(255-paint[:, :, 3][opaque].min(initial=255)))
        max_mono_outside = max(max_mono_outside, int(mono[blank].max(initial=0)))
        if trial < 2:
            max_mono_rim_loss = max(max_mono_rim_loss, 255-int(mono[original_rim[:,:,3]==255].min(initial=255)))
        require(max(max_color_outside, max_color_missing, max_mono_outside, max_mono_rim_loss) <= 1,
                f"{n} silhouette raster mismatch {max_color_outside, max_color_missing, max_mono_outside, max_mono_rim_loss}")
        tones = paint[:, :, 1][opaque]
        min_tone_range = min(min_tone_range, int(tones.max()) - int(tones.min()))
        min_tones = min(min_tones, len(np.unique(tones)))
    require(min_tone_range >= 130 and min_tones >= 70, "Incomplete shading on a mark")
    sizes = [32,48,72,96,192,384]
    for ppem in sizes:
        engraved.ft.set_pixel_sizes(0, ppem)
        for n in visible:
            for flag in (0, ft.FT_LOAD_COLOR):
                engraved.ft.load_glyph(font.getGlyphID(n), ft.FT_LOAD_RENDER | flag)
                bm = engraved.ft.glyph.bitmap
                require(any(ctypes.string_at(bm._FT_Bitmap.buffer, bm.pitch*bm.rows)), n + " missing at " + str(ppem))
    legacy = dict(master["kern"].kernTables[0].kernTable)
    contours = [path_for(intended.getGlyphSet(), name) for name in order]
    corrections = []
    pair_deltas = pair_corrections(trial)
    for (a,b), amount in pair_deltas.items():
        key = cmap[a], cmap[b]
        legacy[key] = legacy.get(key, 0) + amount
    require(legacy == font["kern"].kernTables[0].kernTable, "Legacy kerning differs from the intended pairs")
    active = 0
    collisions = 0
    for first in cmap:
        for second in cmap:
            pair = chr(first) + chr(second)
            with_kern = source.shape(pair)
            without_kern = source.shape(pair, False)
            actual = engraved.shape(pair)
            expected = list(with_kern)
            if (first, second) in pair_deltas:
                change = pair_deltas[first, second]
                g,c,ax,ay,ox,oy = expected[0]
                expected[0] = g,c,ax+change,ay,ox,oy
                corrections.append(dict(left=f"U+{first:04X}", right=f"U+{second:04X}", xAdvanceDelta=change))
            require(expected == actual, f"Shaping changed for {pair!r}")
            require(without_kern == engraved.shape(pair, False), f"Default advance changed for {pair!r}")
            active += actual != without_kern
            one,two = actual
            a,b = contours[one[0]],contours[two[0]]
            if not a.area or not b.area:
                continue
            dx,dy = one[2]+two[4]-one[4], one[3]+two[5]-one[5]
            l0,b0,r0,t0 = a.bounds
            l1,b1,r1,t1 = b.bounds
            if r0 <= l1+dx or r1+dx <= l0 or t0 <= b1+dy or t1+dy <= b0:
                continue
            overlap = abs(pathops.op(a,b.transform(1,0,0,1,dx,dy),OP.INTERSECTION).area)
            collisions += overlap > .01
    require(active > 0, "Kerning not exercised")
    require(collisions == 0, f"{collisions} pair collisions")
    return dict(
        font=target.name, sha256=checksum(target),
        sources={p: checksum(MASTERS / p) for p in SOURCE_FILES},
        fontUnitsPerEm=master["head"].unitsPerEm, originalGlyphIDs=len(order),
        maximaMinimaPairs=len(letters)//2, untaDigits=len(numerals),
        punctuation=[f"U+{s:04X}" for s in marks], spacingCharacters=["U+0020", "U+00A0"],
        byteIdenticalSourceTables=tags, originalAdvancesAndBearings="all", originalVerticalMetrics=True,
        sourceLegacyKerningEntries=len(master["kern"].kernTables[0].kernTable),
        engravedLegacyKerningEntries=len(legacy), pairAdjustments=corrections,
        otherShapedPairsIdentical=len(cmap)**2-len(corrections),
        pairSilhouetteIntersectionsOverOneHundredthSquareUnit=collisions,
        harfBuzzPairComparisonsPerKerningSetting=len(cmap)**2,
        testedKerningSettings=["on", "off"], pairsWithActiveOpenTypeAdjustment=active,
        exactVerifiedDesignOutlines=len(visible)*(1 if print_design else 3), singleInkConstruction=(
            "Directional paper ridge with tapered, locally oriented pencil cuts" if trial>=4 else
            "Black outline with a continuous paper ridge and ruled white cuts" if trial==3 else
            "Original full silhouette with enclosed ridge and hatch cuts" if trial==2 else "Identity composite with original rim"),
        **({"curveAreaIncreasePercent":variants,"rulingPitchDesignUnits":5.3,
            "rulingWidthsDesignUnits":[1,1.4],"neutralPalette":True} if trial==3 else {}),
        **({"curveAreaIncreaseFromMasterPercent":variants,"neutralPalette":True} if trial>=4 else {}),
        interiorVectorLayersCheckedAgainstSourceSilhouettes=internal_vectors,
        colorFormat="COLR v0 / CPAL", monochromeFormat="TrueType glyf",
        rasterProofPpem=768, maximumAlphaInEmptySourcePixels=dict(color=max_color_outside, oneInk=max_mono_outside),
        maximumAlphaLossInOpaqueSourcePixels=max_color_missing,
        hintedRenderSizesPpem=sizes, minimumOpaqueGrayRangeAcrossGlyphs=min_tone_range,
        minimumDistinctGraysAcrossGlyphs=min_tones, freeType=".".join(map(str, ft.version())),
        harfBuzz=hb.version_string(),
    ), marks


def specimen(directory, engraved, chart, marks, title, trial=0):
    width, height = 2020, 2280
    paper = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(paper)
    type_dir = Path("C:/Windows/Fonts")
    def face(size, serif=False):
        return ImageFont.truetype(str(type_dir / ("georgia.ttf" if serif else "segoeui.ttf")), size)
    def label(x, y, text, size=25, fill="#444444", anchor="lm", serif=False):
        draw.text((x,y), text, font=face(size, serif), fill=fill, anchor=anchor)
    def rule(y):
        draw.line((80,y,width-80,y), fill="#bcbcbc", width=2)
    def native(text, size, cx, baseline, color=True):
        line, asc = engraved.setting(text, size, color)
        paper.paste(line, (round(cx-line.width/2), baseline-asc), line)
    def centered_title(baseline, color):
        advance = sum(p[2] for p in engraved.shape(title))
        size = int(1725*engraved.em/advance)
        native(title, size, width/2, baseline, color)

    label(80,81,FAMILY,65,fill="#171717",serif=True)
    label(width-80,87,f"Trial {trial:02}   /   {TRIALS[trial]}" if trial else "Regular   /   1.000",28,anchor="rm")
    rule(145)
    label(80,193,"The Wealth of Nations",31,serif=True)
    centered_title(395, True)
    rule(507)
    label(80,561,"Thimfora",39,fill="#171717",serif=True)
    label(width-80,561,"Maxima and Minima in chart order",26,anchor="rm")
    for i, row in enumerate(chart["letters"]):
        col, line = i%8, i//8
        x, y = 80+(col+.5)*(width-160)/8, 672+line*128
        native(chr(row[1])+chr(row[2]), 140, x, y)
        label(x,y+46,row[4] or row[3],21,anchor="mm")
    rule(1384)
    label(80,1437,"Unta",38,fill="#171717",serif=True)
    for i, (value, scalar, _) in enumerate(chart["numerals"]):
        x = 80+(i+.5)*(width-160)/12
        native(chr(scalar), 156, x, 1535)
        label(x,1573,str(value),22,anchor="mm")
    rule(1612)
    label(80,1662,"Punctuation",38,fill="#171717",serif=True)
    for i, scalar in enumerate(marks):
        x = 80+(i+.5)*(width-160)/len(marks)
        native(chr(scalar), 156, x, 1771)
        label(x,1811,f"U+{scalar:04X}",20,anchor="mm")
    rule(1851)
    label(80,1903,"Maxima Ā before Unta",32,serif=True)
    for i, digit in enumerate("0389"):
        x = 560+(i+.5)*340
        native(chr(196)+digit, 185, x, 1968)
        label(x,2011,digit,22,anchor="mm")
    rule(2051)
    label(80,2103,"Single-ink setting",32,serif=True)
    # Repeat the same title so the two built-in renderings can be compared.
    native(title, 190, width/2, 2219, False)
    paper.save(directory / (family_name(trial)+" - Specimen.png"), dpi=(200,200))
    return title_artwork(directory, engraved, title, trial)


def title_artwork(directory, engraved, title, trial):
    advance = sum(p[2] for p in engraved.shape(title))
    title_image, _ = engraved.setting(title, round(4096*engraved.em/advance))
    padded = Image.new("RGBA", (title_image.width+64, title_image.height+64))
    padded.alpha_composite(title_image, (32,32))
    suffix = f" {trial:02} {TRIALS[trial]}" if trial else ""
    result = directory / ("The Wealth of Nations - Engraved Title"+suffix+".png")
    if trial >= 3:
        padded = padded.convert("LA")
    padded.save(result, dpi=(600,600))
    return dict(titleArtwork=result.name, titleArtworkPixels=list(padded.size),
                titleArtworkDpi=600, proof="HarfBuzz positioning, FreeType rasterization of the issued TTF")


def compare(directory, old, new, title):
    width, height = 1720, 930
    paper = Image.new("RGB", (width,height), "white")
    draw = ImageDraw.Draw(paper)
    serif = ImageFont.truetype("C:/Windows/Fonts/georgia.ttf", 36)
    small = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 23)
    def ink(face, s, size, center, baseline):
        im, asc = face.setting(s, size)
        paper.paste(im, (round(center-im.width/2), baseline-asc), im)
    size = round(1544*new.em/sum(g[2] for g in new.shape(title)))
    for i, face in enumerate((old, new)):
        y = 36 + i*272
        draw.text((64,y), f"{i+1:02}   {TRIALS[i+1]}", font=serif, fill="#202426")
        if i == 0:
            draw.text((width-62,y+8),"The Wealth of Nations",anchor="rt",font=small,fill="#505557")
        ink(face,title,size,width/2,y+159)
        draw.line((64,y+235,width-64,y+235),fill="#c4c8c9",width=2)
    for i, face in enumerate((old,new)):
        x = 63+i*830
        draw.text((x,575),f"{i+1:02}   {TRIALS[i+1]} detail",font=small,fill="#464c4f")
        ink(face,title[:2],570,x+243,862)
        ink(face,"À",570,x+576,862)
        ink(face,".",570,x+704,862)
    draw.line((860,576,860,890),fill="#d6d9da",width=2)
    result = directory / "Thimfora Engraved 01 and 02 - Comparison.png"
    paper.save(result, dpi=(180,180))
    return result.name


def main(directory, trial=0):
    chart = json.loads(CHART.read_text(encoding="utf8"))
    target = directory / (family_name(trial) + ".ttf")
    source, engraved = Typesetter(MASTERS/SOURCE_FILES[0]), Typesetter(target)
    result, marks = verify(target, chart, source, engraved, trial)
    if trial >= 8:
        from thimfora_nefron_proof import glyph_revision_comparison
        previous = Typesetter(trial_directory(trial-1)/(family_name(trial-1)+".ttf"))
        result.update(glyph_revision_comparison(directory,previous,engraved,trial))
        ledger = json.loads(LEDGER.read_text(encoding="utf8"))
        title = next(u["text"] for u in ledger["units"] if u["id"] == "smith.title.001")
        require(all(chr(cp) in title for rev, (_, cp, _, _) in AUTHOR_MASTERS.items() if rev <= trial),
                "Expected each author edit in the title")
        result.update(title_artwork(directory,engraved,title,trial))
        with Image.open(directory/result["titleArtwork"]) as artwork:
            proof = Image.new("L",artwork.size,255)
            proof.paste(artwork.getchannel("L"), mask=artwork.getchannel("A"))
            proof.thumbnail((2050,500),Image.Resampling.LANCZOS)
            result["titleProof"] = f"The Wealth of Nations - Title Proof {trial:02}.png"
            proof.save(directory/result["titleProof"])
    elif trial == 7:
        from thimfora_nefron_proof import author_comparison
        earlier = [Typesetter(trial_directory(i)/(family_name(i)+".ttf")) for i in (5,6)]
        result.update(author_comparison(directory,[*earlier,engraved]))
    elif trial == 6:
        from thimfora_nefron_proof import outer_nefron_proof
        faces = [Typesetter(trial_directory(i) / (family_name(i) + ".ttf")) for i in (4,5)]
        result.update(outer_nefron_proof(directory, [*faces, engraved], chart, marks))
    elif trial==5:
        from thimfora_nefron_proof import nefron_proof
        previous=Typesetter(trial_directory(4)/(family_name(4)+".ttf"))
        result.update(nefron_proof(directory,engraved,previous,chart,marks))
    else:
        ledger = json.loads(LEDGER.read_text(encoding="utf8"))
        title = next(u["text"] for u in ledger["units"] if u["id"] == "smith.title.001")
        result.update(specimen(directory, engraved, chart, marks, title, trial))
    if trial:
        result.update(trial=trial, finish=TRIALS[trial])
        original = TTFont(OUTPUT / (FAMILY+".ttf"))
        numbered = TTFont(target)
        if trial == 1:
            same = [t for t in original.reader.keys() if t not in ("head","name")]
            require(all(original.reader[t] == numbered.reader[t] for t in same), "Trial 01 design differs from original")
            result["identicalDesignTablesToFirstDelivery"] = same
        if trial == 2:
            first = trial_directory(1) / (family_name(1)+".ttf")
            require(all(original.reader[t]==numbered.reader[t] for t in ("cmap","GPOS","GDEF","kern")),
                    "Trial 02 changed the encoding or kerning")
            result["comparison"] = compare(directory, Typesetter(first), engraved, title)
        if trial in (3,4):
            from thimfora_engraved_print_proof import print_comparison
            require(all(original.reader[t]==numbered.reader[t] for t in ("cmap","GPOS","GDEF","kern")),
                    "Print trial changed the encoding or kerning")
            first, previous = [Typesetter(trial_directory(i)/(family_name(i)+".ttf")) for i in (1,trial-1)]
            result.update(print_comparison(directory,(previous,engraved),first,title,trial))
            if trial==4:
                from thimfora_engraved_reference_proof import reference_proof
                result.update(reference_proof(directory,previous,engraved))
    path = directory / "Verification.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--trial", type=int, choices=(0,*TRIALS), default=0)
    args = parser.parse_args()
    main(args.output or trial_directory(args.trial), args.trial)
