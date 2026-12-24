"""Near-same shots: finds bursts and marks the best one (eyes open, smiles, then sharpness)."""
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


def keep_best(images: list[Image.Image], group: list[int], people: list | None = None) -> int:
    """The best shot in a burst: fewest closed eyes first, then the most smiles, then the sharpest."""
    def key(i):
        p = people[i] if people else None
        blinks = sum(1 for f in p.faces if f.eyes == 0) if p else 0
        smiles = sum(1 for f in p.faces if f.smile) if p else 0
        return (-blinks, smiles, sharpness(_small(images[i])))
    return max(group, key=key)
