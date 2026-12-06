#!/usr/bin/env python3
"""Build the Mode I drawing input from the team's engineering drawing.

Extracts ONLY the isometric view of CAD/STEPPE_drawing.pdf (vector clip,
rendered at 300 dpi) and writes a second copy with the functional-surface
labels of the common task brief (FS1-FS4, U1, NF1). No dimensions, STL data,
CAD feature tables or baseline results are added.

The leader-line target points were placed by the assistant by eye on the
300-dpi crop. They are PROPOSED and must be checked at gate G1 together with
functional_surfaces.json before the Mode I session.

Usage: python AI/scripts/prepare_mode_I_drawing.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import project as pj  # noqa: E402

PDF = os.path.join(pj.REPO, "CAD", "STEPPE_drawing.pdf")
OUT = os.path.join(pj.PROMPTS_DIR, "Mode_I", "drawing_input")
CLIP_PT = (140, 330, 265, 452)   # isometric view region on the A-size sheet (points)
DPI = 300
# label -> (target x, y in crop pixels, side of the margin, text)
LABELS = [
    ("FS1", (250, 236), "left", "FS1  stem outer cylinder"),
    ("FS3", (180, 242), "left", "FS3  cross hole"),
    ("FS4", (149, 307), "left", "FS4  axial hole (stem end)"),
    ("FS2", (332, 235), "right", "FS2  shoulder face at stem root"),
    ("U1", (369, 258), "right", "U1   39 mm boss cylinder"),
    ("NF1", (456, 226), "right", "NF1  flange rear face (hidden, far side)"),
]


def main():
    import pymupdf
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(OUT, exist_ok=True)
    doc = pymupdf.open(PDF)
    page = doc[0]
    clip = pymupdf.Rect(*CLIP_PT)
    if page.get_text(clip=clip).strip():
        raise SystemExit("clip region contains text - check that only the isometric view is extracted")
    plain = os.path.join(OUT, "STEPPE_isometric.png")
    page.get_pixmap(dpi=DPI, clip=clip).save(plain)
    im = Image.open(plain).convert("RGB")
    W, H = im.size
    ml, mr, mt, mb = 330, 470, 70, 40
    canvas = Image.new("RGB", (W + ml + mr, H + mt + mb), "white")
    canvas.paste(im, (ml, mt))
    d = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 22)
        small = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 18)
    except OSError:
        font = small = ImageFont.load_default()
    d.text((20, 18), "APSD-STEPPE - isometric view from CAD/STEPPE_drawing.pdf (not to scale)", fill="black", font=font)
    ys = {"left": 150, "right": 120}
    for lab, (x, y), side, text in LABELS:
        tx = 20 if side == "left" else ml + W + 20
        ty = ys[side]
        ys[side] += 70
        px, py = x + ml, y + mt
        anchor_x = (tx + d.textlength(text, font=font) + 8) if side == "left" else tx - 8
        dashed = lab == "NF1"
        if dashed:
            n = 14
            for k in range(n):
                if k % 2 == 0:
                    x0 = anchor_x + (px - anchor_x) * k / n
                    y0 = ty + 12 + (py - ty - 12) * k / n
                    x1 = anchor_x + (px - anchor_x) * (k + 1) / n
                    y1 = ty + 12 + (py - ty - 12) * (k + 1) / n
                    d.line([(x0, y0), (x1, y1)], fill=(200, 40, 40), width=3)
        else:
            d.line([(anchor_x, ty + 12), (px, py)], fill=(200, 40, 40), width=3)
        d.ellipse([px - 6, py - 6, px + 6, py + 6], fill=(200, 40, 40))
        d.text((tx, ty), text, fill="black", font=font)
    d.text((20, H + mt + 8), "Labels: functional-surface IDs defined in common_task_brief.md", fill=(90, 90, 90),
           font=small)
    labelled = os.path.join(OUT, "STEPPE_isometric_labelled.png")
    canvas.save(labelled)
    print("wrote", pj.rel(plain), "and", pj.rel(labelled))


if __name__ == "__main__":
    main()
