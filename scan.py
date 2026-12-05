# this file reads a photo of the filled-in template and straightens it

import cv2
import numpy as np

import layout as L

PX_PER_MM = 10
INSET = 1.5                         # mm cut from each box edge, so the grey box lines are left out
BASE_Y = (L.BASELINE * L.CELL_H - L.LABEL) * PX_PER_MM     # the blue line's height inside a cut-out box, in pixels
CAP_Y = (L.CAPLINE * L.CELL_H - L.LABEL) * PX_PER_MM       # the dashed line's height inside a cut-out box

def load_photo(path):
    """Read a photo (JPG, PNG or iPhone HEIC), and stop with a clear message if it can't be read."""
    if path.lower().endswith((".heic", ".heif")):
        from PIL import Image
        from pillow_heif import register_heif_opener
        register_heif_opener()                              # teaches Pillow to open iPhone photos
        rgb = np.array(Image.open(path).convert("RGB"))
        return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)         # OpenCV wants Blue-Green-Red

    photo = cv2.imread(path)
    if photo is None:
        raise FileNotFoundError(f"Could not read {path}. Check the file name, and that it is a JPG, PNG or HEIC.")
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

    if np.linalg.norm(corners[1] - corners[0]) > np.linalg.norm(corners[3] - corners[0]):
        corners = np.roll(corners, 1, axis=0)               # photo taken sideways: the page is taller than wide

    size = (L.PAGE_W * PX_PER_MM, L.PAGE_H * PX_PER_MM)
    page = cv2.warpPerspective(gray, cv2.getPerspectiveTransform(corners, target), size)
    if is_upside_down(page):
        corners = np.roll(corners, 2, axis=0)               # turn it round by 180 degrees
        page = cv2.warpPerspective(gray, cv2.getPerspectiveTransform(corners, target), size)
    return page


def is_upside_down(page):
    """The instruction line is printed at the bottom. If the top margin is darker, the page is upside down."""
    def strip(top_mm):
        y, x0, x1 = (round(v * PX_PER_MM) for v in (top_mm, 30, 180))
        return page[y:y + 6 * PX_PER_MM, x0:x1].mean()      # average brightness of a 6 mm strip
    return strip(L.MARGIN + 2) < strip(L.PAGE_H - L.MARGIN - 8)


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
        long_line = cv2.getStructuringElement(cv2.MORPH_RECT, (w * 7 // 10, 1))
        guides = cv2.morphologyEx(ink, cv2.MORPH_OPEN, long_line)   # only long, thin horizontal lines survive this
        ink = cv2.subtract(ink, guides)                     # remove them: they are printed guide lines, not writing

        n, labels, stats, _ = cv2.connectedComponentsWithStats(ink)

        for j in range(1, n):                               # blob 0 is the background
            left, top, width, height, area = stats[j]
            middle = top + height / 2
            near_guide = min(abs(middle - BASE_Y), abs(middle - CAP_Y)) < 15
            flat = height <= 6 and width >= 2 * height      # thin and wide: a piece of printed line
            if area < 15 or (flat and near_guide):          # specks of dust, or leftovers of a guide line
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