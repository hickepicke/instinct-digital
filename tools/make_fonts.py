"""Build the Connect IQ bitmap fonts (BMFont .fnt + .png) from our own
stroke lettering in tools/stroke_font.py.

Run from the project root:  python tools/make_fonts.py
Needs Pillow (pip install pillow). Output goes to resources/fonts/.
The lettering has digits, lowercase letters and ": . -" only, so all text
on the face is lowercase.
"""
import math
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stroke_font as sf  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "resources", "fonts")

DIGITS = "0123456789"
LOWER = "abcdefghijklmnopqrstuvwxyz"

# (output name, digit height in pixels, characters)
FONTS = [
    ("time", 72, DIGITS + ":"),
    ("medium", 30, DIGITS + LOWER + ":.- "),
    ("small", 20, DIGITS + LOWER + ":.- "),
]

PAD = 2


def build(name, digit_px, chars):
    unit = digit_px / (sf.H + sf.DEFAULT_STROKE)
    pen = sf.DEFAULT_STROKE * unit

    glyphs = []  # (char, cropped image or None, xoffset, yoffset in frame, xadvance)
    frame_h = baseline = None
    for c in chars:
        img, _, pad = sf.glyph_bitmap(c, digit_px)
        frame_h, baseline = img.height, pad + sf.H * unit
        adv = round((sf.GLYPHS[c][0] + sf.DEFAULT_GAP) * unit)
        box = img.getbbox()
        if box is None:
            glyphs.append((c, None, 0, 0, adv))
        else:
            glyphs.append((c, img.crop(box), box[0], box[1], adv))

    # Center the digits on the line, so TEXT_JUSTIFY_VCENTER puts the middle
    # of a number where the face asks for it: add as much room above the
    # digits as descenders take below them.
    digit_bottom = baseline + pen / 2
    top_extra = round(frame_h - digit_bottom - (baseline - sf.H * unit - pen / 2))
    line_h = frame_h + top_extra
    base = round(baseline + top_extra)

    # Simple row packing into an atlas.
    max_w = 512 if digit_px > 50 else 256
    x = y = row_h = 0
    placed = []
    for g in glyphs:
        gw, gh = g[1].size if g[1] else (0, 0)
        if x + gw + PAD > max_w:
            x, y, row_h = 0, y + row_h + PAD, 0
        placed.append((g, x, y))
        x += gw + PAD
        row_h = max(row_h, gh)
    atlas_h = 1 << math.ceil(math.log2(y + row_h + PAD))
    atlas = Image.new("RGBA", (max_w, atlas_h), (255, 255, 255, 0))
    for (c, img, *_), gx, gy in placed:
        if img:
            white = Image.new("RGBA", img.size, (255, 255, 255, 255))
            white.putalpha(img)
            atlas.paste(white, (gx, gy))

    png = f"{name}.png"
    atlas.save(os.path.join(OUT_DIR, png))
    lines = [
        f'info face="InstinctStroke" size={line_h} bold=0 italic=0 charset="" unicode=1 stretchH=100 smooth=1 aa=1 padding=0,0,0,0 spacing={PAD},{PAD}',
        f"common lineHeight={line_h} base={base} scaleW={max_w} scaleH={atlas_h} pages=1 packed=0",
        f'page id=0 file="{png}"',
        f"chars count={len(placed)}",
    ]
    for (c, img, xo, yo, adv), gx, gy in placed:
        gw, gh = img.size if img else (0, 0)
        lines.append(f"char id={ord(c)} x={gx} y={gy} width={gw} height={gh} "
                     f"xoffset={xo} yoffset={yo + top_extra} xadvance={adv} page=0 chnl=15")
    with open(os.path.join(OUT_DIR, f"{name}.fnt"), "w", encoding="ascii") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"{name}: digits {digit_px}px, line {line_h}px, {len(placed)} glyphs, atlas {max_w}x{atlas_h}")


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    for spec in FONTS:
        build(*spec)
