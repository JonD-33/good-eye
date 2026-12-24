"""Draws the back of a Good Eye card (the puck's eye symbol on indigo, silver edge) to assets/card_back.png."""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
W, H = 640, 960          # 2:3, drawn at 2x then halved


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
    w, h = W * 2, H * 2; s = w / 600
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - w / 2) / w) ** 2 + ((yy - h / 2) / h) ** 2)
    g = np.exp(-(r / .38) ** 2)[..., None]
    base = np.array([70, 52, 170]) * g + np.array([24, 20, 58]) * (1 - g)
    im = Image.fromarray(base.clip(0, 255).astype("uint8")).convert("RGBA")
    silver_edge(im, int(16 * s)); d = ImageDraw.Draw(im)
    d.rectangle([30 * s, 30 * s, w - 1 - 30 * s, h - 1 - 30 * s], outline=(150, 135, 255), width=int(3 * s))
    cx, cy, R = w / 2, h / 2, w * .38
    gl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse([cx - R * 1.15, cy - R * 1.15, cx + R * 1.15, cy + R * 1.15], fill=(150, 120, 255, 120))
    im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(int(30 * s))))
    d = ImageDraw.Draw(im)
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(30, 26, 72), outline=(170, 150, 255), width=int(12 * s))
    for k in range(60):
        a = k * 2 * math.pi / 60; r0 = R * .8; r1 = R * (.88 if k % 5 else .94)
        d.line([(cx + math.cos(a) * r0, cy + math.sin(a) * r0), (cx + math.cos(a) * r1, cy + math.sin(a) * r1)],
               fill=(200, 185, 255) if k % 5 == 0 else (140, 125, 230), width=int((5 if k % 5 == 0 else 3) * s))
    d.ellipse([cx - R * .7, cy - R * .7, cx + R * .7, cy + R * .7], outline=(90, 200, 255), width=int(5 * s))
    eye = ([(cx + R * .55 * math.cos(q), cy - R * .32 * math.sin(q)) for q in np.linspace(math.pi, 0, 30)]
           + [(cx + R * .55 * math.cos(q), cy + R * .32 * math.sin(q)) for q in np.linspace(0, math.pi, 30)])
    d.polygon(eye, fill=(235, 232, 255), outline=(170, 150, 255))
    d.ellipse([cx - R * .24, cy - R * .24, cx + R * .24, cy + R * .24], fill=(110, 90, 235))
    d.ellipse([cx - R * .11, cy - R * .11, cx + R * .11, cy + R * .11], fill=(12, 10, 30))
    d.ellipse([cx - R * .17, cy - R * .17, cx - R * .07, cy - R * .07], fill=(255, 255, 255))
    return im.resize((W, H), Image.LANCZOS)


if __name__ == "__main__":
    out = ROOT / "assets" / "card_back.png"
    card_back().save(out, optimize=True)
    print(out, out.stat().st_size)
