# this file reads a photo of the filled-in template and straightens it

import cv2
import numpy as np

import layout as L

PX_PER_MM = 10
INSET = 1.5                         # mm cut from each box edge, so the grey box lines are left out

def load_photo(path):
    """Read a photo, and stop with a clear message if it can't be read."""
    photo = cv2.imread(path)
    if photo is None:
        raise FileNotFoundError(f"Could not read {path}. Check the file name, and that it is a JPG or PNG.")
    return photo


def find_markers(gray):
    """Find the four black corner squares. Return their centers: top-left, top-right, bottom-right, bottom-left."""
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    block = (gray.shape[1] // 6) | 1                        # neighbourhood size: a sixth of the photo width, odd
    dark = cv2.adaptiveThreshold(blur, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, block, 15)
    contours, _ = cv2.findContours(dark, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)

    squares = []
    for cnt in contours:
        x,y,w,h = cv2.boundingRect(cnt)
        if w * h < 0.0003 * gray.size:
            continue
        if not 0.7 < w / h < 1.4:
            continue
        filled = cv2.countNonZero(dark[y: y+h, x:x + w]) / (w * h)
        if filled < 0.8:
            continue
        squares.append((w * h, x + w / 2, y + h / 2))

    if len(squares) < 4:
        raise ValueError(f"Found only {len(squares)} squares, not 4. retake the photo and make sure the corners are visible and not cut off.")
    squares.sort(reverse=True)
    pts = np.array([(cx, cy) for _, cx, cy in squares[:4]], dtype= "float32")

    total = pts.sum(axis=1)
    diff = pts[:, 1] - pts[:, 0]
    return np.array([pts[total.argmin()], pts[diff.argmin()], pts[total.argmax()], pts[diff.argmax()]], dtype= "float32")

def straighten(photo):
    """Turn a tilted photo into a flat, top-down view of the page, 10 pixels per millimetre."""
    gray = cv2.cvtColor(photo, cv2.COLOR_BGR2GRAY)
    corners = find_markers(gray)

    near = L.MARGIN + L.MARKER / 2                           # marker centres on the real page, in mm
    right = L.PAGE_W - near
    bottom = L.PAGE_H - near
    target = np.array([(near, near), (right, near), (right, bottom), (near, bottom)], dtype="float32") * PX_PER_MM

    matrix = cv2.getPerspectiveTransform(corners, target)
    size = (L.PAGE_W * PX_PER_MM, L.PAGE_H * PX_PER_MM)
    return cv2.warpPerspective(gray, matrix, size)


def cut_cells(page):
    """Cut every box out of the straightened page and keep only the ink. Returns {character: ink image}."""
    cells = {}
    for i, ch in enumerate(L.CHARS):
        row, col = divmod(i, L.COLS)
        x = round((L.GRID_X + col * L.CELL_W + INSET) * PX_PER_MM)
        y = round((L.GRID_Y + row * L.CELL_H + L.LABEL) * PX_PER_MM)
        w = round((L.CELL_W - 2 * INSET) * PX_PER_MM)
        h = round((L.CELL_H - L.LABEL - INSET) * PX_PER_MM)
        box = page[y:y + h, x:x + w]

        paper = np.median(box)                              # this box's own paper brightness
        ink = (box < paper * 0.55).astype(np.uint8) * 255   # ink is much darker than the paper around it

        n, labels, stats, _ = cv2.connectedComponentsWithStats(ink)
        for j in range(1, n):                               # blob 0 is the background
            if stats[j, cv2.CC_STAT_AREA] < 15:             # specks of dust or paper texture
                ink[labels == j] = 0

        if cv2.countNonZero(ink) < 30:
            print(f"Warning: box '{ch}' looks empty")
            continue
        cells[ch] = ink
    return cells


def preview(cells):
    """One image with every cut-out character, black on white, laid out like the sheet."""
    h, w = next(iter(cells.values())).shape
    empty = np.zeros((h, w), np.uint8)
    rows = []
    for r in range(L.ROWS):
        row = [cells.get(ch, empty) for ch in L.CHARS[r * L.COLS:(r + 1) * L.COLS]]
        row += [empty] * (L.COLS - len(row))                # fill up the last, shorter row
        rows.append(np.hstack(row))
    return 255 - np.vstack(rows)

#running the file
if __name__ == "__main__":
    photo = load_photo("sheet.jpeg")
    page = straighten(photo)
    cv2.imwrite("straight.png", page)
    print("Saved straight.png")
    cells = cut_cells(page)
    print(f"Found ink in {len(cells)} of {len(L.CHARS)} boxes")
    cv2.imwrite("cells.png", preview(cells))
    print("Saved cells.png")