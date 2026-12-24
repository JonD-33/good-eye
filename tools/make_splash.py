"""Draws the Good Eye splash intro (about 3 seconds) as an animated WebP for the app.

spark -> cartoon burst -> logo zooms forward as a 3D puck and spins once -> settles.
Run: python tools/make_splash.py  (writes assets/splash.webp and a small preview GIF)
"""
import math, os, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parents[1]
LOGO = ROOT / "tools" / "splash_logo.png"   # logo with the camera lens reflections (tools: see splash_camera.py)
K = float(os.environ.get("SPLASH_SCALE", "2"))   # 2 = HD (1080 x 2340), 1 = small preview size
W, H, FPS, SECS = int(540 * K), int(1170 * K), 25, 4.1   # spin ends at 3.05 s, then the logo holds still for 1 s
N = int(FPS * SECS)
D = int(400 * K)             # logo diameter when settled
THICK = 34 * K               # puck thickness in px at full size
logo_full = Image.open(LOGO).convert("RGBA").resize((D, D), Image.LANCZOS)


def ease_out_back(t, s=1.4):
    t -= 1; return t * t * ((s + 1) * t + s) + 1


def ease_in_out(t): return 0.5 - 0.5 * math.cos(math.pi * min(max(t, 0), 1))


def bg(mix):
    """dark -> purple-indigo gradient."""
    yy = np.linspace(0, 1, H)[:, None, None]
    xx = np.linspace(0, 1, W)[None, :, None]
    top = np.array([58, 30, 140]); bot = np.array([20, 16, 70]); dark = np.array([8, 9, 14])
    g = top * (1 - yy) + bot * yy
    r = np.sqrt((xx - .5) ** 2 + ((yy - .42) * 0.6) ** 2)
    g = g + np.exp(-(r / 0.35) ** 2) * np.array([60, 40, 120])
    g = np.broadcast_to(g, (H, W, 3))
    return Image.fromarray(np.clip(dark * (1 - mix) + g * mix, 0, 255).astype(np.uint8)).convert("RGBA")


def star(d, cx, cy, r, w, fill):
    pts = []
    for k in range(8):
        a = k * math.pi / 4
        rr = r if k % 2 == 0 else w
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    d.polygon(pts, fill=fill)


