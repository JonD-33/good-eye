"""Draws the example pictures for the Learn tab: one plain picture and one with its guide, for each topic.
Every picture is drawn here, so the app ships no one else's photos.  Run: python tools/make_learn_assets.py"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from goodeye import guides  # noqa: E402
from goodeye.metrics import PHI  # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), "assets", "learn")
W, H = 720, 540


def sky(d, top, bottom, y1=H):
    for y in range(y1):
        t = y / max(1, y1 - 1)
        d.line((0, y, W, y), fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))


def golden():
    im = Image.open(os.path.join(HERE, "screen_photos", "beach.jpg")).convert("RGB").resize((W, H))
    return im, [{"name": "golden spiral", "eye": (1 - 1 / PHI, 1 / PHI)}]


def thirds():
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    sky(d, (90, 160, 225), (200, 225, 245), int(H * 2 / 3))
    for y in range(int(H * 2 / 3), H):
        t = (y - H * 2 / 3) / (H / 3)
        d.line((0, y, W, y), fill=(int(110 - 40 * t), int(170 - 50 * t), int(80 - 30 * t)))
    for cx, cy, r in ((120, 90, 34), (170, 80, 44), (220, 95, 30), (520, 140, 28), (560, 130, 36)):
        d.ellipse((cx - r, cy - r * 0.6, cx + r, cy + r * 0.6), fill=(245, 248, 252))
    bx, by, r = W * 2 / 3, H / 3, 52                      # a hot air balloon on the top right crossing
    for i, col in enumerate([(230, 70, 60), (250, 200, 60), (230, 70, 60), (60, 150, 220), (230, 70, 60)]):
        d.pieslice((bx - r, by - r * 1.15, bx + r, by + r * 1.15), 180 + i * 36, 180 + (i + 1) * 36, fill=col)
    d.chord((bx - r, by - r * 1.15, bx + r, by + r * 1.15), 0, 180, fill=(230, 70, 60))
    d.polygon([(bx - r * 0.9, by + 30), (bx + r * 0.9, by + 30), (bx + 14, by + 78), (bx - 14, by + 78)], fill=(230, 70, 60))
    d.line((bx - 14, by + 78, bx - 10, by + 92), fill=(70, 50, 40), width=2)
    d.line((bx + 14, by + 78, bx + 10, by + 92), fill=(70, 50, 40), width=2)
    d.rectangle((bx - 12, by + 92, bx + 12, by + 110), fill=(140, 95, 55))
    return im, [{"name": "rule of thirds", "dot": (2 / 3, 1 / 3)}]


def leading():
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    vy = int(H * 0.38); vx = W // 2
    sky(d, (120, 175, 235), (215, 230, 245), vy)
    for y in range(vy, H):
        t = (y - vy) / (H - vy)
        d.line((0, y, W, y), fill=(int(150 - 60 * t), int(185 - 50 * t), int(90 - 40 * t)))
    d.polygon([(vx - 3, vy), (vx + 3, vy), (W * 0.82, H), (W * 0.18, H)], fill=(70, 72, 78))
    for i in range(14):                                   # the dashed middle line, shorter as it goes away
        a = (i / 14) ** 2; b = ((i + 0.55) / 14) ** 2
        y0, y1 = vy + (H - vy) * a, vy + (H - vy) * b
        d.polygon([(vx - 1 - 6 * a, y0), (vx + 1 + 6 * a, y0), (vx + 1 + 6 * b, y1), (vx - 1 - 6 * b, y1)], fill=(245, 215, 70))
    for i in range(1, 9):                                 # fence posts on both sides
        a = (i / 9) ** 1.6; y = vy + (H - vy) * a; hh = 6 + 60 * a
        for side in (-1, 1):
            x = vx + side * (W * 0.42) * a + side * 20 * a
            d.rectangle((x - 2 - 3 * a, y - hh, x + 2 + 3 * a, y), fill=(110, 80, 55))
    d.polygon([(0, vy), (120, vy - 40), (250, vy - 10), (360, vy - 55), (470, vy - 15), (600, vy - 45), (W, vy)], fill=(120, 140, 170))
    return im, [{"name": "leading lines", "vp": (0.5, vy / H), "rays": [(0.18, 1.0), (0.82, 1.0)]}]


def symmetry():
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    wy = int(H * 0.6)
    sky(d, (250, 175, 120), (255, 225, 170), wy)
    cx = W // 2
    def temple(dd, flip):
        def Y(y): return 2 * wy - y if flip else y
        col = (150, 60, 50) if not flip else (130, 70, 70)
        dd.rectangle((cx - 170, Y(wy - 20) if not flip else Y(wy), cx + 170, Y(wy) if not flip else Y(wy - 20)), fill=(90, 60, 50))
        for x in (-140, -80, 80, 140):
            y0, y1 = sorted((Y(wy - 190), Y(wy - 20)))
            dd.rectangle((cx + x - 10, y0, cx + x + 10, y1), fill=col)
        y0, y1 = sorted((Y(wy - 215), Y(wy - 190)))
        dd.rectangle((cx - 200, y0, cx + 200, y1), fill=col)
        tip = Y(wy - 300); base = Y(wy - 215)
        dd.polygon([(cx - 230, base), (cx + 230, base), (cx + 120, Y(wy - 250)), (cx, tip), (cx - 120, Y(wy - 250))], fill=(60, 40, 45))
        y0, y1 = sorted((Y(wy - 160), Y(wy - 20)))
        dd.rectangle((cx - 40, y0, cx + 40, y1), fill=(40, 25, 30))
    temple(d, False)
    water = Image.new("RGB", (W, H)); wd = ImageDraw.Draw(water)
    for y in range(H):
        t = max(0, y - wy) / (H - wy)
        wd.line((0, y, W, y), fill=(int(220 - 80 * t), int(160 - 50 * t), int(130 - 20 * t)))
    temple(wd, True)
    water = water.filter(ImageFilter.GaussianBlur(2))
    im.paste(water.crop((0, wy, W, H)), (0, wy))
    d = ImageDraw.Draw(im)
    rnd = random.Random(3)
    for _ in range(60):
        y = rnd.randint(wy + 4, H - 4); x = rnd.randint(0, W)
        d.line((x, y, x + rnd.randint(20, 60), y), fill=(250, 220, 190), width=1)
    return im, [{"name": "symmetry", "x": 0.5}]


def diagonal():
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    sky(d, (40, 60, 120), (150, 120, 190))
    n = 9                                                 # a staircase climbing from bottom left to top right
    for i in range(n):
        x0 = W * i / n; y0 = H - H * (i + 1) / n
        d.rectangle((x0, y0, W, y0 + H / n), fill=(200 - i * 6, 190 - i * 6, 175 - i * 6))
        d.rectangle((x0, y0, W, y0 + 8), fill=(235, 230, 220))
    d.line([(0, H), (W, 0)], fill=(80, 70, 70), width=3)
    px, py = W * 0.55, H * 0.45                           # someone walking up
    d.ellipse((px - 12, py - 82, px + 12, py - 58), fill=(240, 200, 170))
    d.rectangle((px - 14, py - 58, px + 14, py - 18), fill=(220, 60, 70))
    d.line((px - 6, py - 18, px - 16, py + 4), fill=(40, 40, 60), width=8)
    d.line((px + 6, py - 18, px + 14, py), fill=(40, 40, 60), width=8)
    return im, [{"name": "diagonal lines", "ways": ["/"]}]


def horizon():
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    hy = int(H * 0.55)
    sky(d, (60, 110, 190), (250, 190, 140), hy)
    for y in range(hy, H):
        t = (y - hy) / (H - hy)
        d.line((0, y, W, y), fill=(int(40 + 20 * t), int(80 + 30 * t), int(130 + 30 * t)))
    d.ellipse((W * 0.3 - 40, hy - 40, W * 0.3 + 40, hy + 40), fill=(255, 215, 150))
    d.rectangle((0, hy, W, H), fill=None)
    im.paste(Image.new("RGB", (W, H - hy), (40, 85, 135)), (0, hy), Image.linear_gradient("L").resize((W, H - hy)).point(lambda v: 255 - v // 3))
    d = ImageDraw.Draw(im)
    bx, by = W * 0.7, hy + 50                             # a sailboat on the sea
    d.polygon([(bx - 50, by), (bx + 50, by), (bx + 34, by + 16), (bx - 34, by + 16)], fill=(250, 250, 250))
    d.line((bx, by, bx, by - 110), fill=(60, 50, 40), width=3)
    d.polygon([(bx + 3, by - 105), (bx + 3, by - 8), (bx + 60, by - 8)], fill=(245, 245, 240))
    d.polygon([(bx - 3, by - 90), (bx - 3, by - 8), (bx - 42, by - 8)], fill=(235, 235, 230))
    for i in range(30):
        y = hy + 6 + i * 7; x = (i * 97) % W
        d.line((x, y, x + 40, y), fill=(90, 140, 190), width=2)
    return im, [{"name": "level horizon", "y0": hy / H, "y1": hy / H}]


def frame():
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    box = (0.27, 0.16, 0.73, 0.92)
    x0, y0, x1, y1 = box[0] * W, box[1] * H, box[2] * W, box[3] * H
    sky(d, (110, 175, 235), (220, 235, 250))           # the bright view through the arch
    d.polygon([(0, H * 0.62), (W * 0.35, H * 0.42), (W * 0.5, H * 0.52), (W * 0.7, H * 0.38), (W, H * 0.6), (W, H), (0, H)], fill=(100, 150, 90))
    d.polygon([(W * 0.45, H * 0.62), (W * 0.6, H * 0.5), (W * 0.75, H * 0.62)], fill=(240, 245, 250))
    wall = Image.new("RGB", (W, H), (70, 55, 50)); wd = ImageDraw.Draw(wall)
    rnd = random.Random(5)
    for row in range(0, H, 36):                           # stone wall, dark
        off = 0 if (row // 36) % 2 else 30
        for x in range(-off, W, 60):
            g = rnd.randint(-12, 12)
            wd.rectangle((x + 2, row + 2, x + 58, row + 34), fill=(78 + g, 62 + g, 56 + g))
    mask = Image.new("L", (W, H), 255); md = ImageDraw.Draw(mask)
    r = (x1 - x0) / 2
    md.rectangle((x0, y0 + r, x1, y1), fill=0); md.ellipse((x0, y0, x1, y0 + 2 * r), fill=0)
    im.paste(wall, (0, 0), mask)
    return im, [{"name": "natural frame", "box": box}]


def fill():
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    sky(d, (40, 90, 40), (20, 60, 30))
    cx, cy = W / 2, H / 2
    for i in range(16):                                   # a sunflower that fills the picture
        a = i * math.pi / 8
        px, py = cx + math.cos(a) * 170, cy + math.sin(a) * 170
        d.ellipse((px - 75, py - 75, px + 75, py + 75), fill=(250, 190 + (i % 3) * 15, 40))
    d.ellipse((cx - 140, cy - 140, cx + 140, cy + 140), fill=(110, 65, 30))
    rnd = random.Random(9)
    for _ in range(500):
        r = rnd.random() ** 0.5 * 130; a = rnd.random() * 2 * math.pi
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(70, 40, 20) if rnd.random() < 0.6 else (150, 95, 45))
    return im, [{"name": "natural frame", "box": (0.04, 0.05, 0.96, 0.95)}]


TOPICS = {"golden-spiral": golden, "rule-of-thirds": thirds, "leading-lines": leading, "symmetry": symmetry,
          "diagonals": diagonal, "level-horizon": horizon, "frame-in-a-frame": frame, "fill-the-frame": fill}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for key, make in TOPICS.items():
        im, gl = make()
        im.save(os.path.join(OUT, key + ".jpg"), quality=85, optimize=True)
        guides.draw(im, gl).save(os.path.join(OUT, key + "-guide.jpg"), quality=85, optimize=True)
    print(sorted(os.listdir(OUT)))
