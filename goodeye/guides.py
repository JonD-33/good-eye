"""Faint framing guides drawn over a photo: a golden spiral, rule-of-thirds lines, the leading lines found,
a symmetry line, a diagonal, the level horizon and the frame around the subject.

A guide is drawn only for a framing bonus the photo earned, so each guide shows why it got those points.
Every guide is a small dict: "name" is the bonus part as the card shows it (like "rule of thirds"), and the
rest is where to draw, in 0 to 1 of the photo's width and height. To add a guide, write a function that
draws it and put it in DRAW under its part's name."""
from __future__ import annotations
import hashlib
import math
import os
import tempfile
from PIL import Image, ImageDraw, ImageOps

PHI = (1 + 5 ** 0.5) / 2
LINE = (255, 255, 255, 175)      # faint white, so the photo still comes first
STYLE = 3                        # bump when the drawing changes, so old copies are drawn again
SHADE = (0, 0, 0, 80)            # a soft dark edge under each line, so it shows on bright skies too


def golden_spiral_points(box, eye, steps=11, per_arc=24):
    """The golden spiral as points, built from quarter arcs in nested golden rectangles that fill the box
    (stretched to the photo's shape), turned so it winds into the golden point named by eye."""
    x0, y0, x1, y1 = box
    rect = [x0, y0, x1, y1]
    landscape = (x1 - x0) >= (y1 - y0)
    order = ["left", "top", "right", "bottom"] if landscape else ["top", "right", "bottom", "left"]
    p = (x0, y1) if landscape else (x0, y0)
    pts = [p]
    for i in range(steps):
        side = order[i % 4]
        a0, b0, a1, b1 = rect
        w, h = a1 - a0, b1 - b0
        if side == "left":
            sq = (a0, b0, a0 + w / PHI, b1); rect = [sq[2], b0, a1, b1]; cut = ("x", sq[2])
        elif side == "right":
            sq = (a1 - w / PHI, b0, a1, b1); rect = [a0, b0, sq[0], b1]; cut = ("x", sq[0])
        elif side == "top":
            sq = (a0, b0, a1, b0 + h / PHI); rect = [a0, sq[3], a1, b1]; cut = ("y", sq[3])
        else:
            sq = (a0, b1 - h / PHI, a1, b1); rect = [a0, b0, a1, sq[1]]; cut = ("y", sq[1])
        corners = [(sq[0], sq[1]), (sq[2], sq[1]), (sq[2], sq[3]), (sq[0], sq[3])]
        near = min(corners, key=lambda c: (c[0] - p[0]) ** 2 + (c[1] - p[1]) ** 2)
        end = corners[(corners.index(near) + 2) % 4]
        others = [c for c in corners if c not in (near, end)]
        ax, v = cut
        centre = min(others, key=lambda c: abs((c[0] if ax == "x" else c[1]) - v))
        u = (near[0] - centre[0], near[1] - centre[1]); t = (end[0] - centre[0], end[1] - centre[1])
        for k in range(1, per_arc + 1):
            q = k / per_arc * math.pi / 2
            pts.append((centre[0] + u[0] * math.cos(q) + t[0] * math.sin(q),
                        centre[1] + u[1] * math.cos(q) + t[1] * math.sin(q)))
        p = end
    # turn it so it winds into the right golden point
    lx, ly = pts[-1]
    ex, ey = eye
    fx = ((lx - x0) / (x1 - x0) < 0.5) != (ex < 0.5)
    fy = ((ly - y0) / (y1 - y0) < 0.5) != (ey < 0.5)
    return [((x0 + x1 - x) if fx else x, (y0 + y1 - y) if fy else y) for x, y in pts]


