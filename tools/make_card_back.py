"""Draws the back of a Good Eye card (the puck's eye symbol on indigo, silver edge) to assets/card_back.png."""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
W, H = 1080, 1620        # 2:3, high definition (drawn larger, then scaled down)


def silver_edge(im, bw):
    w, h = im.size
    m = Image.new("L", (w, h), 0); md = ImageDraw.Draw(m)
    md.rectangle([0, 0, w - 1, h - 1], fill=255); md.rectangle([bw, bw, w - 1 - bw, h - 1 - bw], fill=0)
    yy, xx = np.mgrid[0:h, 0:w]
    t = xx / w * 0.6 + yy / h * 0.4
    v = 150 + 70 * np.sin(t * 18) + 35 * np.sin(t * 47 + 1)
    edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) / bw
    v = np.clip(v + 40 * (1 - np.abs(edge - 0.5) * 2), 90, 255)
    rgb = np.stack([v * .97, v * .98, v], -1).clip(0, 255).astype("uint8")
    im.paste(Image.fromarray(rgb).convert("RGBA"), (0, 0), m)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], outline=(60, 62, 72), width=max(1, bw // 6))
    d.rectangle([bw, bw, w - 1 - bw, h - 1 - bw], outline=(40, 42, 50), width=max(1, bw // 6))


def card_back():
    """Exactly the splash puck's back on the splash background, with the silver card edge."""
    import os, sys
    os.environ.setdefault("SPLASH_SCALE", "3")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import make_splash as ms
    full = ms.bg(1.0)                                   # same purple background as the splash
    cw = int(ms.W * 0.86); ch = int(cw * 1.5)
    x0 = (ms.W - cw) // 2; y0 = int(ms.H * 0.42 - ch / 2)
    im = full.crop((x0, y0, x0 + cw, y0 + ch)).convert("RGBA")
    d = int(cw * 0.72); cx, cy = cw // 2, ch // 2
    g = Image.new("RGBA", im.size, (0, 0, 0, 0)); gr = d * 0.62
    ImageDraw.Draw(g).ellipse([cx - gr, cy - gr, cx + gr, cy + gr], fill=(124, 92, 255, 120))   # same glow as the splash
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(int(d * 0.1))))
    im.alpha_composite(ms.puck_back(d, d), (cx - d // 2, cy - d // 2))
    silver_edge(im, int(cw * 0.028))
    return im.resize((W, H), Image.LANCZOS)


if __name__ == "__main__":
    out = ROOT / "assets" / "card_back.png"
    card_back().save(out, optimize=True)
    print(out, out.stat().st_size)
