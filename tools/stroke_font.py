"""Stroke-based lettering in the spirit of 1980s CNC-engraved camera markings.

Each glyph is a centerline made only of straight lines and rounded corners,
drawn with one round "cutter" of constant width. That gives a single stroke
weight and round stroke ends, as a milling cutter would leave.

Only digits, lowercase letters and a few symbols are drawn: the face uses
lowercase text throughout.

Coordinates are centerline units: y runs 0 (top of a digit / ascender) to
H (baseline), and down to D for descenders. x runs from 0 to the glyph's
centerline width. A point may carry a third value, its corner radius.
"""
import math

from PIL import Image, ImageDraw

H = 100.0          # digit height and ascender, top to baseline
XH = 80.0          # x-height (lowercase letters are large, as engraved)
T = H - XH         # top of lowercase letters
XM = (T + H) / 2   # middle of lowercase letters
D = H + 28.0       # bottom of descenders
W = 60.0           # digit centerline width
M = 50.0           # digit middle bar
L = 58.0           # lowercase centerline width
R = 15.0           # default corner radius

DEFAULT_STROKE = 14.0  # cutter diameter in the same units
DEFAULT_GAP = 38.0     # advance added after each glyph (includes the stroke)


def S(*points):
    """An open stroke."""
    return ("open", points)


def O(*points):
    """A closed loop."""
    return ("closed", points)


def DOT(x, y):
    return ("open", ((x, y), (x, y + 0.01)))


GLYPHS = {
    # Digits, drawn from photos of engraved lens numerals.
    "0": (W, [O((0, 0), (W, 0), (W, H), (0, H))]),
    "1": (W * 0.6, [S((0, 8, 0), (W * 0.15, 0, 10), (W * 0.6, 0, 8), (W * 0.6, H))]),
    "2": (W, [S((0, 0), (W, 0), (W, M), (0, M), (0, H), (W, H))]),
    "3": (W, [S((0, 0), (W, 0), (W, H), (0, H)), S((W * 0.32, M), (W, M))]),
    "4": (W, [S((0, 0), (0, H * 0.66), (W, H * 0.66, 0)), S((W * 0.68, H * 0.42), (W * 0.68, H))]),
    "5": (W, [S((W, 0), (0, 0), (0, M), (W, M), (W, H), (0, H))]),
    "6": (W, [S((W * 0.75, 0), (0, 0), (0, H), (W, H), (W, M), (0, M))]),
    "7": (W, [S((0, 0), (W, 0, 4), (W * 0.2, H))]),
    "8": (W, [O((0, 0), (W, 0), (W, M), (0, M)), O((0, M), (W, M), (W, H), (0, H))]),
    "9": (W, [S((W, M), (0, M), (0, 0), (W, 0), (W, H * 0.60, 6), (W * 0.40, H))]),

    # Lowercase.
    "a": (L, [S((0, T), (L, T), (L, H)), S((L, XM), (0, XM), (0, H), (L, H))]),
    "b": (L, [S((0, 0), (0, H)), S((0, T), (L, T), (L, H), (0, H))]),
    "c": (L, [S((L, T), (0, T), (0, H), (L, H))]),
    "d": (L, [S((L, 0), (L, H)), S((L, T), (0, T), (0, H), (L, H))]),
    "e": (L, [S((0, XM), (L, XM), (L, T), (0, T), (0, H), (L, H))]),
    "f": (L * 0.8, [S((L * 0.8, 0), (L * 0.18, 0), (L * 0.18, H)), S((0, T), (L * 0.72, T))]),
    "g": (L, [S((L, H), (0, H), (0, T), (L, T), (L, D), (0, D))]),
    "h": (L, [S((0, 0), (0, H)), S((0, T), (L, T), (L, H))]),
    "i": (0, [S((0, T), (0, H)), DOT(0, 0)]),
    "j": (L * 0.45, [S((L * 0.45, T), (L * 0.45, D), (0, D)), DOT(L * 0.45, 0)]),
    "k": (L, [S((0, 0), (0, H)), S((0, XM), (L * 0.3, XM)), S((L, T), (L * 0.3, XM, 0), (L, H))]),
    "l": (0, [S((0, 0), (0, H))]),
    "m": (L * 1.4, [S((0, H), (0, T), (L * 1.4, T), (L * 1.4, H)), S((L * 0.7, T), (L * 0.7, H))]),
    "n": (L, [S((0, H), (0, T), (L, T), (L, H))]),
    "o": (L, [O((0, T), (L, T), (L, H), (0, H))]),
    "p": (L, [S((0, T), (0, D)), S((0, T), (L, T), (L, H), (0, H))]),
    "q": (L, [S((L, T), (L, D)), S((L, T), (0, T), (0, H), (L, H))]),
    "r": (L * 0.75, [S((0, H), (0, T), (L * 0.75, T))]),
    "s": (L, [S((L, T), (0, T), (0, XM), (L, XM), (L, H), (0, H))]),
    "t": (L * 0.8, [S((L * 0.18, 0), (L * 0.18, H), (L * 0.8, H)), S((0, T), (L * 0.75, T))]),
    "u": (L, [S((0, T), (0, H), (L, H)), S((L, T), (L, H))]),
    "v": (L, [S((0, T), (L * 0.42, H, 3), (L * 0.58, H, 3), (L, T))]),
    "w": (L * 1.4, [S((0, T), (L * 0.28, H, 3), (L * 0.42, H, 3), (L * 0.7, T + 20, 3),
                       (L * 0.98, H, 3), (L * 1.12, H, 3), (L * 1.4, T))]),
    "x": (L, [S((0, T), (L, H)), S((L, T), (0, H))]),
    "y": (L, [S((0, T), (L * 0.46, H)), S((L, T), (L * 0.25, D))]),
    "z": (L, [S((0, T), (L, T, 4), (0, H, 4), (L, H))]),

    # Symbols.
    ":": (0, [DOT(0, H * 0.32), DOT(0, H * 0.82)]),
    ".": (0, [DOT(0, H)]),
    "-": (W * 0.6, [S((0, M + 10), (W * 0.6, M + 10))]),
    " ": (L * 0.5, []),
}


