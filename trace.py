# trace.py: turns a pixel image of one character into smooth outlines for the font
import numpy as np
import potrace

import layout as L
import scan

UNITS_PER_MM = 64                   
SCALE = UNITS_PER_MM / scan.PX_PER_MM                       # font units per pixel
BASELINE_PX = (L.BASELINE * L.CELL_H - L.LABEL) * scan.PX_PER_MM   # where the blue line is inside a cut-out box
SIDE = 50                           # empty space left and right of each character, in font units


def draw_glyph(ink, pen):
    """Trace the ink and draw it with a font pen. Returns the character's width in font units."""
    cols = np.where(ink.any(axis=0))[0]                     # columns that contain ink
    left, right = cols.min(), cols.max() + 1

    def point(p):
        x = (p.x - left) * SCALE + SIDE                    
        y = (BASELINE_PX - p.y) * SCALE                     
        return round(x), round(y)

    path = potrace.Bitmap(ink == 0).trace(turdsize=10, alphamax=1.0, opttolerance=0.3)
    for curve in path:
        pen.moveTo(point(curve.start_point))
        for seg in curve.segments:
            if seg.is_corner:
                pen.lineTo(point(seg.c))
                pen.lineTo(point(seg.end_point))
            else:
                pen.curveTo(point(seg.c1), point(seg.c2), point(seg.end_point))
        pen.closePath()

    return round((right - left) * SCALE + 2 * SIDE)