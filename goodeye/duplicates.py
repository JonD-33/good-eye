"""Near-same shots: finds bursts and keeps the sharpest one (the blink and blur check)."""
from __future__ import annotations
import numpy as np
from PIL import Image
from .metrics import _small, sharpness


def dhash(im: Image.Image, size: int = 8) -> int:
    g = np.asarray(im.convert("L").resize((size + 1, size), Image.LANCZOS), dtype=np.int16)
    bits = (g[:, 1:] > g[:, :-1]).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def distance(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def bursts(images: list[Image.Image], max_dist: int = 10) -> list[list[int]]:
    """Groups of indexes whose pictures are near-same. Singles are left out."""
    hashes = [dhash(im) for im in images]
    groups, used = [], set()
    for i in range(len(images)):
        if i in used:
            continue
        g = [i] + [j for j in range(i + 1, len(images)) if j not in used and distance(hashes[i], hashes[j]) <= max_dist]
        used.update(g)
        if len(g) > 1:
            groups.append(g)
    return groups


def keep_best(images: list[Image.Image], group: list[int]) -> int:
    """The sharpest shot in a burst. (An eyes-open check joins this once a face model is added.)"""
    return max(group, key=lambda i: sharpness(_small(images[i])))