def _fillet(points, closed):
    """Turn a polyline with optional per-corner radii into a dense path."""
    pts = [(p[0], p[1], p[2] if len(p) > 2 else R) for p in points]
    if closed:
        pts = pts + pts[:2]
    out = [] if closed else [(pts[0][0], pts[0][1])]
    for i in range(1, len(pts) - 1):
        ax, ay, _ = pts[i - 1]
        px, py, r = pts[i]
        bx, by, _ = pts[i + 1]
        ux, uy, vx, vy = ax - px, ay - py, bx - px, by - py
        lu, lv = math.hypot(ux, uy), math.hypot(vx, vy)
        if lu < 1e-6 or lv < 1e-6:
            out.append((px, py))
            continue
        ux, uy, vx, vy = ux / lu, uy / lu, vx / lv, vy / lv
        theta = math.acos(max(-1.0, min(1.0, ux * vx + uy * vy)))
        if r <= 0 or theta > math.pi - 1e-3:
            out.append((px, py))
            continue
        t = min(r / math.tan(theta / 2), lu / 2, lv / 2)
        r = t * math.tan(theta / 2)
        t1 = (px + ux * t, py + uy * t)
        t2 = (px + vx * t, py + vy * t)
        bxs, bys = ux + vx, uy + vy
        bl = math.hypot(bxs, bys)
        dist = r / math.sin(theta / 2)
        cx, cy = px + bxs / bl * dist, py + bys / bl * dist
        a1 = math.atan2(t1[1] - cy, t1[0] - cx)
        a2 = math.atan2(t2[1] - cy, t2[0] - cx)
        da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
        steps = max(4, int(abs(da) * r))
        for k in range(steps + 1):
            a = a1 + da * k / steps
            out.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    out.append((pts[-1][0], pts[-1][1]) if not closed else out[0])
    return out


def glyph_bitmap(ch, digit_px, stroke=DEFAULT_STROKE, ss=4):
    """Draw one glyph. Returns (L-mode image, x of the centerline origin,
    y of the digit top) with the image cropped to [top of ascender - pen/2,
    bottom of descender + pen/2] vertically and the stroke's own extent
    horizontally."""
    adv, strokes = GLYPHS[ch]
    scale = digit_px / (H + stroke) * ss
    pen = stroke * scale
    pad = pen / 2 + ss
    wpx = int(adv * scale + 2 * pad) + 1
    hpx = int(D * scale + 2 * pad) + 1
    img = Image.new("L", (wpx, hpx), 0)
    d = ImageDraw.Draw(img)
    for kind, pts in strokes:
        path = _fillet(pts, kind == "closed")
        xy = [(pad + x * scale, pad + y * scale) for x, y in path]
        for (x1, y1), (x2, y2) in zip(xy, xy[1:]):
            n = max(1, int(math.hypot(x2 - x1, y2 - y1) / (pen * 0.12)))
            for k in range(n + 1):
                x = x1 + (x2 - x1) * k / n
                y = y1 + (y2 - y1) * k / n
                d.ellipse((x - pen / 2, y - pen / 2, x + pen / 2, y + pen / 2), fill=255)
    # Box averaging gives clean antialiasing without the ringing of Lanczos,
    # whose near-solid values (e.g. 254) show as dark lines inside strokes
    # on the watch. Snap almost-solid and almost-empty pixels as well.
    small = img.resize((max(1, round(wpx / ss)), max(1, round(hpx / ss))), Image.BOX)
    small = small.point(lambda v: 255 if v >= 248 else (0 if v <= 6 else v))
    return small, (adv * scale) / ss, pad / ss


def render(text, digit_px, stroke=DEFAULT_STROKE, gap=DEFAULT_GAP, color=255):
    """Render a line of text; digits are digit_px tall including the stroke."""
    unit = digit_px / (H + stroke)
    parts = [glyph_bitmap(c, digit_px, stroke) for c in text]
    width = int(sum((GLYPHS[c][0] + gap) * unit for c in text) + stroke * unit + 4)
    height = max(p[0].height for p in parts)
    out = Image.new("L", (width, height), 0)
    x = 0.0
    for c, (img, _, _) in zip(text, parts):
        out.paste(255, (int(round(x)), 0), img) if color == 255 else None
        x += (GLYPHS[c][0] + gap) * unit
    return out