def puck_back(fw, d):
    """The back of the puck: navy disc, lavender rim, eye outline and pupil (also on the card backs)."""
    face = Image.new("RGBA", (fw, d), (0, 0, 0, 0)); fd = ImageDraw.Draw(face)
    fd.ellipse([0, 0, fw - 1, d - 1], fill=(36, 34, 70, 255), outline=(110, 100, 220, 255), width=max(1, d // 60))
    fd.ellipse([fw * .3, d * .38, fw * .7, d * .62], outline=(150, 140, 240, 255), width=max(1, d // 50))
    fd.ellipse([fw * .45, d * .44, fw * .55, d * .56], fill=(150, 140, 240, 255))
    return face


def puck(scale, angle):
    """Logo as a puck seen at `angle` around a fixed vertical axis through its centre.

    One full turn reads as one turn: the face you see sits on the near side of the rim, so the rim
    sweeps the same way all the way round, and the back shows mirrored, as a real back would."""
    d = max(2, int(D * scale)); th = THICK * scale
    c, s_ = math.cos(angle), math.sin(angle)
    fw = max(1, int(d * abs(c)))
    vis = 1 if c >= 0 else -1          # +1: the front faces us, -1: the back does
    span = vis * th * s_               # from the hidden face to the visible one, across the screen
    pad = int(abs(span) / 2) + 4
    out = Image.new("RGBA", (fw + 2 * pad, d), (0, 0, 0, 0))
    x0 = pad - span / 2                # hidden face position
    steps = max(2, int(abs(span)))
    for k in range(steps + 1):
        f = k / steps
        shade = 70 + 70 * math.sin(math.pi * f)
        col = (int(shade * .55) + 20, int(shade * .5) + 14, int(shade) + 50, 255)
        e = Image.new("RGBA", (fw, d), (0, 0, 0, 0))
        ImageDraw.Draw(e).ellipse([0, 0, fw - 1, d - 1], fill=col)
        out.alpha_composite(e, (int(round(x0 + span * f)), 0))
    if steps > 4:                      # grip ridges on the rim, like a lens barrel
        rd = ImageDraw.Draw(out)
        for k in range(1, steps, 3):
            x = int(round(x0 + span * k / steps))
            rd.arc([x, 0, x + fw - 1, d - 1], 95 if span > 0 else -85, 265 if span > 0 else 85,
                   fill=(170, 175, 230, 110), width=max(1, int(K)))
    fx = int(round(pad + span / 2))    # the face nearest the viewer
    if vis > 0:
        face = logo_full.resize((fw, d), Image.LANCZOS)
    else:
        face = ImageOps.mirror(puck_back(fw, d))
    out.alpha_composite(face, (fx, 0))
    return out


sys.path.insert(0, str(Path(__file__).resolve().parent))
from splash_camera import camera as _detailed_camera

_CAM = None


def camera(scale):
    """The detailed pro camera seen head-on (no brand), lens pointing at the viewer.

    Drawn once at full size, then scaled for each frame. Returns the image and the lens centre."""
    global _CAM
    if _CAM is None:
        _CAM = _detailed_camera(940 * K, 1000 * K, with_center=True, k=K)
    big, (gx, gy) = _CAM
    k = 0.62 * scale            # body about as wide as the old drawing
    im = big.resize((max(1, int(big.width * k)), max(1, int(big.height * k))), Image.LANCZOS)
    return im, (gx * k, gy * k)


SYMBOLS = ["star", "diamond", "dot", "spark", "hex", "frame", "bolt"]


def symbol(d, kind, x, y, r, col):
    if kind == "star":
        star(d, x, y, r, r * .4, col)
    elif kind == "spark":
        star(d, x, y, r * 1.3, r * .15, col)
    elif kind == "diamond":
        d.polygon([(x, y - r), (x + r * .6, y), (x, y + r), (x - r * .6, y)], fill=col)
    elif kind == "dot":
        d.ellipse([x - r * .5, y - r * .5, x + r * .5, y + r * .5], fill=col)
    elif kind == "hex":      # aperture blade shape
        d.polygon([(x + math.cos(a) * r * .8, y + math.sin(a) * r * .8) for a in [k * math.pi / 3 for k in range(6)]],
                  outline=col, width=max(2, int(r * .2)))
    elif kind == "frame":    # little photo frame
        d.rectangle([x - r * .8, y - r * .6, x + r * .8, y + r * .6], outline=col, width=max(2, int(r * .18)))
        d.polygon([(x - r * .6, y + r * .4), (x - r * .1, y - r * .15), (x + r * .6, y + r * .4)], fill=col)
    elif kind == "bolt":
        d.polygon([(x - r * .2, y - r), (x + r * .4, y - r * .1), (x, y - r * .05), (x + r * .2, y + r),
                   (x - r * .4, y + r * .1), (x, y + r * .05)], fill=col)


def frame(i):
    t = i / FPS
    im = bg(ease_in_out((t - 0.75) / 0.6))
    d = ImageDraw.Draw(im)
    cx, cy = W // 2, int(H * 0.42)
    # 1. a camera pointed at us, easing in, then fading as the burst takes over
    if t < 1.35:
        sc = 0.9 + 0.12 * ease_in_out(t / 0.8)
        cam, (lx, ly) = camera(sc)
        fade = 1.0 if t < 0.85 else max(0.0, 1 - (t - 0.85) / 0.5)
        if fade < 1:
            cam.putalpha(cam.getchannel("A").point(lambda v: int(v * fade)))
        ox, oy = int(cx - lx), int(cy - ly)
        im.alpha_composite(cam, (ox, oy))
    # 2. flash from the lens
    if 0.55 < t < 1.0:
        k = (t - 0.55) / 0.45
        r = (10 + 110 * math.sin(math.pi * k)) * K
        star(d, cx, cy, r, r * .16, (255, 250, 230, 255)); star(d, cx, cy, r * .5, r * .1, (255, 255, 255, 255))
    # 3. cartoon burst out of the lens: jagged comic shape plus a ring of symbols
    if 0.7 < t < 1.75:
        k = (t - 0.7) / 1.05
        R = (40 + 360 * (1 - (1 - k) ** 2)) * K
        al = int(255 * (1 - k) ** 0.8)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
        pts = []
        for j in range(28):
            a = j * 2 * math.pi / 28
            rr = R * (0.62 if j % 2 else 0.45)
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        ld.polygon(pts, fill=(255, 214, 90, al // 3), outline=(255, 255, 255, al), width=int(4 * K))
        cols = [(255, 214, 90), (140, 210, 255), (255, 255, 255), (200, 160, 255), (120, 240, 200)]
        for ring, (rf, n, size) in enumerate([(1.0, 18, 16), (0.78, 14, 12), (1.18, 10, 10)]):
            for j in range(n):
                a = j * 2 * math.pi / n + ring * 0.35 + k * (0.6 if ring % 2 else -0.6)
                x, y = cx + math.cos(a) * R * rf, cy + math.sin(a) * R * rf
                kind = SYMBOLS[(j + ring * 3) % len(SYMBOLS)]
                symbol(ld, kind, x, y, size * (1.2 - 0.5 * k) * 1.6 * K, cols[(j + ring) % len(cols)] + (al,))
        for j in range(24):     # speed lines
            a = j * 2 * math.pi / 24 + 0.13
            ld.line([(cx + math.cos(a) * R * .3, cy + math.sin(a) * R * .3),
                     (cx + math.cos(a) * R * .55, cy + math.sin(a) * R * .55)], fill=(255, 255, 255, al // 2), width=int(3 * K))
        im.alpha_composite(layer)
    # 4. the puck comes out of the burst, then one clean spin around its centre
    if t > 1.0:
        z = min((t - 1.0) / 0.9, 1.0)
        scale = max(0.03, ease_out_back(z))
        spin = 2 * math.pi * ease_in_out((t - 1.15) / 1.9)
        p = puck(scale, spin)
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gr = D * scale * 0.62
        ImageDraw.Draw(g).ellipse([cx - gr, cy - gr, cx + gr, cy + gr], fill=(124, 92, 255, 120))
        im.alpha_composite(g.filter(ImageFilter.GaussianBlur(40 * K)))
        im.alpha_composite(p, (cx - p.width // 2, cy - p.height // 2))
    return im.convert("RGB")


def main():
    frames = [frame(i) for i in range(N)]
    durs = [1000 // FPS] * N; durs[-1] = 1000
    out = ROOT / "assets" / "splash.webp"
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=durs, loop=1, quality=82, method=4)
    if len(sys.argv) > 1:   # optional preview GIF path
        small = [f.resize((360, 780), Image.LANCZOS).convert("P", palette=Image.ADAPTIVE, colors=200) for f in frames]
        small[0].save(sys.argv[1], save_all=True, append_images=small[1:], duration=durs, loop=0, optimize=True)
    print(out, out.stat().st_size)


if __name__ == "__main__":
    main()
