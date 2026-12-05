# Handwriting to font

Turns a photo of your handwriting into a font that you can install and use in Word.

![Sample of a font made with this tool](docs/sample.png)

## How to use it

1. Print `template.pdf` at actual size (100%, not "fit to page").
2. Write one character in each box with a black fineliner, sitting on the blue line.
3. Take a photo of the sheet with all four black corner squares visible.
4. Build the font:
   ```
   python build_font.py sheet.jpg "My Handwriting"
   ```
5. Open the `output` folder, double-click `MyHandwriting.ttf` and click **Install**. The font now appears in Word.


The font covers A–Z, a–z, 0–9 and `. , ! ? ' -` (68 characters).

## Setup

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## How it works

| Step | File | What happens |
|---|---|---|
| Template | `template.py` | Draws the sheet: one box per character, guide lines and four corner markers. All measurements come from `layout.py`. |
| Straighten | `scan.py` | Finds the corner markers and corrects the perspective, so a tilted photo becomes a flat page. Also handles sideways and upside-down photos. |
| Extract | `scan.py` | Cuts out each box and keeps only the ink, using each box's own paper brightness, so shadows do not matter. Removes the printed guide lines. |
| Trace | `trace.py` | Turns the pixels of each letter into smooth outlines (Bézier curves). |
| Build | `build_font.py` | Scales the letters so capitals are a standard height and saves a TrueType font. |

Works with JPG, PNG and iPhone HEIC photos.

## Built with

Python, OpenCV, NumPy, ReportLab, potracer and fontTools.

## Next steps

- A web app where anyone can upload a photo and download their font.
- More symbols (€ % & @) and letter-pair spacing.