"""Generate the flat weather icons used next to the temperature.

Each icon is drawn at 4x size with Pillow and scaled down for smooth edges.
Output: resources/drawables/weather/<name>.png

Run: python tools/make_icons.py [size]
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 40
SS = 4  # supersampling factor
OUT = Path(__file__).resolve().parent.parent / "resources" / "drawables" / "weather"

SUN = (255, 196, 30)
MOON = (238, 226, 180)
CLOUD = (236, 236, 236)
CLOUD_BACK = (140, 140, 140)
RAIN = (80, 165, 230)
SNOW = (236, 236, 236)
BOLT = (255, 196, 30)
FOG = (170, 170, 170)


def canvas():
    n = SIZE * SS
    return Image.new("RGBA", (n, n), (0, 0, 0, 0)), n


def finish(img, name):
    img = img.resize((SIZE, SIZE), Image.LANCZOS)
    # Trim to the visible shape so the face can center it exactly on the digits.
    img = img.crop(img.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox())
    OUT.mkdir(parents=True, exist_ok=True)
    img.save(OUT / f"{name}.png")


def circle(d, cx, cy, r, fill):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill)


def cloud(d, n, x, y, w, fill):
    """Cloud whose bounding box starts at (x, y), width w (all in 0..1 of n)."""
    x, y, w = x * n, y * n, w * n
    h = w * 0.62
    base = y + h
    r_small = h * 0.36
    circle(d, x + r_small, base - r_small, r_small, fill)
    circle(d, x + w - r_small * 1.05, base - r_small * 1.05, r_small * 1.05, fill)
    circle(d, x + w * 0.42, y + h * 0.48, h * 0.48, fill)
    circle(d, x + w * 0.66, y + h * 0.58, h * 0.36, fill)
    d.rectangle((x + r_small, base - r_small * 1.4, x + w - r_small, base), fill=fill)


def sun(d, n, cx, cy, r):
    cx, cy, r = cx * n, cy * n, r * n
    import math
    for i in range(8):
        a = i * math.pi / 4
        x1, y1 = cx + math.cos(a) * r * 1.35, cy + math.sin(a) * r * 1.35
        x2, y2 = cx + math.cos(a) * r * 1.8, cy + math.sin(a) * r * 1.8
        d.line((x1, y1, x2, y2), fill=SUN, width=int(r * 0.28))
    circle(d, cx, cy, r, SUN)


def moon(img, n, cx, cy, r):
    cx, cy, r = cx * n, cy * n, r * n
    mask = Image.new("L", img.size, 0)
    m = ImageDraw.Draw(mask)
    circle(m, cx, cy, r, 255)
    circle(m, cx + r * 0.55, cy - r * 0.35, r * 0.85, 0)
    img.paste(Image.new("RGBA", img.size, MOON + (255,)), (0, 0), mask)


def drops(d, n, color, xs, y, length=0.20):
    for x in xs:
        d.line((x * n, y * n, (x - 0.06) * n, (y + length) * n), fill=color, width=int(n * 0.09))


def flakes(d, n, xs, y):
    import math
    for i, x in enumerate(xs):
        cx, cy, r = x * n, (y + (0.08 if i % 2 else 0)) * n, n * 0.085
        for k in range(3):
            a = k * math.pi / 3 + math.pi / 2
            dx, dy = math.cos(a) * r, math.sin(a) * r
            d.line((cx - dx, cy - dy, cx + dx, cy + dy), fill=SNOW, width=int(n * 0.045))


def make_all():
    img, n = canvas(); d = ImageDraw.Draw(img)
    sun(d, n, 0.5, 0.5, 0.24); finish(img, "clear_day")

    img, n = canvas(); moon(img, n, 0.48, 0.52, 0.34); finish(img, "clear_night")

    img, n = canvas(); d = ImageDraw.Draw(img)
    sun(d, n, 0.36, 0.36, 0.17); cloud(d, n, 0.14, 0.40, 0.80, CLOUD); finish(img, "partly_day")

    img, n = canvas(); d = ImageDraw.Draw(img)
    moon(img, n, 0.36, 0.34, 0.22); d = ImageDraw.Draw(img)
    cloud(d, n, 0.14, 0.40, 0.80, CLOUD); finish(img, "partly_night")

    img, n = canvas(); d = ImageDraw.Draw(img)
    cloud(d, n, 0.30, 0.16, 0.66, CLOUD_BACK); cloud(d, n, 0.04, 0.36, 0.80, CLOUD); finish(img, "cloudy")

    img, n = canvas(); d = ImageDraw.Draw(img)
    cloud(d, n, 0.08, 0.10, 0.84, CLOUD); drops(d, n, RAIN, (0.34, 0.54, 0.74), 0.70); finish(img, "rain")

    img, n = canvas(); d = ImageDraw.Draw(img)
    cloud(d, n, 0.08, 0.10, 0.84, CLOUD); flakes(d, n, (0.28, 0.50, 0.72), 0.76); finish(img, "snow")

    img, n = canvas(); d = ImageDraw.Draw(img)
    cloud(d, n, 0.08, 0.06, 0.84, CLOUD)
    bolt = [(0.56, 0.52), (0.38, 0.76), (0.50, 0.76), (0.42, 0.98), (0.66, 0.68), (0.53, 0.68), (0.62, 0.52)]
    d.polygon([(x * n, y * n) for x, y in bolt], fill=BOLT); finish(img, "thunder")

    img, n = canvas(); d = ImageDraw.Draw(img)
    for i, (x0, x1) in enumerate([(0.12, 0.80), (0.22, 0.90), (0.10, 0.70), (0.26, 0.88)]):
        y = (0.26 + i * 0.16) * n
        d.rounded_rectangle((x0 * n, y, x1 * n, y + n * 0.08), radius=n * 0.04, fill=FOG)
    finish(img, "fog")


if __name__ == "__main__":
    make_all()
    print(f"Wrote {SIZE}px icons to {OUT}")
