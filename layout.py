# this file is about the measurements of the template sheet. shared by both template.py andd scan.py
# all sizes are in millemeters, measured from the top left corner of the page

CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,!?'-"

PAGE_W, PAGE_H = 210, 297 
MARGIN = 12
MARKER = 10

COLS, ROWS = 8, 9
GRID_X = MARGIN
GRID_Y = MARGIN + MARKER + 4

CELL_W = (PAGE_W - 2 * GRID_X) / COLS
CELL_H = (PAGE_H - 2 * GRID_Y) / ROWS

BASELINE = 0.70

CAPLINE = 0.30
LABEL = 4.5