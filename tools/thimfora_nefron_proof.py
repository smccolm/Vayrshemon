"""Compare the nefron revision to 04 and typeset the chart for glyph review."""
from pathlib import Path

import numpy as np
import pathops
from fontTools.pens.basePen import BasePen, decomposeQuadraticSegment
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

from thimfora_engraved import AUTHOR_MASTERS, OP, author_outline, family_name, first_contact, path_for, trial_directory


def label_font(size, serif=False):
    return ImageFont.truetype(str(Path("C:/Windows/Fonts") / ("georgia.ttf" if serif else "segoeui.ttf")), size)


def stamp(sheet, face, text, size, center, baseline):
    im, asc = face.setting(text, size)
    sheet.paste(im.convert("L"), (round(center-im.width/2), baseline-asc), im.getchannel("A"))


def measure_right_wall(outline, height):
    band = pathops.Path()
    band.moveTo(-100, height-.01)
    band.lineTo(500, height-.01)
    band.lineTo(500, height+.01)
    band.lineTo(-100, height+.01)
    band.close()
    intersections = pathops.op(outline, band, OP.INTERSECTION)
    right = max((p.bounds for p in intersections.contours),key=lambda b:b[2])
    return round(right[2]-right[0],1)


def check_other_glyphs(old, new, glyph_name, check_kerning=True):
    tags = ["cmap", "GDEF", "CPAL"]
    if check_kerning:
        tags.extend(["GPOS", "kern"])
    for tag in tags:
        if old.reader[tag] != new.reader[tag]:
            raise ValueError(f"Changed {tag}")
    verified = 0
    for name, layers in old["COLR"].ColorLayers.items():
        if name == glyph_name:
            continue
        other_layers = new["COLR"].ColorLayers[name]
        if [(t.name,t.colorID) for t in layers] != [(t.name,t.colorID) for t in other_layers]:
            raise ValueError(name+" changed paint order")
        for part in [name]+[t.name for t in layers]:
            a,b = (f["glyf"][part].compile(f["glyf"],recalcBBoxes=False) for f in (old,new))
            if a!=b or old["hmtx"][part]!=new["hmtx"][part]:
                raise ValueError(f"{part} changed outside {glyph_name}")
        verified += 1
    return verified


def check_revision(old, new, glyph_name):
    verified = check_other_glyphs(old, new, glyph_name)
    solid = f"eng{old.getGlyphID(glyph_name)}.solid"
    before,after = (path_for(f.getGlyphSet(),solid) for f in (old,new))
    if abs(pathops.op(before,after,OP.DIFFERENCE).area) > .001:
        raise ValueError("Ink was removed from nefron")
    widths = {label: [measure_right_wall(p,y) for p in (before,after)]
              for label,y in (("upperAtY120",120),("lowerAtYMinus37",-37))}
    if any(b <= a for a,b in widths.values()):
        raise ValueError("Both right-hand bowls must gain weight")
    return {"otherVisibleGlyphsWithIdenticalOutlinesMetricsAndPaint":verified,
            "rightWallWidthInFontUnits04To05":widths,
            "nefronInkAreaIncreasePercent":round((after.area/before.area-1)*100,2)}


