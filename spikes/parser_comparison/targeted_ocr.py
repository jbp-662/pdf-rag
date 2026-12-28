"""Spike: recover vector-drawn words by OCR-ing only the regions drawn as shapes.

    uv run --group spike python spikes/parser_comparison/targeted_ocr.py

Some pages of the credit-risk printout draw bold words (the defined terms) as vector curves,
not text.
Full-page OCR recovers them but also re-reads correct text and breaks it ("LFI" -> "LFl").
Idea: keep the text layer, find clusters of curves, OCR just those small boxes.
"""

import logging
import sys

import numpy as np
import pdfplumber
from rapidocr import RapidOCR

logging.disable(logging.WARNING)

PATH = "data/raw/documents/cbuae-credit-risk-c3-2024.pdf"
GAP = 6  # points: curves closer than this horizontally belong to the same word group


def curve_boxes(page) -> list[tuple[float, float, float, float]]:
    """Group glyph-sized curves into horizontal runs; return (x0, top, x1, bottom) per run."""
    glyphs = sorted(
        # thin strokes (l, i, |) are often stored as rectangles, not curves
        (c for c in page.curves + page.rects if c["height"] < 20 and c["width"] < 20),
        key=lambda c: c["top"],
    )
    # 1. Lines: a glyph joins the current line if it overlaps it vertically. Tall letters (B, k)
    #    and short ones (a, e) start at different heights, so comparing "top" alone splits words.
    lines: list[list[dict]] = []
    line_bottom = -1.0
    for c in glyphs:
        if lines and c["top"] < line_bottom - 2:
            lines[-1].append(c)
            line_bottom = max(line_bottom, c["bottom"])
        else:
            lines.append([c])
            line_bottom = c["bottom"]
    # 2. Within a line, left to right: glyphs closer than GAP belong to the same run.
    boxes: list[list[float]] = []
    for line in lines:
        start = len(boxes)
        for c in sorted(line, key=lambda c: c["x0"]):
            if len(boxes) > start and c["x0"] - boxes[-1][2] < GAP:
                b = boxes[-1]
                b[1], b[2], b[3] = min(b[1], c["top"]), max(b[2], c["x1"]), max(b[3], c["bottom"])
            else:
                boxes.append([c["x0"], c["top"], c["x1"], c["bottom"]])
    return [tuple(b) for b in boxes if b[2] - b[0] > 8]  # drop specks (bullets, underlines)


def main(page_number: int = 2) -> None:
    engine = RapidOCR()
    with pdfplumber.open(PATH) as pdf:
        page = pdf.pages[page_number - 1]
        for x0, top, x1, bottom in curve_boxes(page):
            pad = 2
            crop = page.crop((x0 - pad, top - pad, x1 + pad, bottom + pad))
            image = np.array(crop.to_image(resolution=300).original.convert("RGB"))
            result = engine(image)
            text = " ".join(result.txts) if result.txts else "(nothing)"
            print(f"y={top:6.1f}  {text}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2)
