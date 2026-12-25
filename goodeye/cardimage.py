"""Draws a card as a picture to share: the polished photo framed with its tier, stars and score,
plus a small "Made with Good Eye" mark. Pillow only, so it works on the phone."""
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


def render(photo_path, tier: str, score: int, before: int | None = None, icon_path: str | None = None,
           width: int = 1080, back: str | None = None) -> Image.Image:
    from . import cardbacks
    k = width / 540
    W = width
    ph = Image.open(photo_path); ph = ImageOps.exif_transpose(ph).convert("RGB")
    pw = int(W - 2 * 46 * k); phh = int(pw * min(1.25, ph.height / ph.width))
    ph = ImageOps.fit(ph, (pw, phh), Image.LANCZOS)
    H = int(phh + 330 * k)
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    # silver edge
    for i in range(int(16 * k)):
        t = i / (16 * k); c = int(150 + 100 * abs(0.5 - t) * 2)
        d.rectangle([i, i, W - 1 - i, H - 1 - i], outline=(c, c, min(255, c + 8)))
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
    f = _f("b", int(40 * k))
    tw = d.textlength(tier.upper(), font=f); n = STARS.get(tier, 1)
    _strip(im, [16 * k, y - 8 * k, x + tw + 30 * k + (n - 1) * 34 * k + 20 * k, y + 56 * k], 255, int(90 * k))
    d = ImageDraw.Draw(im)
    d.text((x, y), tier.upper(), font=f, fill=(255, 255, 255) if elite else col,
           stroke_width=int(3 * k) if elite else 0, stroke_fill=(0, 0, 0))
    tw = d.textlength(tier.upper(), font=f)
    for s in range(STARS.get(tier, 1)):
        _star(d, x + tw + 30 * k + s * 34 * k, y + 24 * k, 14 * k, (255, 255, 255))
    py = int(100 * k)
    im.paste(ph, (int(x), py))                          # the photo sits straight on the card
    cy = py + phh + 86 * k; r = 58 * k; cx = x + r
    gtxt = f"+{score - before} from {before}" if before is not None and score > before else ""
    if gtxt:                                          # the gain strip starts clear of the ring, which sits on top
        gw = d.textlength(gtxt, font=_f("b", int(24 * k)))
        _strip(im, [cx + r + 10 * k, cy - 26 * k, cx + r + 30 * k + gw, cy + 26 * k], 208, int(60 * k))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(10, 9, 22), outline=col if not elite else (225, 220, 255),
              width=int(9 * k))
    d.text((cx, cy - 22 * k), "SCORE", font=_f("b", int(17 * k)), fill=(224, 222, 240), anchor="mm")
    d.text((cx, cy + 14 * k), str(score), font=_f("b", int(46 * k)), fill=TXT, anchor="mm")
    if gtxt:
        d.text((cx + r + 22 * k, cy), gtxt, font=_f("b", int(24 * k)), fill=(90, 220, 140), anchor="lm")
    # Made with Good Eye
    my = H - 52 * k
    mark = "Made with Good Eye"
    mw = d.textlength(mark, font=_f("r", int(20 * k)))
    mx = W - 46 * k - mw
    _strip(im, [mx - (50 if icon_path else 10) * k, my - 22 * k, mx + mw + 4 * k, my + 22 * k], 208, int(14 * k))
    d = ImageDraw.Draw(im)
    if icon_path and os.path.exists(icon_path):
        ic = Image.open(icon_path).convert("RGBA").resize((int(30 * k), int(30 * k)), Image.LANCZOS)
        im.paste(ic, (int(mx - 38 * k), int(my - 15 * k)), ic)
    d.text((mx, my), mark, font=_f("r", int(20 * k)), fill=(190, 186, 225), anchor="lm")
    return im


def render_jpeg(*a, **kw) -> bytes:
    buf = io.BytesIO(); render(*a, **kw).save(buf, "JPEG", quality=92); return buf.getvalue()