def glyph_sheet(directory, face, chart, marks, trial=5):
    width,height = 2680,3470
    margin=85
    sheet=Image.new("L",(width,height),255)
    draw=ImageDraw.Draw(sheet)
    heading=label_font(64,True)
    section=label_font(39,True)
    label=label_font(26)
    small=label_font(23)
    draw.text((margin,42),"Thimfora",font=heading,fill=22)
    draw.text((width-margin,88),f"{trial:02}   Charcoal Etching",font=label,fill=64,anchor="rm")
    draw.line((margin,153,width-margin,153),fill=173,width=2)
    for i, row in enumerate(chart["letters"]):
        x=margin+(i%6+.5)*(width-2*margin)/6
        y=337+(i//6)*321
        stamp(sheet,face,chr(row[1])+chr(row[2]),360,x,y)
        draw.text((x,y+116),row[3],font=label,fill=42,anchor="mm")
    draw.line((margin,2770,width-margin,2770),fill=173,width=2)
    draw.text((margin,2800),"Unta",font=section,fill=22)
    for i,(value,scalar,name) in enumerate(chart["numerals"]):
        x=margin+(i+.5)*(width-2*margin)/12
        stamp(sheet,face,chr(scalar),280,x,2968)
        draw.text((x,3010),f"{value}  {name}",font=small,fill=42,anchor="mm")
    draw.line((margin,3076,width-margin,3076),fill=173,width=2)
    draw.text((margin,3104),"Punctuation",font=section,fill=22)
    for i, scalar in enumerate(marks):
        x=margin+(i+.5)*(width-2*margin)/len(marks)
        stamp(sheet,face,chr(scalar),290,x,3326)
        draw.text((x,3380),f"U+{scalar:04X}",font=small,fill=42,anchor="mm")
    filename=f"Thimfora Engraved {trial:02} - Glyph Review.png"
    sheet.save(directory/filename,dpi=(300,300))
    return filename


def nefron_proof(directory, face, old_face, chart, marks):
    row=next(row for row in chart["letters"] if row[3]=="nefron")
    scalar=row[2]
    oldfile=trial_directory(4)/(family_name(4)+".ttf")
    old,new=TTFont(oldfile),TTFont(directory/(family_name(5)+".ttf"))
    glyph=old.getBestCmap()[scalar]
    result=check_revision(old,new,glyph)
    sheet=Image.new("L",(1530,750),255)
    draw=ImageDraw.Draw(sheet)
    draw.text((68,33),"Lowercase nefron",font=label_font(55,True),fill=22)
    draw.line((68,122,1462,122),fill=174,width=2)
    centers=(270,765,1260)
    for x,label in zip(centers,("04","05","Added ink")):
        draw.text((x,159),label,font=label_font(30),fill=56,anchor="mm")
    size,baseline=1310,488
    for x,f in zip(centers,(old_face,face)):
        stamp(sheet,f,chr(scalar),size,x,baseline)
    solid=f"eng{new.getGlyphID(glyph)}.solid"
    stamps=[]
    for f,t in ((old_face,old),(face,new)):
        f.ft.set_pixel_sizes(0,size)
        stamps.append(f.glyph(t.getGlyphID(solid),False))
    a,b=stamps
    if (a[0].size,a[1:]) != (b[0].size,b[1:]):
        raise ValueError("Nefron origin or outer bounds changed")
    original,adjusted=[np.asarray(s[0].getchannel("A"),dtype=float)/255 for s in (a,b)]
    overlay=Image.fromarray(np.uint8(np.rint(np.clip(255-65*original-242*np.maximum(0,adjusted-original),0,255))))
    sheet.paste(overlay,(round(centers[2]-overlay.width/2),baseline-b[2]))
    name="Lowercase nefron - 04 and 05.png"
    sheet.save(directory/name,dpi=(200,200))
    result.update(comparison=name,specimen=glyph_sheet(directory,face,chart,marks))
    return result


def outer_nefron_proof(directory, faces, chart, marks):
    scalar = next(row[2] for row in chart["letters"] if row[3] == "nefron")
    paths = [trial_directory(i) / (family_name(i) + ".ttf") for i in (4, 5)]
    paths.append(directory / (family_name(6) + ".ttf"))
    fonts = [TTFont(path) for path in paths]
    name = fonts[0].getBestCmap()[scalar]
    solid = f"eng{fonts[0].getGlyphID(name)}.solid"
    outlines = [f["glyf"][solid] for f in fonts]
    old, last, current = [g.coordinates for g in outlines]
    if not (current[:37] == last[:37] and current[37:61] == old[37:61]):
        raise ValueError("Lower bowl or original upper inner curve changed")
    if any(g.flags != outlines[0].flags or g.endPtsOfContours != outlines[0].endPtsOfContours for g in outlines):
        raise ValueError("Nefron contour topology changed")

    # A quadratic's signed curvature numerator has constant sign along the
    # entire segment. Check each curve from crown to waist as well as the
    # incoming/outgoing tangent at the explicit rightmost on-curve point.
    start = current[60]
    turns = []
    for group in (current[61:66], [*current[66:], current[0]]):
        for control, end in decomposeQuadraticSegment(group):
            dx, dy = control[0]-start[0], control[1]-start[1]
            ex, ey = end[0]-control[0], end[1]-control[1]
            turns.append(dx*ey-dy*ex)
            start = end
    if max(turns) >= 0 or not (current[64][0] == current[65][0] == current[66][0]
                                and current[64][1] > current[65][1] > current[66][1]):
        raise ValueError("Upper outer shoulder has a flat, reversal or kink")

    solids = [path_for(f.getGlyphSet(), solid) for f in fonts]
    widths = [measure_right_wall(p, 120) for p in solids]
    if widths[2] <= widths[0] or abs(widths[2]-widths[1]) > 1:
        raise ValueError("Thickness across the crown shoulder missed the 05 target")
    spacing = check_nefron_spacing(scalar, fonts[1:], faces[1:], solids[1:])
    sheet = Image.new("L", (1440,686), 255)
    draw = ImageDraw.Draw(sheet)
    draw.text((61,30), "Lowercase nefron", font=label_font(50,True), fill=22)
    draw.line((61,112,1379,112), fill=174, width=2)
    for center, trial, face in zip((250,720,1190), (4,5,6), faces):
        draw.text((center,151),f"{trial:02}",font=label_font(30),fill=42,anchor="mm")
        stamp(sheet,face,chr(scalar),1280,center,464)
    comparison = "Lowercase nefron - 04 05 and 06.png"
    sheet.save(directory/comparison,dpi=(200,200))
    return dict(comparison=comparison, specimen=glyph_sheet(directory,faces[2],chart,marks,6),
                otherVisibleGlyphsWithIdenticalOutlinesMetricsAndPaint=check_other_glyphs(fonts[1],fonts[2],name,False),
                upperInnerControlPointsMatch04=True, lowerBowlControlPointsMatch05=True,
                upperOuterQuadraticsStrictlyConvex=len(turns), upperWidthAtY120For04To06=widths,
                nefronSpacing=spacing)


def check_nefron_spacing(scalar, fonts, faces, solids):
    changed, errors = 0, []
    for cp, name in fonts[0].getBestCmap().items():
        if name not in fonts[0]["COLR"].ColorLayers:
            continue
        offsets, gaps = [], []
        for font, face, left in zip(fonts, faces, solids):
            a, b = face.shape(chr(scalar) + chr(cp))
            origin = a[2] + b[4] - a[4]
            offsets.append(origin)
            right = path_for(font.getGlyphSet(), f"eng{b[0]}.solid")
            contact = first_contact(left, right)
            gaps.append(None if contact is None else origin-contact)
        changed += offsets[0] != offsets[1]
        if gaps == [None,None]:
            continue
        if None in gaps or abs(gaps[0]-gaps[1]) > .51:
            raise ValueError(f"Spacing discrepancy after nefron before {cp:04X}: {gaps}")
        errors.append(abs(gaps[0]-gaps[1]))
    return {"adjustedPairs":changed,"measurablePairs":len(errors),"maximumClearanceDifferenceFrom05":round(max(errors),3)}


class CurveSamples(BasePen):
    """Sample either cubic or quadratic curves at most .04 font units apart."""
    def __init__(self):
        super().__init__(None)
        self.points = []

    def _moveTo(self, p):
        self.first = p
        self.points.append(np.array([p]))

    def sample(self, *controls):
        polygon = np.array([self._getCurrentPoint(), *controls])
        speed_limit = len(controls)*np.max(np.linalg.norm(np.diff(polygon,axis=0),axis=1))
        t = np.linspace(0,1,max(2,int(np.ceil(speed_limit/.04))+1))[:,None,None]
        xy = polygon[None,:,:]
        for _ in controls:
            xy = (1-t)*xy[:,:-1]+t*xy[:,1:]
        self.points.append(xy[:,0])

    _curveToOne = _qCurveToOne = _lineTo = sample

    def _closePath(self):
        self.sample(self.first)


def contour_deviation(trial, font, solid):
    from scipy.spatial import cKDTree
    source, compiled = CurveSamples(), CurveSamples()
    author_outline(trial).replay(source)
    font.getGlyphSet()[solid].draw(compiled)
    a,b = np.vstack(source.points),np.vstack(compiled.points)
    bound = max(cKDTree(b).query(a)[0].max(),cKDTree(a).query(b)[0].max())+.02
    if bound >= 1:
        raise ValueError(f"Exported TrueType contour deviates by {bound:.3f} font units")
    return round(float(bound),4)


def author_comparison(directory, faces):
    fonts = [TTFont(trial_directory(i)/(family_name(i)+".ttf")) for i in (5,6)]
    fonts.append(TTFont(directory/(family_name(7)+".ttf")))
    solid = f"eng{fonts[-1].getGlyphID('n')}.solid"
    bound = contour_deviation(7, fonts[-1], solid)
    comparison = "Lowercase nefron - 06 and 07.png"
    sheet = Image.new("L",(1080,680),255)
    draw = ImageDraw.Draw(sheet)
    draw.text((52,27),"Lowercase nefron",font=label_font(49,True),fill=22)
    draw.line((52,106,1028,106),fill=178,width=2)
    for origin,label,face in zip((91,613),("06","07 · Your outline"),faces[1:]):
        draw.text((origin+174,148),label,font=label_font(29),fill=45,anchor="mm")
        face.ft.set_pixel_sizes(0,1250)
        ink,left,top = face.glyph(fonts[-1].getGlyphID("n"),True)
        sheet.paste(ink.convert("L"),(origin+left,460-top),ink.getchannel("A"))
    sheet.save(directory/comparison,dpi=(200,200))
    pair_fonts = [fonts[0],fonts[-1]]
    solids = [path_for(f.getGlyphSet(),solid) for f in pair_fonts]
    return dict(comparison=comparison,authorSvg="Lowercase nefron - author master.svg",
                cubicMasterAnchors=18,maximumTrueTypeContourDeviationBound=round(float(bound),4),
                otherVisibleGlyphsWithIdenticalOutlinesMetricsAndPaint=check_other_glyphs(fonts[1],fonts[-1],"n",False),
                nefronSpacing=check_nefron_spacing(110,pair_fonts,[faces[0],faces[-1]],solids))


def glyph_revision_comparison(directory, previous, current, trial):
    letter, cp, _, _ = AUTHOR_MASTERS[trial]
    old = TTFont(trial_directory(trial-1)/(family_name(trial-1)+".ttf"))
    new = TTFont(directory/(family_name(trial)+".ttf"))
    name = new.getBestCmap()[cp]
    solid = f"eng{new.getGlyphID(name)}.solid"
    outline = new["glyf"][solid]
    anchors = []
    for operation, _ in author_outline(trial).value:
        if operation == "moveTo":
            anchors.append(0)
        elif operation == "curveTo":
            anchors[-1] += 1
    if outline.numberOfContours != len(anchors):
        raise ValueError(f"Incorrect contour count for {letter}")
    sheet = Image.new("L",(1020,550),255)
    draw = ImageDraw.Draw(sheet)
    draw.text((45,25),f"Lowercase {letter}",font=label_font(46,True),fill=22)
    draw.line((45,100,975,100),fill=178,width=2)
    for center,label,face in zip((260,760),(f"{trial-1:02}",f"{trial:02} · Your outline"),(previous,current)):
        draw.text((center,142),label,font=label_font(28),fill=45,anchor="mm")
        stamp(sheet,face,chr(cp),1550,center,515)
    filename = f"Lowercase {letter} - {trial-1:02} and {trial:02}.png"
    sheet.save(directory/filename,dpi=(200,200))
    return dict(comparison=filename,authorSvg=f"Lowercase {letter} - author master.svg",
                cubicMasterAnchors=anchors,maximumTrueTypeContourDeviationBound=contour_deviation(trial,new,solid),
                otherVisibleGlyphsWithIdenticalOutlinesMetricsAndPaint=check_other_glyphs(old,new,name))
