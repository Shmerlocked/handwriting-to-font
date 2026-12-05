#drawing the printable template sheet as a PDF

from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

import layout as L

def y(top_mm):
    """Turn a distance from the top of the page into reportlab's y, which counts from the bottom."""
    return (L.PAGE_H - top_mm) * mm

c = canvas.Canvas("template.pdf", pagesize=(L.PAGE_W * mm, L.PAGE_H * mm))

#four black squares in the corners of the page, to help the scanner find the page
for left in (L.MARGIN, L.PAGE_W - L.MARGIN - L.MARKER):
    for top in (L.MARGIN, L.PAGE_H - L.MARGIN - L.MARKER):
        c.rect(left * mm, y(top + L.MARKER), L.MARKER * mm, L.MARKER * mm, fill=1)

c.save()
print("template.pdf written")