# build_font.py: photo in, installable .ttf font out
import sys

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen

import scan
import trace

ASCENT, DESCENT = 950, 450         


def build_font(cells, family):
    names = {ch: f"uni{ord(ch):04X}" for ch in cells}       # every character needs a glyph name, e.g. uni0041 for A
    order = [".notdef", "space"] + list(names.values())

    glyphs, widths = {}, {}
    glyphs[".notdef"], widths[".notdef"] = TTGlyphPen(None).glyph(), 500
    glyphs["space"], widths["space"] = TTGlyphPen(None).glyph(), 320

    for ch, ink in cells.items():
        tt_pen = TTGlyphPen(None)
        width = trace.draw_glyph(ink, Cu2QuPen(tt_pen, max_err=1.0, reverse_direction=True))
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
    fb.setupNameTable({"familyName": family, "styleName": "Regular"})
    fb.setupOS2(sTypoAscender=ASCENT, sTypoDescender=-DESCENT, usWinAscent=ASCENT, usWinDescent=DESCENT)
    fb.setupPost()
    return fb.font


if __name__ == "__main__":
    photo_path = sys.argv[1] if len(sys.argv) > 1 else "sheet.jpeg"
    family = sys.argv[2] if len(sys.argv) > 2 else "My Handwriting"

    page = scan.straighten(scan.load_photo(photo_path))
    cells = scan.cut_cells(page)
    font = build_font(cells, family)

    filename = family.replace(" ", "") + ".ttf"
    font.save(filename)
    print(f"Saved {filename} with {len(cells)} characters")