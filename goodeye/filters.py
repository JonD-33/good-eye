"""Optional filter looks, put on after the polish. Every photo starts on None."""
from __future__ import annotations
import numpy as np
from PIL import Image

DEFAULT = "None"


def _lum(a): return (a[..., 0] * .299 + a[..., 1] * .587 + a[..., 2] * .114)[..., None]
def _sat(a, s): L = _lum(a); return L + (a - L) * s
def _con(a, c, mid=128.0): return (a - mid) * c + mid


def _vivid(a): return _con(_sat(a, 1.45), 1.12)
def _golden(a):
    a = a.copy(); a[..., 0] = a[..., 0] * 1.08 + 14; a[..., 1] += 6; a[..., 2] *= .78
    return _sat(a, 1.08)
def _film(a):
    a = _con(_sat(a, .82), .86) + 14; L = _lum(a) / 255
    return a + (1 - L) * np.array([-6, 10, 8]) + L * np.array([10, 4, -8])
def _cool(a):
    a = a.copy(); a[..., 0] *= .86; a[..., 1] = a[..., 1] * .98 + 4; a[..., 2] = a[..., 2] * 1.06 + 18
    return a
def _mono(a): return np.repeat(_con(_lum(a), 1.18), 3, 2)
def _fade(a): return _con(_sat(a, .7), .72) + 26
def _dusk(a):
    L = _lum(a) / 255; tint = np.array([70, 40, 130]) * (1 - L) + np.array([255, 140, 170]) * L
    return a * .72 + tint * .28


LOOKS = {"None": None, "Vivid": _vivid, "Golden": _golden, "Film": _film, "Cool": _cool,
         "Mono": _mono, "Fade": _fade, "Dusk": _dusk}


def apply(im: Image.Image, name: str = DEFAULT, strength: float = 0.7) -> Image.Image:
    fn = LOOKS.get(name)
    if fn is None or strength <= 0:
        return im
    a = np.asarray(im.convert("RGB"), dtype=np.float32)
    out = a * (1 - strength) + fn(a) * strength
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
