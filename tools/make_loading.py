"""Draws the loading animation: the Good Eye puck spinning, with sparkles twinkling round it.

Writes assets/loading_puck.webp (a seamless loop with a clear background). The app lays it under its
progress ring, so the puck spins inside the ring and the sparkles sit just outside it.
Run: python tools/make_loading.py [preview.gif]
"""
import math, os, random, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

os.environ.setdefault("SPLASH_SCALE", "2.5")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_splash as ms

ROOT = Path(__file__).resolve().parents[1]
S = 1000                # canvas, shown at 360 x 360 in the app (HD on a phone)
RING = 0.62             # progress ring diameter as a share of the canvas (the app uses 224 of 360)
PUCK = 0.48             # puck diameter as a share of the canvas
FPS, SECS = 25, 2.4     # one slow turn per loop


def sparkle(d, x, y, r, al, col):
    if r < 1 or al <= 0:
        return
    c = col + (int(al),)
    d.polygon([(x, y - r), (x + r * .18, y - r * .18), (x + r, y), (x + r * .18, y + r * .18),
               (x, y + r), (x - r * .18, y + r * .18), (x - r, y), (x - r * .18, y - r * .18)], fill=c)


def frames():
    rnd = random.Random(7)
    spots = []
    for _ in range(14):
        a = rnd.uniform(0, 2 * math.pi); rr = rnd.uniform(RING * 0.56, 0.49) * S
        spots.append((S / 2 + math.cos(a) * rr, S / 2 + math.sin(a) * rr, rnd.uniform(12, 30), rnd.randrange(1, 3),
                      rnd.uniform(0, 2 * math.pi), rnd.choice([(255, 255, 255), (255, 240, 190), (200, 230, 255), (210, 190, 255)])))
    n = int(FPS * SECS); out = []
    scale = PUCK * S / ms.D
    for i in range(n):
        t = i / n
        im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        g = Image.new("RGBA", (S, S), (0, 0, 0, 0)); gr = PUCK * S * 0.62
        ImageDraw.Draw(g).ellipse([S / 2 - gr, S / 2 - gr, S / 2 + gr, S / 2 + gr], fill=(124, 92, 255, 110))
        im.alpha_composite(g.filter(ImageFilter.GaussianBlur(50)))
        p = ms.puck(scale, 2 * math.pi * t)                  # one full turn per loop, same puck as the splash
        im.alpha_composite(p, (int(S / 2 - p.width / 2), int(S / 2 - p.height / 2)))
        d = ImageDraw.Draw(im)
        for x, y, r, k, ph, col in spots:                    # each twinkles a whole number of times per loop
            tw = 0.5 + 0.5 * math.sin(2 * math.pi * k * t + ph)
            sparkle(d, x, y, r * (0.4 + 0.8 * tw), 255 * tw, col)
        out.append(im)
    return out


def main():
    fr = frames()
    dest = ROOT / "assets" / "loading_puck.webp"
    fr[0].save(dest, save_all=True, append_images=fr[1:], duration=1000 // FPS, loop=0, lossless=False, quality=72, method=6)
    print(dest, dest.stat().st_size)
    if len(sys.argv) > 1:      # preview of the whole working screen with the ring filling
        bgc = (11, 12, 17)
        W, H, Q = 400, 760, 3                       # drawn 3x larger, then shrunk, so the ring is smooth
        from PIL import ImageFont
        F = lambda w, z: ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{w}.otf", z)
        prev = []
        total = 10; steps = len(fr) * 2
        shown = 0.0
        for i in range(steps):
            # same easing as the app: glide toward the real progress, creeping within the current photo
            done = min(total, int(i / steps * (total + 1)))
            frac = (i / steps * (total + 1)) % 1
            goal = min(1.0, (done + min(1.0, frac) * 0.85) / total) if done < total else 1.0
            shown += (goal - shown) * 0.18
            sc = Image.new("RGBA", (W * Q, H * Q), bgc + (255,))
            a = fr[i % len(fr)].resize((360 * Q, 360 * Q), Image.LANCZOS)
            sc.alpha_composite(a, (20 * Q, 120 * Q))
            d = ImageDraw.Draw(sc)
            cx, cy, r, sw = 200 * Q, 300 * Q, 112 * Q, 11 * Q
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(40, 44, 60), width=sw)
            if shown > 0.002:
                end = -90 + 360 * shown
                d.arc([cx - r, cy - r, cx + r, cy + r], -90, end, fill=(38, 198, 250), width=sw)
                for ang in (-90, end):              # round ends
                    rr = r - sw / 2
                    x, y = cx + rr * math.cos(math.radians(ang)), cy + rr * math.sin(math.radians(ang))
                    d.ellipse([x - sw / 2, y - sw / 2, x + sw / 2, y + sw / 2], fill=(38, 198, 250))
            d.text((200 * Q, 540 * Q), "Polishing", font=F("SemiBold", 26 * Q), fill=(236, 238, 245), anchor="mm")
            d.text((200 * Q, 578 * Q), f"{done} of {total}", font=F("Regular", 18 * Q), fill=(150, 156, 178), anchor="mm")
            small = sc.resize((W, H), Image.LANCZOS).convert("RGB")
            prev.append(small.quantize(colors=200, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE))
        prev[0].save(sys.argv[1], save_all=True, append_images=prev[1:], duration=1000 // FPS, loop=0, optimize=True)


if __name__ == "__main__":
    main()
