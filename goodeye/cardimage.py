"""Draws a card as a picture to share: the polished photo framed with its tier, stars and score,
with its BONUS list and what was fixed. Pillow only, so it works on the phone."""
from __future__ import annotations
import io
import os
from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = os.path.dirname(__file__)
FONT = {"b": os.path.join(HERE, "fonts", "Inter-Bold.otf"), "r": os.path.join(HERE, "fonts", "Inter-Regular.otf")}
TIER_RGB = {"Quartz": (245, 245, 250), "Sapphire": (79, 195, 232), "Emerald": (25, 175, 95),
            "Ruby": (240, 50, 80), "Diamond": (255, 255, 255), "Masterpiece": (255, 255, 255)}
STARS = {"Quartz": 1, "Sapphire": 2, "Emerald": 3, "Ruby": 4, "Diamond": 5, "Masterpiece": 6}
BG, PANEL, TXT, SUB = (11, 12, 17), (21, 23, 32), (236, 238, 245), (150, 156, 178)


def _f(w, s):
    return ImageFont.truetype(FONT[w], s)


def _star(d, cx, cy, r, fill):
    import math
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)


def _strip(im, box, alpha=208, fade=60):
    """A black strip behind text, solid at the left and fading out over `fade` px past box's right end."""
    import numpy as np
    x0, y0, x1, y1 = [int(v) for v in box]
    W = im.size[0]
    xs = np.arange(W)
    a = np.where(xs < x0, 0.0, np.clip((x1 + fade - xs) / max(1, fade), 0, 1)) ** 1.6
    row = (a * alpha).astype("uint8")
    m = Image.fromarray(np.tile(row, (y1 - y0, 1)))
    im.paste(Image.new("RGB", (W, y1 - y0), (0, 0, 0)), (0, y0), m)


_plate = lambda im, box: _strip(im, box)


_EDGES = {}


