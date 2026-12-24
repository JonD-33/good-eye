"""Good Eye Auto: picks gentle fixes for each photo and says what it did and why."""
from __future__ import annotations
from dataclasses import dataclass, field
import math
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance
from .metrics import horizon_tilt, _small

STRENGTH = {"Subtle": 0.5, "Natural": 1.0, "Bold": 1.5}


@dataclass
class Settings:
    light: float | None = None      # stops; None means Good Eye Auto picks it
    warmth: float | None = None     # -1..1
    contrast: float | None = None   # 0.8..1.4
    sharpen: float | None = None    # 0..2
    straighten: bool = True
    strength: str = "Natural"
    manual: bool = False            # True: use the values as set (None means leave it), no auto picks
    saturation: float = 1.0         # 0 (grey) .. 2
    shadows: float = 0.0            # -1..1, lifts or deepens the dark parts
    highlights: float = 0.0         # -1..1, brightens or pulls back the bright parts
    whites: float = 0.0             # -1..1, moves the brightest point
    blacks: float = 0.0             # -1..1, moves the darkest point
    clarity: float = 0.0            # -1..1, punch in edges and texture
    vibrance: float = 0.0           # -1..1, boosts dull colours more than strong ones


@dataclass
class Result:
    image: Image.Image
    changes: list = field(default_factory=list)   # (what, why)


def _auto(a: np.ndarray) -> Settings:
    g = (a[..., 0] * .299 + a[..., 1] * .587 + a[..., 2] * .114) / 255
    mean = float(g.mean())
    light = float(np.clip(math.log2(0.46 / max(mean, 0.02)), -1.0, 1.0))
    r, b = float(a[..., 0].mean()), float(a[..., 2].mean())
    warmth = float(np.clip((r - b) / 255 * -1.5, -0.6, 0.6))
    spread = float(np.percentile(g, 95) - np.percentile(g, 5))
    contrast = float(np.clip(1 + (0.7 - spread) * 0.6, 0.9, 1.3))
    return Settings(light=light, warmth=warmth, contrast=contrast, sharpen=0.8)


def polish(im: Image.Image, s: Settings | None = None, preview: Image.Image | None = None) -> Result:
    """Polish a photo. `preview` is an optional small copy of it, used to decide the changes quickly."""
    s = s or Settings()
    small = _small(preview if preview is not None else im)
    auto = Settings(light=0.0, warmth=0.0, contrast=1.0, sharpen=0.0) if s.manual else _auto(small)
    k = 1.0 if s.manual else STRENGTH.get(s.strength, 1.0)
    light = auto.light if s.light is None else s.light
    warmth = auto.warmth if s.warmth is None else s.warmth
    contrast = auto.contrast if s.contrast is None else s.contrast
    sharpen = auto.sharpen if s.sharpen is None else s.sharpen
    changes = []
    out = im.convert("RGB")
    if s.straighten:
        tilt = horizon_tilt(small)
        if 0.5 <= abs(tilt) <= 10:
            out = _straighten(out, tilt)
            changes.append((f"Straightened {abs(tilt):.1f}°", "the horizon was tilted"))
    # light, warmth and contrast are one lookup table per colour, applied in a single fast pass
    gain = [1.0, 1.0, 1.0]
    if abs(light) > 0.05:
        gain = [g * 2 ** (light * k) for g in gain]
        changes.append((f"{'Brightened' if light > 0 else 'Darkened'} {light * k:+.1f} stop",
                        "the photo was dark overall" if light > 0 else "the photo was too bright"))
    if abs(warmth) > 0.05:
        w = warmth * k
        gain[0] *= 1 + w * 0.12; gain[2] *= 1 - w * 0.12
        changes.append((f"{'Warmed' if w > 0 else 'Cooled'}", "the colours leaned blue" if w > 0 else "the colours leaned yellow"))
    c = 1 + (contrast - 1) * k
    if abs(c - 1) > 0.02:
        changes.append((f"Contrast {c:.2f}x", "the photo looked flat" if c > 1 else "the photo was harsh"))
    else:
        c = 1.0
    x = np.arange(256, dtype=np.float32)
    tone = x.copy()
    if abs(s.shadows) > 0.01:          # most change in the dark end, none at white
        tone = tone + s.shadows * 60 * (1 - x / 255) ** 2 * (x / 255) ** 0.5
        changes.append((f"Shadows {s.shadows * 100:+.0f}", "set by you"))
    if abs(s.highlights) > 0.01:       # most change in the bright end, none at black
        tone = tone + s.highlights * 60 * (x / 255) ** 2 * (1 - x / 255) ** 0.5
        changes.append((f"Highlights {s.highlights * 100:+.0f}", "set by you"))
    if abs(s.blacks) > 0.01 or abs(s.whites) > 0.01:   # move the end points, keep the middle
        lo, hi = s.blacks * 40, 255 + s.whites * 40         # + lifts the darkest point, - deepens it
        tone = lo + (tone / 255) * (hi - lo)
        if abs(s.whites) > 0.01:
            changes.append((f"Whites {s.whites * 100:+.0f}", "set by you"))
        if abs(s.blacks) > 0.01:
            changes.append((f"Blacks {s.blacks * 100:+.0f}", "set by you"))
    tone = np.clip(tone, 0, 255)
    lut = np.concatenate([np.clip((np.interp(np.clip(x * g, 0, 255), x, tone) - 128) * c + 128, 0, 255)
                          for g in gain]).astype(np.uint8)
    out = out.point(lut.tolist())
    if abs(s.vibrance) > 0.01:
        a = np.asarray(out, np.float32)
        mx, mn = a.max(2, keepdims=True), a.min(2, keepdims=True)
        sat = (mx - mn) / (mx + 1e-3)
        gray = a.mean(2, keepdims=True)
        amt = s.vibrance * (1 - sat) * 0.9               # quiet colours move most, strong ones barely
        out = Image.fromarray(np.clip(gray + (a - gray) * (1 + amt), 0, 255).astype(np.uint8))
        changes.append((f"Vibrance {s.vibrance * 100:+.0f}", "set by you"))
    if abs(s.clarity) > 0.01:
        if s.clarity > 0:
            out = out.filter(ImageFilter.UnsharpMask(radius=max(8, out.width // 120), percent=int(60 * s.clarity), threshold=2))
        else:
            out = Image.blend(out, out.filter(ImageFilter.GaussianBlur(max(2, out.width // 400))), -s.clarity * 0.6)
        changes.append((f"Clarity {s.clarity * 100:+.0f}", "set by you"))
    if abs(s.saturation - 1) > 0.01:
        out = ImageEnhance.Color(out).enhance(s.saturation)
        changes.append((f"Saturation {(s.saturation - 1) * 100:+.0f}", "set by you"))
    if sharpen > 0:
        out = out.filter(ImageFilter.UnsharpMask(radius=1.6, percent=int(60 * sharpen * k), threshold=3))
    if s.manual:
        changes = [(what, why if why == "the horizon was tilted" else "set by you") for what, why in changes]
    return Result(out, changes)


def _straighten(im: Image.Image, tilt: float) -> Image.Image:
    w, h = im.size
    rot = im.rotate(-tilt, resample=Image.BICUBIC, expand=False)
    t = math.radians(abs(tilt))
    # largest centred crop with no empty corners
    cw = int((w * math.cos(t) - h * math.sin(t)) * 0.98)
    ch = int((h * math.cos(t) - w * math.sin(t)) * 0.98)
    cw, ch = max(cw, w // 2), max(ch, h // 2)
    l, tp = (w - cw) // 2, (h - ch) // 2
    return rot.crop((l, tp, l + cw, tp + ch))
