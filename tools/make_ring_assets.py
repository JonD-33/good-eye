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


def gleam_card(w, h):
    """Two lights running round the edge of a w by h card."""
    def one(phase):
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); gd = ImageDraw.Draw(im)
        per = 2 * (w + h); bwp = max(2, int(9 * w / 320))
        for j in range(2):
            u = ((phase + j * 0.5) % 1) * per
            pts = []
            for q in np.linspace(u - per * 0.07, u, 14):
                q %= per
                if q < w: pts.append((q, bwp / 2))
                elif q < w + h: pts.append((w - bwp / 2, q - w))
                elif q < 2 * w + h: pts.append((w - (q - w - h), h - bwp / 2))
                else: pts.append((bwp / 2, h - (q - 2 * w - h)))
            for k in range(len(pts) - 1):
                gd.line([pts[k], pts[k + 1]], fill=(255, 255, 255, int(255 * k / len(pts))), width=bwp)
            sparkle(gd, pts[-1][0], pts[-1][1], bwp * 2.2, 255)
        return im.filter(ImageFilter.GaussianBlur(max(1, bwp / 4)))
    return one


def save_anim(frames, path, ms):
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=ms, loop=0, lossless=False, quality=80,
                   method=4, minimize_size=True)


# The gleam, as one moving picture that plays by itself: two lights running round the silver edge, two laps in
# 3.6 s. It stays on the edge only and never crosses the photo (FJ, Dec 25).
def gleam_loop(w, h, path):
    one = gleam_card(w, h)
    edge = int(w * 0.03) + 2                       # the silver frame's width on the card
    keep = Image.new("L", (w, h), 255); ImageDraw.Draw(keep).rectangle([edge, edge, w - 1 - edge, h - 1 - edge], fill=0)
    frames = []
    for f in range(48):
        im = one(f / 48 * 3.6 / 1.8 % 1)
        im.putalpha(Image.fromarray(np.minimum(np.array(im.getchannel("A")), np.array(keep))))
        frames.append(im)
    save_anim(frames, path, 75)


gleam_loop(240, 360, OUT / "gleam.webp")           # the cards in the circle (2 by 3)
gleam_loop(240, 533, OUT / "gleam_tall.webp")      # the open card, which is taller


# Sparkles twinkling round the front card: ten spots like the animation's, on a picture 1.4 times the card,
# looping every 2.4 s. Four sets, so each card gets its own.
def sparkles(seed, path):
    import random
    rnd = random.Random(seed)
    cw, ch = 210, 315; W2, H2 = int(cw * 1.4), int(ch * 1.4); ox, oy = (W2 - cw) / 2, (H2 - ch) / 2
    ks = cw / 320                                   # kept small, so a phone plays it with little effort
    spots = []
    for _ in range(10):
        side = rnd.randrange(4); u = rnd.uniform(-0.5, 0.5)
        ux, uy = [(u, -0.5), (0.5, u), (u, 0.5), (-0.5, u)][side]
        ux += rnd.uniform(-0.06, 0.06); uy += rnd.uniform(-0.04, 0.04)
        ph = rnd.uniform(0, 6.3); m = rnd.choice([2, 3, 4])
        col = [(255, 240, 190), (200, 230, 255), (255, 255, 255)][int(ph * 10) % 3]
        spots.append((ox + (ux + 0.5) * cw, oy + (uy + 0.5) * ch, ph, m, rnd.uniform(7, 22) * ks, col))
    frames = []
    n = 32
    for f in range(n):
        t = f / n * 2.4
        im = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for x, y, ph, m, r, col in spots:
            tw = 0.5 + 0.5 * math.sin(2 * math.pi * m * t / 2.4 + ph)
            sparkle(d, x, y, r * (0.6 + 0.6 * tw), 255 * (0.5 + 0.5 * tw), col)
        g = im.filter(ImageFilter.GaussianBlur(0.6)); g.alpha_composite(im)
        frames.append(g)
    save_anim(frames, path, 75)


for k in range(4):
    sparkles(11 + k * 7, OUT / f"sparks_{k}.webp")


# Dust specks drifting over the ring, looping every 6 s (each moves a whole number of widths per loop).
def dust(path):
    """The drifting specks of the approved animation (anim-card-circle-6): each is three small, equal, separate
    dots in a short diagonal line, rising to the right, drifting slowly and twinkling. Drawn at twice the
    phone's size so the dots stay round and sharp; the app lays it behind the cards, never over them."""
    W2, H2 = 800, 1000; frames = []
    n = 48
    for f in range(n):
        u = f / n                                                  # one loop, so it repeats with no jump
        im = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for k in range(16):
            xx = (k * 137 + u * W2 * (1 + k % 2)) % W2
            yy = (k * 263 - u * H2 * (1 + k % 2)) % H2
            al = int(150 + 90 * math.sin(2 * math.pi * (u * (1 + k % 3)) + k))
            for j in range(3):                                     # three equal dots, up and to the right
                px, py = xx + j * 6.0, yy - j * 6.0
                d.ellipse([px - 2.0, py - 2.0, px + 2.0, py + 2.0], fill=(255, 255, 255, al))
        frames.append(im)
    save_anim(frames, path, 125)


def burst(path, size=640):
    """The light behind the first Masterpiece card: soft rays spreading out from the middle, in violet and gold,
    with a glow at the centre, so it reads as a special unlock. The app turns it slowly."""
    from PIL import ImageFilter
    rays = 16
    cx = cy = size / 2
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ray = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(ray)
    for k in range(rays):
        a0 = k / rays * 2 * math.pi
        half = math.pi / rays * (0.42 if k % 2 else 0.26)
        pts = [(cx, cy)] + [(cx + math.cos(a0 + t) * size, cy + math.sin(a0 + t) * size) for t in (-half, half)]
        d.polygon(pts, fill=(190, 160, 255, 130) if k % 2 else (255, 225, 150, 115))
    fade = Image.new("L", (size, size), 0); fd = ImageDraw.Draw(fade)
    for r in range(int(size / 2), 0, -2):                          # rays fade out towards the edge
        fd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=int(255 * (1 - r / (size / 2)) ** 1.3))
    ray.putalpha(Image.fromarray((np.asarray(ray.getchannel("A"), np.float32) *
                                  np.asarray(fade, np.float32) / 255).astype("uint8")))
    im.alpha_composite(ray.filter(ImageFilter.GaussianBlur(3)))
    glow = Image.new("RGBA", (size, size), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    r = size * 0.2
    gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(200, 180, 255, 170))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(size * 0.08)))
    im.save(path, quality=85)


burst(OUT / "burst.webp")
dust(OUT / "dust.webp")
for name, col in (("white", (255, 255, 255)), ("gold", (255, 240, 190)), ("blue", (200, 230, 255)),
                  ("violet", (210, 180, 255))):
    spark(col).save(OUT / f"spark_{name}.png", optimize=True)
print("made", sorted(p.name for p in OUT.iterdir()))