def silver_edge(im, bw):
    """The bold brushed-silver frame of the approved card circle: bright bands, a rounded bevel, dark lines in and out.
    The frame for each size is drawn once and reused, so a circle of cards renders quickly."""
    key = (im.size, bw, im.mode)
    if key in _EDGES:
        frame, m = _EDGES[key]
        im.paste(frame, (0, 0), m)
        return im
    import numpy as np
    w, h = im.size
    m = Image.new("L", (w, h), 0); md = ImageDraw.Draw(m)
    md.rectangle([0, 0, w - 1, h - 1], fill=255); md.rectangle([bw, bw, w - 1 - bw, h - 1 - bw], fill=0)
    yy, xx = np.mgrid[0:h, 0:w]
    t = (xx / w * 0.6 + yy / h * 0.4)
    v = 150 + 70 * np.sin(t * 18) + 35 * np.sin(t * 47 + 1)          # brushed metal bands
    edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) / bw
    v = np.clip(v + 40 * (1 - np.abs(edge - 0.5) * 2), 90, 255)       # rounded bevel, brightest mid-edge
    rgb = np.stack([v * .97, v * .98, v * 1.0], -1).clip(0, 255).astype("uint8")
    im.paste(Image.fromarray(rgb).convert(im.mode), (0, 0), m)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], outline=(60, 62, 72), width=max(1, bw // 6))
    d.rectangle([bw, bw, w - 1 - bw, h - 1 - bw], outline=(40, 42, 50), width=max(1, bw // 6))
    m2 = Image.new("L", (w, h), 0); md2 = ImageDraw.Draw(m2)
    md2.rectangle([0, 0, w - 1, h - 1], fill=255); md2.rectangle([bw + 1, bw + 1, w - 2 - bw, h - 2 - bw], fill=0)
    _EDGES[key] = (im.copy(), m2)
    return im


def render(photo_path, tier: str, score: int, before: int | None = None, icon_path: str | None = None,
           width: int = 1080, back: str | None = None, parts=None, changes=None, minus=None,
           aspect: float | None = None) -> Image.Image:
    """The card as a picture. With aspect (height over width, 1.5 for the card circle) the card has that exact
    shape and the photo takes the room that's left."""
    from . import cardbacks
    minus = None                                       # Good Eye never shows points off, even on older saved cards
    k = width / 540
    W = width
    ph = Image.open(photo_path); ph = ImageOps.exif_transpose(ph).convert("RGB")
    pw = int(W - 2 * 46 * k); phh = int(pw * ph.height / ph.width)   # the whole photo, in its real shape
    parts = [tuple(x) for x in (parts or [])]
    changes = [tuple(x) for x in (changes or [])][:3]          # what was wrong and what was fixed
    if len(parts) > 6:                                  # the hidden parts still count toward the total
        parts = parts[:5] + [(sum(p for p, _ in parts[5:]), f"from {len(parts) - 5} more")]
    nr = len(parts) + len(minus or [])
    rest = max(220 * k, 150 * k + (52 + 6 + 34 * nr) * k) + (44 * len(changes) + 30) * k
    H = int(phh + rest)
    if aspect:
        H = int(W * aspect)
        phh = int(max(120 * k, min(pw * 1.25, H - rest)))
    ph = ImageOps.fit(ph, (pw, phh), Image.LANCZOS)
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    # silver edge
    silver_edge(im, int(16 * k)); d = ImageDraw.Draw(im)
    import numpy as np                                # the card back picked in Settings, like the cards in the app
    top, bot = cardbacks.colors(back, for_share=True)
    yy = np.linspace(0, 1, H)[:, None, None]
    g = np.array(top) * (1 - yy) + np.array(bot) * yy
    inside = Image.fromarray(np.broadcast_to(g, (H, W, 3)).astype("uint8"))
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rectangle([16 * k, 16 * k, W - 16 * k, H - 16 * k], fill=255)
    im.paste(inside, (0, 0), m)
    col = TIER_RGB.get(tier, TXT)
    elite = tier in ("Diamond", "Masterpiece")
    x, y = 46 * k, 40 * k
    n = STARS.get(tier, 1)
    hs = 1.0                                           # shrink the name and stars if they'd run off the card
    while True:
        f = _f("b", int(40 * k * hs)); tw = d.textlength(tier.upper(), font=f)
        if x + tw + (30 + (n - 1) * 34 + 16) * k * hs <= W - 30 * k or hs < 0.6:
            break
        hs -= 0.05
    _strip(im, [16 * k, y - 8 * k, x + tw + (30 + (n - 1) * 34 + 20) * k * hs, y + 56 * k], 255, int(90 * k))
    d = ImageDraw.Draw(im)
    d.text((x, y), tier.upper(), font=f, fill=(255, 255, 255) if elite else col,
           stroke_width=int(3 * k) if elite else 0, stroke_fill=(0, 0, 0))
    tw = d.textlength(tier.upper(), font=f)
    for s in range(n):
        _star(d, x + tw + (30 + s * 34) * k * hs, y + 24 * k * hs + (1 - hs) * 20 * k, 14 * k * hs, (255, 255, 255))
    py = int(100 * k)
    im.paste(ph, (int(x), py))                          # the photo sits straight on the card
    photo_box = (x / W, py / H, pw / W, phh / H)        # where the photo is, 0 to 1 of the card, for taps on it
    r = 58 * k; cx = x + r
    nrows = len(parts) + len(minus or [])
    cy = py + phh + max(86 * k, 34 * k + (52 + 6 + 34 * nrows) * k / 2)
    if elite:                                         # a glowing aura round the score, under the text; Masterpiece's is the strongest
        from PIL import ImageFilter
        glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
        rings = [((255, 255, 255, 190), 14, 18)] if tier == "Diamond" else \
                [((124, 80, 255, 255), 52, 30), ((124, 80, 255, 255), 30, 18), ((40, 200, 255, 255), 14, 10)]
        for c, grow, blur in rings:
            layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(layer).ellipse([cx - r - grow * k, cy - r - grow * k, cx + r + grow * k, cy + r + grow * k],
                                          fill=c)
            glow.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur * k)))
        base = im.convert("RGBA"); base.alpha_composite(glow); im.paste(base.convert("RGB"))
        d = ImageDraw.Draw(im)
    if parts:                                         # BONUS +N and its parts, centred right of the ring
        total = sum(p for p, _ in parts)
        hf, pf = _f("b", int(32 * k)), _f("b", int(25 * k))
        head = f"BONUS +{total}"; hw = d.textlength(head, font=hf)
        def label(n):
            n = str(n).replace("good eye", "Good Eye"); return n[:1].upper() + n[1:]
        minus = [tuple(x) for x in (minus or [])]
        nums = [f"+{p}" for p, _ in parts] + [f"\u2212{p}" for p, _ in minus]
        words = [label(n) for _, n in parts] + [label(n) for _, n in minus]
        num_w = max(d.textlength(t, font=pf) for t in nums); gap_w = 12 * k   # numbers right-aligned, then one gap
        bw = max([hw] + [num_w + gap_w + d.textlength(t, font=pf) for t in words])
        hh, gap, lh = 52 * k, 6 * k, 34 * k
        top = cy - (hh + gap + lh * len(words)) / 2
        x0 = ((cx + r) + (W - 16 * k)) / 2 - bw / 2
        _strip(im, [x0 - 10 * k, top, x0 + hw + 6 * k, top + hh - 8 * k], 225, int(30 * k))
        d = ImageDraw.Draw(im)
        d.text((x0, top + (hh - 8 * k) / 2 - 3 * k), head, font=hf, fill=(52, 200, 105), anchor="lm")
        d.line([(x0, top + hh - 4 * k), (x0 + hw, top + hh - 4 * k)], fill=(52, 200, 105), width=max(2, int(3 * k)))
        for i, (nt, wt) in enumerate(zip(nums, words)):
            y = top + hh + gap + i * lh
            _strip(im, [x0 - 10 * k, y, x0 + num_w + gap_w + d.textlength(wt, font=pf) + 6 * k, y + lh - 3 * k],
                   205, int(30 * k))
            d = ImageDraw.Draw(im)
            colr = (255, 154, 154) if nt.startswith("\u2212") else (184, 255, 208)      # points off in red
            d.text((x0 + num_w, y + (lh - 3 * k) / 2), nt, font=pf, fill=colr, anchor="rm")
            d.text((x0 + num_w + gap_w, y + (lh - 3 * k) / 2), wt, font=pf, fill=colr, anchor="lm")
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(10, 9, 22), outline=col if not elite else (225, 220, 255),
              width=int(9 * k))
    d.text((cx, cy - 22 * k), "SCORE", font=_f("b", int(17 * k)), fill=(224, 222, 240), anchor="mm")
    d.text((cx, cy + 14 * k), str(score), font=_f("b", int(46 * k)), fill=TXT, anchor="mm")
    # what was wrong and what was fixed, on fading strips from the left edge
    lf = _f("r", int(22 * k)); ly = cy + max(r, (52 + 6 + 34 * nr) * k / 2) + 30 * k
    for what, why in changes:
        t = f"\u2022 {what}: {why}"; fs = 22
        while d.textlength(t, font=lf) > W - x - 40 * k and fs > 15:   # a long line gets a little smaller, never cut
            fs -= 1; lf = _f("r", int(fs * k))
        _strip(im, [16 * k, ly - 18 * k, x + d.textlength(t, font=lf) + 8 * k, ly + 18 * k], 205, int(50 * k))
        d = ImageDraw.Draw(im)
        d.text((x, ly), t, font=lf, fill=TXT, anchor="lm")
        ly += 44 * k; lf = _f("r", int(22 * k))
    im.info["photo_box"] = photo_box
    return im


def render_jpeg(*a, **kw) -> bytes:
    buf = io.BytesIO(); render(*a, **kw).save(buf, "JPEG", quality=92); return buf.getvalue()
