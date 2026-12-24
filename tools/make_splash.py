"""Draws the Good Eye splash intro (about 3 seconds) as an animated WebP for the app.

spark -> cartoon burst -> logo zooms forward as a 3D puck and spins once -> settles.
Run: python tools/make_splash.py  (writes assets/splash.webp and a small preview GIF)
"""
import math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
LOGO = ROOT / "assets" / "logo.png"
W, H, FPS, SECS = 540, 1170, 25, 3.2
N = int(FPS * SECS)
D = 400                      # logo diameter when settled
THICK = 34                   # puck thickness in px at full size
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


def puck(scale, angle):
    """Logo as a coin/puck seen at `angle` (radians) around the vertical axis."""
    d = max(2, int(D * scale)); th = THICK * scale
    c, s = math.cos(angle), math.sin(angle)
    fw = max(1, int(d * abs(c)))
    off = th * s
    pad = int(abs(off)) + 4
    out = Image.new("RGBA", (fw + 2 * pad, d), (0, 0, 0, 0))
    # side band: a stack of ellipses swept across the thickness, metal shading
    steps = max(2, int(abs(off)))
    for k in range(steps + 1):
        f = k / steps
        x = pad + int(off * f) if off >= 0 else pad + int(off * f)
        shade = int(70 + 60 * math.sin(math.pi * f))
        col = (shade // 2 + 20, shade // 2 + 10, shade + 40, 255)
        e = Image.new("RGBA", (fw, d), (0, 0, 0, 0))
        ImageDraw.Draw(e).ellipse([0, 0, fw - 1, d - 1], fill=col)
        out.alpha_composite(e, (x, 0))
    # ridges on the edge (like a lens barrel)
    if steps > 3:
        rd = ImageDraw.Draw(out)
        for k in range(0, steps, 3):
            x = pad + int(off * k / steps)
            rd.arc([x, 0, x + fw - 1, d - 1], 95 if off > 0 else -85, 265 if off > 0 else 85, fill=(150, 160, 210, 90), width=1)
    face_x = pad + int(off) if off >= 0 else pad + int(off)
    if c >= 0:
        face = logo_full.resize((fw, d), Image.LANCZOS)
    else:  # back of the puck: dark metal with the eye emblem engraved
        face = Image.new("RGBA", (fw, d), (0, 0, 0, 0)); fd = ImageDraw.Draw(face)
        fd.ellipse([0, 0, fw - 1, d - 1], fill=(36, 34, 70, 255), outline=(110, 100, 220, 255), width=max(1, d // 60))
        fd.ellipse([fw * .3, d * .38, fw * .7, d * .62], outline=(150, 140, 240, 255), width=max(1, d // 50))
        fd.ellipse([fw * .45, d * .44, fw * .55, d * .56], fill=(150, 140, 240, 255))
    out.alpha_composite(face, (face_x, 0))
    return out


def frame(i):
    t = i / FPS
    im = bg(ease_in_out((t - 0.35) / 0.6))
    d = ImageDraw.Draw(im)
    cx, cy = W // 2, int(H * 0.42)
    # 1. spark
    if t < 0.55:
        k = min(t / 0.35, 1.0)
        r = 6 + 70 * k
        star(d, cx, cy, r, r * 0.18, (255, 250, 230, 255))
        star(d, cx, cy, r * 0.55, r * 0.12, (255, 255, 255, 255))
    # 2. cartoon burst: spikes and dots flying out in a ring
    if 0.3 < t < 1.25:
        k = (t - 0.3) / 0.95
        R = 40 + 330 * (1 - (1 - k) ** 2)
        alpha = int(255 * (1 - k))
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
        for j in range(16):
            a = j * 2 * math.pi / 16 + 0.1
            r0, r1 = R * 0.72, R
            col = (255, 214, 90, alpha) if j % 2 else (140, 210, 255, alpha)
            p0 = (cx + math.cos(a - .05) * r0, cy + math.sin(a - .05) * r0)
            p1 = (cx + math.cos(a) * r1, cy + math.sin(a) * r1)
            p2 = (cx + math.cos(a + .05) * r0, cy + math.sin(a + .05) * r0)
            ld.polygon([p0, p1, p2], fill=col)
            dr = 7 * (1 - k) + 2
            dx, dy = cx + math.cos(a + .2) * R * 0.85, cy + math.sin(a + .2) * R * 0.85
            ld.ellipse([dx - dr, dy - dr, dx + dr, dy + dr], fill=(255, 255, 255, alpha))
        ld.ellipse([cx - R * .55, cy - R * .55, cx + R * .55, cy + R * .55], outline=(255, 255, 255, alpha // 2), width=4)
        im.alpha_composite(layer)
    # 3. logo puck zooms forward, spins once slowly, settles facing front
    if t > 0.7:
        z = min((t - 0.7) / 0.9, 1.0)
        scale = max(0.03, ease_out_back(z))
        spin = 2 * math.pi * ease_in_out((t - 0.8) / 1.9)
        p = puck(scale, spin)
        # soft glow behind
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gr = D * scale * 0.62
        ImageDraw.Draw(g).ellipse([cx - gr, cy - gr, cx + gr, cy + gr], fill=(124, 92, 255, 120))
        im.alpha_composite(g.filter(ImageFilter.GaussianBlur(40)))
        im.alpha_composite(p, (cx - p.width // 2, cy - p.height // 2))
    return im.convert("RGB")


def main():
    frames = [frame(i) for i in range(N)]
    durs = [1000 // FPS] * N; durs[-1] = 2000
    out = ROOT / "assets" / "splash.webp"
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=durs, loop=1, quality=82, method=4)
    if len(sys.argv) > 1:   # optional preview GIF path
        small = [f.resize((270, 585), Image.LANCZOS).convert("P", palette=Image.ADAPTIVE, colors=200) for f in frames]
        small[0].save(sys.argv[1], save_all=True, append_images=small[1:], duration=durs, loop=0, optimize=True)
    print(out, out.stat().st_size)


if __name__ == "__main__":
    main()
