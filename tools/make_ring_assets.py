"""Makes the pictures the card circle animates with, from the same drawing code as the approved ring animation
(anim-card-circle-6): the gleam that runs round the silver edge, the shine that sweeps across the front card,
and the four-point sparkles. Run once; the results are in assets/ring/."""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

OUT = Path(__file__).resolve().parents[1] / "assets" / "ring"
OUT.mkdir(parents=True, exist_ok=True)
W, H = 360, 540                      # a card, 2 by 3; the app stretches these to the card's size
GLEAM_FRAMES, SHINE_FRAMES = 24, 10


def sparkle(d, x, y, r, al, col=(255, 255, 255)):
    if r < 1 or al <= 0:
        return
    c = col + (int(al),)
    d.polygon([(x, y - r), (x + r * .18, y - r * .18), (x + r, y), (x + r * .18, y + r * .18),
               (x, y + r), (x - r * .18, y + r * .18), (x - r, y), (x - r * .18, y - r * .18)], fill=c)


def gleam(phase):
    """Two soft lights running round the edge, half a lap apart, each with a sparkle at its head."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(im)
    per = 2 * (W + H); bwp = max(2, int(9 * W / 320))
    for j in range(2):
        u = ((phase + j * 0.5) % 1) * per
        pts = []
        for q in np.linspace(u - per * 0.07, u, 14):
            q %= per
            if q < W: pts.append((q, bwp / 2))
            elif q < W + H: pts.append((W - bwp / 2, q - W))
            elif q < 2 * W + H: pts.append((W - (q - W - H), H - bwp / 2))
            else: pts.append((bwp / 2, H - (q - 2 * W - H)))
        for k in range(len(pts) - 1):
            gd.line([pts[k], pts[k + 1]], fill=(255, 255, 255, int(255 * k / len(pts))), width=bwp)
        sparkle(gd, pts[-1][0], pts[-1][1], bwp * 2.2, 255)
    return im.filter(ImageFilter.GaussianBlur(max(1, bwp / 4)))


def shine(p):
    """The bright band that sweeps across the front card once it lands."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(im)
    x0 = p * W
    sd.polygon([(x0, 0), (x0 + W * .18, 0), (x0 + W * .18 - H * .35, H), (x0 - H * .35, H)], fill=(255, 255, 255, 70))
    sd.polygon([(x0 + W * .22, 0), (x0 + W * .26, 0), (x0 + W * .26 - H * .35, H), (x0 + W * .22 - H * .35, H)],
               fill=(255, 255, 255, 90))
    return im.filter(ImageFilter.GaussianBlur(3))


def spark(col):
    """One four-point sparkle with a faint glow, drawn big so it stays sharp at any size."""
    s = 96; im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    sparkle(ImageDraw.Draw(im), s / 2, s / 2, s * 0.46, 255, col)
    glow = im.filter(ImageFilter.GaussianBlur(3))
    glow.alpha_composite(im)
    return glow


for f in range(GLEAM_FRAMES):
    gleam(f / GLEAM_FRAMES).save(OUT / f"gleam_{f:02d}.png", optimize=True)
for f in range(SHINE_FRAMES):
    shine(-0.4 + 1.8 * f / (SHINE_FRAMES - 1)).save(OUT / f"shine_{f:02d}.png", optimize=True)
for name, col in (("white", (255, 255, 255)), ("gold", (255, 240, 190)), ("blue", (200, 230, 255)),
                  ("violet", (210, 180, 255))):
    spark(col).save(OUT / f"spark_{name}.png", optimize=True)
print("made", len(list(OUT.glob("*.png"))), "pictures in", OUT)
