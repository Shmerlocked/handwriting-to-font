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

#Making the grid: one box per characterm with guidelines and a small label
for i, ch in enumerate(L.CHARS):
    row, col = divmod(i, L.COLS)
    left = L.GRID_X + col * L.CELL_W
    top = L.GRID_Y + row * L.CELL_H

    c.setLineWidth(0.5)
    c.setStrokeColorRGB(0.70, 0.70, 0.70) #Grey box
    c.rect(left * mm, y(top + L.CELL_H), L.CELL_W *mm , L.CELL_H * mm)

    c.setStrokeColorRGB(0.55 , 0.75 , 1.00) # Light blue guidelines
    base = top + L.BASELINE * L.CELL_H
    cap = top + L.CAPLINE * L.CELL_H
    c.line((left + 2) * mm, y(base), (left + L.CELL_W - 2) * mm, y(base))
    c.setDash(2, 2)
    c.line((left + 2) * mm, y(cap), (left + L.CELL_W - 2) * mm, y(cap))
    c.setDash() # reset to solid lines

    c.setFillColorRGB(0.55, 0.75, 1.00) # blue labels in the top left corner
    c.setFont("Helvetica", 8)
    c.drawString((left + 1.5) * mm, y(top + 3.5), ch)

c.setFillColorRGB(0, 0, 0)
c.setFont("Helvetica", 9)
c.drawCentredString(L.PAGE_W / 2 * mm, y(L.PAGE_H - L.MARGIN - 4), "Use a black pen, Write each character sitting on the blue line.")

c.save()
print("template.pdf written")