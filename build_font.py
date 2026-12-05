# build_font.py: photo in, installable .ttf font out
import sys
import os

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen

import scan
import trace
import numpy as np

ASCENT, DESCENT = 950, 450         
CAP_HEIGHT = 700                    # how tall capital letters should be, in font units


def find_scale(cells):
    """Font units per pixel, chosen so that the median capital letter is CAP_HEIGHT units tall."""
    heights = []
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        if ch in cells:
            rows = np.where(cells[ch].any(axis=1))[0]          # rows that contain ink
            heights.append(trace.BASELINE_PX - rows.min())     # from the blue line up to the top of the letter
    return CAP_HEIGHT / np.median(heights)


def build_font(cells, family):
    names = {ch: f"uni{ord(ch):04X}" for ch in cells}       # every character needs a glyph name, e.g. uni0041 for A
    order = [".notdef", "space"] + list(names.values())
    scale = find_scale(cells)

    glyphs, widths = {}, {}
    glyphs[".notdef"], widths[".notdef"] = TTGlyphPen(None).glyph(), 500
    glyphs["space"], widths["space"] = TTGlyphPen(None).glyph(), 320

    for ch, ink in cells.items():
        tt_pen = TTGlyphPen(None)
        width = trace.draw_glyph(ink, Cu2QuPen(tt_pen, max_err=1.0, reverse_direction=True), scale)
        glyphs[names[ch]], widths[names[ch]] = tt_pen.glyph(), width

    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({ord(" "): "space", **{ord(ch): name for ch, name in names.items()}})
    fb.setupGlyf(glyphs)

    glyf = fb.font["glyf"]
    metrics = {}
    for name in order:
        g = glyf[name]
        g.recalcBounds(glyf)
        metrics[name] = (widths[name], getattr(g, "xMin", 0))
    fb.setupHorizontalMetrics(metrics)

    fb.setupHorizontalHeader(ascent=ASCENT, descent=-DESCENT)
    ps_name = family.replace(" ", "") + "-Regular"
    fb.setupNameTable({
        "familyName": family,
        "styleName": "Regular",
        "uniqueFontIdentifier": ps_name + "-1.0",
        "fullName": family + " Regular",
        "psName": ps_name,
        "version": "Version 1.0",
    })
    fb.setupOS2(sTypoAscender=ASCENT, sTypoDescender=-DESCENT, usWinAscent=ASCENT, usWinDescent=DESCENT,
                fsSelection=0x40, achVendID="NONE")
    fb.setupPost()
    return fb.font


if __name__ == "__main__":
    photo_path = sys.argv[1] if len(sys.argv) > 1 else "sheet.jpeg"
    family = sys.argv[2] if len(sys.argv) > 2 else "My Handwriting"

    page = scan.straighten(scan.load_photo(photo_path))
    cells = scan.cut_cells(page)
    font = build_font(cells, family)

    os.makedirs("output", exist_ok=True)                    # make the folder if it isn't there yet
    filename = os.path.join("output", family.replace(" ", "") + ".ttf")
    font.save(filename)
    print(f"Saved {filename} with {len(cells)} characters")