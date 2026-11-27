"""Convert the F5.6 OTF font into Connect IQ bitmap fonts (BMFont .fnt + .png).

Run from the project root:  python tools/make_fonts.py
Needs Pillow (pip install pillow). Output goes to resources/fonts/.
F5.6 has no '%', '°' or å/ä/ö, so the watch face avoids them.
"""
import math
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_FILE = os.path.join(ROOT, "third_party", "f5.6", "F5.6-Regular.otf")
OUT_DIR = os.path.join(ROOT, "resources", "fonts")

LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
DIGITS = "0123456789"

# (output name, target height of the digit '0' in pixels, characters)
FONTS = [
    ("time", 72, DIGITS + ":"),  # F5.6 is wide: "00:00" is ~310px at this size
    ("medium", 30, DIGITS + LETTERS + ":.- "),
    ("small", 20, DIGITS + LETTERS + ":.- "),
]

PAD = 2


def font_for_digit_height(target):
    size = target
    for _ in range(20):
        font = ImageFont.truetype(FONT_FILE, size)
        top, bottom = font.getbbox("0", anchor="ls")[1], font.getbbox("0", anchor="ls")[3]
        height = bottom - top
        if abs(height - target) <= 0:
            break
        size = max(4, round(size * target / height))
    return ImageFont.truetype(FONT_FILE, size), size


def build(name, target, chars):
    font, size = font_for_digit_height(target)
    ascent, descent = font.getmetrics()
    zero_top = font.getbbox("0", anchor="ls")[1]  # negative: cap top above baseline
    digit_h = font.getbbox("0", anchor="ls")[3] - zero_top

    glyphs = []  # (char, image L, xoffset, yoffset, xadvance)
    for c in chars:
        if c == " ":
            glyphs.append((c, None, 0, 0, round(font.getlength(" ") or digit_h * 0.3)))
        else:
            l, t, r, b = font.getbbox(c, anchor="ls")
            img = Image.new("L", (r - l, b - t), 0)
            ImageDraw.Draw(img).text((-l, -t), c, font=font, fill=255, anchor="ls")
            glyphs.append((c, img, l, ascent + t, round(font.getlength(c))))

    # Simple row packing into an atlas.
    max_w = 512 if target > 50 else 256
    x = y = row_h = 0
    placed = []
    for g in glyphs:
        img = g[1]
        gw, gh = (img.size if img else (0, 0))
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
        f'info face="F5.6" size={size} bold=0 italic=0 charset="" unicode=1 stretchH=100 smooth=1 aa=1 padding=0,0,0,0 spacing={PAD},{PAD}',
        f"common lineHeight={ascent + descent} base={ascent} scaleW={max_w} scaleH={atlas_h} pages=1 packed=0",
        f'page id=0 file="{png}"',
        f"chars count={len(placed)}",
    ]
    for (c, img, xo, yo, adv), gx, gy in placed:
        gw, gh = (img.size if img else (0, 0))
        lines.append(f"char id={ord(c)} x={gx} y={gy} width={gw} height={gh} "
                     f"xoffset={xo} yoffset={yo} xadvance={adv} page=0 chnl=15")
    with open(os.path.join(OUT_DIR, f"{name}.fnt"), "w", encoding="ascii") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"{name}: size {size}px, digit height {digit_h}px, {len(placed)} glyphs, atlas {max_w}x{atlas_h}")


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    for spec in FONTS:
        build(*spec)
