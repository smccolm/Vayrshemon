"""Compute inward relief from the registered masters and cut vector tone plates."""
import ctypes

import cv2
import freetype as ft
import numpy as np
from fontTools.pens.ttGlyphPen import TTGlyphPen


SAMPLES = 2  # samples per design unit for the interior lighting field only
TONES = (21, 24, 27, 30, 34, 38, 42, 47, 52, 58, 64, 71, 78, 85, 93,
         101, 109, 118, 127, 136, 146, 156, 166, 176, 186, 196, 206, 216, 226)


def coverage(face, gid):
    face.load_glyph(gid, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_RENDER)
    slot = face.glyph
    b = slot.bitmap
    raw = ctypes.string_at(b._FT_Bitmap.buffer, b.rows*b.pitch)
    pixels = np.frombuffer(raw, dtype=np.uint8).reshape(b.rows, b.pitch)
    return pixels[:, :b.width], slot.bitmap_left, slot.bitmap_top


def inside_distance(mask):
    return cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, cv2.DIST_MASK_PRECISE)/SAMPLES


def smooth(values, radius):
    return cv2.GaussianBlur(values, (0, 0), radius*SAMPLES)


class Relief:
    def __init__(self, full_path, facet_path, em):
        self.full = ft.Face(full_path if hasattr(full_path, "read") else str(full_path))
        self.facet = ft.Face(str(facet_path))
        for face in (self.full, self.facet):
            face.set_pixel_sizes(0, em*SAMPLES)

    def masks(self, gid):
        full, left, top = coverage(self.full, gid)
        piece, px, py = coverage(self.facet, gid)
        pad = 24*SAMPLES
        canvas = np.pad(full, pad)
        local = np.zeros_like(canvas)
        x, y = px-left+pad, top-py+pad
        local[y:y+piece.shape[0], x:x+piece.shape[1]] = piece
        return canvas, local, left-pad, top+pad

    def lighting(self, gid):
        canvas, local, left, top = self.masks(gid)
        distance = inside_distance(canvas > 127)
        facet_distance = inside_distance(local > 127)
        # Broad shoulders lead into a narrow crest at the native internal
        # facets. A softened normal field rounds joins and terminal points.
        depth = smooth(distance, 2.35)
        gy, gx = np.gradient(depth)
        facing = np.clip(SAMPLES * (.84*gx + .54*gy), -1, 1)
        exposure = np.maximum(0, facing)
        across = np.exp(-((depth-12.2)/11.3)**2)
        crest = np.exp(-((depth-10.4)/2.6)**2)
        height = 32 + 14*facing + exposure**1.1 * (19 + 66*across + 74*crest)
        # Reflected light across the upper lip remains visible on downward
        # triangular marks as well as the horizontal shoulders of letters.
        overhead = np.clip(SAMPLES*gy, 0, 1)
        height += 59 * overhead**3 * np.exp(-((depth-10)/4.7)**2) * (1-.62*exposure)
        # The artist's central facets carry a shallow secondary reflection.
        facet = smooth(facet_distance, 1.8)
        fy, fx = np.gradient(facet)
        facet_facing = np.clip(SAMPLES*(.84*fx + .54*fy), -1, 1)
        height += 13*facet_facing + 5*np.tanh(facet/5)
        border = np.clip((distance-2.1)/4.1, 0, 1)
        border = border*border*(3-2*border)
        values = 18 + (height-18)*border
        values[distance <= 2.1] = 18
        return values, left, top

    def gunmetal(self, gid, single_ink=False):
        canvas, local, left, top = self.masks(gid)
        edge = inside_distance(canvas > 127)
        depth = smooth(edge, 1.15)
        # Intersecting inward bevel planes produce a crest at the local
        # stroke midline. Flat planes have zero response to this subtraction.
        # Smoothing before locating the crest suppresses raster-edge spurs.
        crease = (depth - smooth(edge, 3.7)) / 2.04
        axes = (crease > .38) & (edge > 2.8)
        # Measure the distance back to that band, independent of the width
        # of the enclosing stroke. A soft coordinate inside the band keeps
        # the apex sharp without splitting it into two parallel highlights.
        to_axis = inside_distance(~axes) + 2.15
        to_axis[axes] = 2.15*np.clip((1-crease[axes])/.62, 0, 1)
        to_axis = smooth(to_axis, .72)
        radius = np.maximum(edge + to_axis, 1)
        across = np.clip(edge/radius, 0, 1)
        crown_width = np.clip(1.6 + .07*radius, 2.35, 4.05)
        crown = np.exp(-(to_axis/crown_width)**2)
        shoulder = np.exp(-(to_axis/(crown_width*2.8))**2)
        gy, gx = np.gradient(smooth(edge, 2.1))
        facing = np.clip((.82*gx+.57*gy)*SAMPLES, -1, 1)
        exposed = np.maximum(facing, 0)
        if single_ink:
            # Lay out the paper cuts first. The axis is the same roof profile
            # as 02. Leave a dark separation between the apex and the graver
            # cuts so the apex survives reduction to the printed title size.
            ridge = (to_axis < crown_width*(.88+.08*exposed)) & (edge > 3.1)
            cheek = (edge > 3.4) & (to_axis > 1.45*crown_width)
            reflection = (across > .40) & (across < .76) & (facing > -.62)
            fine = cheek & ((facing > -.08) | reflection)
            bright = fine & (facing > .52) & (across > .22)
            # Use the same black-ink design for the neutral halftone finish.
            # Most of the face sits near the black point; only the modeled
            # arris approaches paper white. No channel-specific lighting.
            face = 16 + 4*(1+facing) + 21*exposed**.8 + 7*across
            face += 10*exposed*np.exp(-((across-.55)/.26)**2)
            tonal = face + (6+10*exposed)*shoulder
            tonal -= 9*np.maximum(-facing,0)*np.exp(-((to_axis/crown_width-1.45)/.65)**2)
            tonal *= .68
            tonal += ((224+9*facing)-tonal)*crown
            lip = np.clip((edge-2.1)/4.4,0,1)
            tonal = 11 + (tonal-11)*lip*lip*(3-2*lip)
            return (ridge, fine, bright), tonal, left, top
        # A dark steel lip, two distinct cut faces, and a burnished arris.
        # Face width is relative to local stroke weight; the bright apex
        # stays in a narrow optical range from a small mark to a broad stem.
        face = 27 + 8*(facing+1) + 52*exposed**.8 + 19*across
        face += 26*exposed*np.exp(-((across-.57)/.24)**2)
        facet = smooth(inside_distance(local > 127), 1.1)
        fy, fx = np.gradient(facet)
        face += 6*np.clip(SAMPLES*(.82*fx+.57*fy), -1, 1)
        values = face + (13+16*exposed)*shoulder
        # The tight dark return on the reverse face makes the ridge read as
        # a change of plane, even when reduced to the printed title size.
        reverse = np.maximum(-facing, 0)
        values -= 23*reverse*np.exp(-((to_axis/crown_width-1.45)/.65)**2)
        polish = 213 + 13*facing
        values += (polish-values)*crown
        lip = np.clip((edge-2.1)/4.8, 0, 1)
        lip *= lip*(3-2*lip)
        values = 18 + (values-18)*lip
        # In a single ink, paper carries the apex. Shorter bright-face
        # cuts terminate before it so the central incision stays continuous.
        yy, xx = np.ogrid[:edge.shape[0], :edge.shape[1]]
        phase = ((xx*.49 + yy)/SAMPLES) % 7.8
        cut = ((to_axis < crown_width*.94) |
               ((exposed > .18) & (across > .22) & (phase < 1.65)))
        cut &= edge > 3.7
        return values, cut, left, top

    @staticmethod
    def plate(values, left, top, threshold, paper_cut=False):
        binary = (values >= threshold).astype(np.uint8)
        curves, _ = cv2.findContours(binary, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        pen = TTGlyphPen(None)
        for i, curve in enumerate(curves):
            if cv2.contourArea(curve) < 2*SAMPLES*SAMPLES:
                continue
            # The outer master is stored verbatim elsewhere. These polygons
            # describe only illumination, to sub-unit fitting tolerance.
            fit = cv2.approxPolyDP(curve, .56*SAMPLES, True)[:, 0, :]
            pts = [(round((left+int(x)+.5)/SAMPLES), round((top-int(y)-.5)/SAMPLES)) for x,y in fit]
            pts = [p for j,p in enumerate(pts) if p != pts[j-1]]
            if len(set(pts)) < 3:
                continue
            # OpenCV returns outer contours counterclockwise after flipping
            # from image coordinates to typographic coordinates.
            if not paper_cut:
                pts.reverse()
            pen.moveTo(pts[0])
            for p in pts[1:]:
                pen.lineTo(p)
            pen.closePath()
        return pen.glyph()