def _line(d, pts, w, dash=False):
    pts = [(float(x), float(y)) for x, y in pts]
    if dash:
        out = []
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            n = max(1, int(math.hypot(bx - ax, by - ay) / (w * 6)))
            for i in range(0, n, 2):
                out.append([(ax + (bx - ax) * i / n, ay + (by - ay) * i / n),
                            (ax + (bx - ax) * (i + 1) / n, ay + (by - ay) * (i + 1) / n)])
        for seg in out:
            d.line(seg, fill=SHADE, width=w + max(2, w // 2))
        for seg in out:
            d.line(seg, fill=LINE, width=w)
        return
    d.line(pts, fill=SHADE, width=w + max(2, w // 2), joint="curve")
    d.line(pts, fill=LINE, width=w, joint="curve")


def _ring(d, x, y, r, w):
    d.ellipse([x - r, y - r, x + r, y + r], outline=SHADE, width=w + max(2, w // 2))
    d.ellipse([x - r, y - r, x + r, y + r], outline=LINE, width=w)


def draw_spiral(d, W, H, g, w):
    pts = golden_spiral_points((0, 0, W, H), g.get("eye", (1 / PHI, 1 / PHI)))
    _line(d, pts, w)


def draw_thirds(d, W, H, g, w):
    for f in (1 / 3, 2 / 3):
        _line(d, [(W * f, 0), (W * f, H)], w)
        _line(d, [(0, H * f), (W, H * f)], w)
    x, y = g.get("dot", (1 / 3, 1 / 3))
    _ring(d, x * W, y * H, max(w * 4, min(W, H) * 0.025), w)


def draw_center(d, W, H, g, w):
    """A small cross and ring on the middle of the photo, for a subject placed right in the centre."""
    r = min(W, H) * 0.05
    _ring(d, W / 2, H / 2, r, w)
    _line(d, [(W / 2 - r * 2, H / 2), (W / 2 - r, H / 2)], w); _line(d, [(W / 2 + r, H / 2), (W / 2 + r * 2, H / 2)], w)
    _line(d, [(W / 2, H / 2 - r * 2), (W / 2, H / 2 - r)], w); _line(d, [(W / 2, H / 2 + r), (W / 2, H / 2 + r * 2)], w)


def draw_lines(d, W, H, g, w):
    vx, vy = g["vp"]
    for ex, ey in g.get("rays", []):
        _line(d, [(ex * W, ey * H), (vx * W, vy * H)], w)
    _ring(d, vx * W, vy * H, max(w * 3, min(W, H) * 0.018), w)


def draw_symmetry(d, W, H, g, w):
    x = g.get("x", 0.5) * W
    _line(d, [(x, 0), (x, H)], w, dash=True)


def draw_diagonal(d, W, H, g, w):
    for way in g.get("ways", ["/"]):
        _line(d, [(0, H), (W, 0)] if way == "/" else [(0, 0), (W, H)], w)


def draw_horizon(d, W, H, g, w):
    y0, y1 = g["y0"] * H, g["y1"] * H
    _line(d, [(0, y0), (W, y1)], w)
    t = max(w * 4, H * 0.02)                         # small level marks at each end
    _line(d, [(w * 2, y0 - t), (w * 2, y0 + t)], w)
    _line(d, [(W - w * 2, y1 - t), (W - w * 2, y1 + t)], w)


def draw_frame(d, W, H, g, w):
    x0, y0, x1, y1 = g["box"]
    x0, x1, y0, y1 = x0 * W, x1 * W, y0 * H, y1 * H
    arm = min(x1 - x0, y1 - y0) * 0.18                # corner brackets round the opening
    for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x1, y1, -1, -1), (x0, y1, 1, -1)):
        _line(d, [(cx + sx * arm, cy), (cx, cy), (cx, cy + sy * arm)], w)
    _line(d, [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], max(1, w // 2), dash=True)


DRAW = {
    "golden spiral": draw_spiral,
    "rule of thirds": draw_thirds,
    "balanced center": draw_center,
    "leading lines": draw_lines,
    "symmetry": draw_symmetry,
    "diagonal lines": draw_diagonal,
    "level horizon": draw_horizon,
    "natural frame": draw_frame,
}


def earned(guides, parts) -> list:
    """The guides whose bonus is on the card."""
    names = {n for _, n in (parts or [])}
    return [g for g in (guides or []) if g.get("name") in names and g.get("name") in DRAW]


def draw(im: Image.Image, guides) -> Image.Image:
    """A copy of the photo with its guides drawn on it, faintly."""
    im = im.convert("RGB")
    W, H = im.size
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w = max(3, int(round(min(W, H) / 70)))          # about 1 to 1.5 mm on a phone card
    for g in guides or []:
        fn = DRAW.get(g.get("name"))
        if fn:
            try:
                fn(d, W, H, g, w)
            except Exception:
                pass                                  # a guide that can't be drawn is left off, never an error
    return Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")


def guided_copy(path, guides, longest: int = 2048) -> str:
    """The photo at path with its guides drawn, saved in the app's temporary folder (never next to the
    user's photos). Returns path itself when there's nothing to draw."""
    if not guides:
        return str(path)
    path = str(path)
    key = hashlib.sha1(repr((path, os.path.getmtime(path) if os.path.exists(path) else 0,
                             sorted(map(repr, guides)), longest, STYLE)).encode()).hexdigest()[:20]
    folder = os.path.join(tempfile.gettempdir(), "goodeye_guides")
    os.makedirs(folder, exist_ok=True)
    out = os.path.join(folder, key + ".jpg")
    if not os.path.exists(out):
        try:
            with Image.open(path) as im:
                im = ImageOps.exif_transpose(im)
                im.thumbnail((longest, longest))
                draw(im, guides).save(out, quality=90)
        except Exception:
            return path
    return out
