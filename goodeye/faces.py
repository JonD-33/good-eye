"""Finds faces, eyes and smiles with OpenCV's Haar pattern files, read by plain numpy (no OpenCV needed).

Only where things are: nothing here works out who anyone is, and it all runs on the device.
"""
from __future__ import annotations
import os
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
import numpy as np
from PIL import Image

HERE = os.path.join(os.path.dirname(__file__), "faces_data")


class Cascade:
    """One Haar cascade: stages of one-split checks on rectangle sums, run on many windows at once."""

    def __init__(self, path):
        c = ET.parse(path).getroot().find("cascade")
        self.w, self.h = int(c.find("width").text), int(c.find("height").text)
        feats = []
        for f in c.find("features"):
            rs = [list(map(float, r.text.split())) for r in f.find("rects")]
            t = f.find("tilted")
            if t is not None and t.text.strip() == "1":
                rs = None                      # tilted features are skipped (smile file only, a few of them)
            feats.append(rs)
        self.stages = []
        for s in c.find("stages"):
            thr = float(s.find("stageThreshold").text)
            rects, wts, nthr, left, right, fidx = [], [], [], [], [], []
            for wc in s.find("weakClassifiers"):
                n = wc.find("internalNodes").text.split()
                lv = list(map(float, wc.find("leafValues").text.split()))
                fi = int(n[2])
                rs = feats[fi]
                if rs is None:                 # a skipped feature counts as half way between its two answers
                    thr -= 0.0
                    rs = [[0, 0, 1, 1, 0.0]]
                rr = (rs + [[0, 0, 0, 0, 0.0]] * 3)[:3]
                rects.append([r[:4] for r in rr]); wts.append([r[4] for r in rr])
                nthr.append(float(n[3])); left.append(lv[0]); right.append(lv[1])
            self.stages.append(dict(thr=thr, rects=np.array(rects, np.int64), wts=np.array(wts, np.float64),
                                    nthr=np.array(nthr), left=np.array(left), right=np.array(right)))

    def run(self, g, step=2, scale=1.15, min_side=None, max_side=None):
        """All window boxes (x, y, w, h) in g (gray float array) that pass every stage."""
        out = []
        H, W = g.shape
        f = 1.0
        if min_side:
            f = max(1.0, min_side / self.w)
        while True:
            sw, sh = int(round(W / f)), int(round(H / f))
            if sw < self.w + 1 or sh < self.h + 1:
                break
            if max_side and self.w * f > max_side:
                break
            gi = np.asarray(Image.fromarray(g.astype(np.float32)).resize((sw, sh), Image.BILINEAR), np.float64)
            out += [(x * f, y * f, self.w * f, self.h * f) for x, y in self._level(gi, step)]
            f *= scale
        return out

    def _level(self, g, step):
        H, W = g.shape
        ii = np.zeros((H + 1, W + 1)); ii[1:, 1:] = g.cumsum(0).cumsum(1)
        sq = np.zeros((H + 1, W + 1)); sq[1:, 1:] = (g * g).cumsum(0).cumsum(1)
        S = W + 1
        ys, xs = np.mgrid[0:H - self.h:step, 0:W - self.w:step]
        base = (ys * S + xs).ravel()
        if not len(base):
            return []
        fi, fs = ii.ravel(), sq.ravel()
        # variance normalisation over the window less a 1-pixel edge, as OpenCV does
        a = (self.w - 2) * (self.h - 2)
        p0, p1, p2, p3 = S + 1, S + self.w - 1, (self.h - 1) * S + 1, (self.h - 1) * S + self.w - 1
        s = fi[base + p3] - fi[base + p1] - fi[base + p2] + fi[base + p0]
        q = fs[base + p3] - fs[base + p1] - fs[base + p2] + fs[base + p0]
        nf = a * q - s * s
        nf = np.where(nf > 0, np.sqrt(np.maximum(nf, 0)), 1.0)
        ny, nx = ys.shape
        nfg = nf.reshape(ny, nx)
        alive = nfg > 6.0 * a      # nf is the window area times its spread of light; flat patches hold no face
        stages = self.stages
        for k, st in enumerate(stages[:2]):        # the first stages see every window: use strided views
            tot = np.zeros((ny, nx))
            for (r, wt, t, lf, rt) in zip(st["rects"], st["wts"], st["nthr"], st["left"], st["right"]):
                v = np.zeros((ny, nx))
                for (x, y, w, h), q in zip(r, wt):
                    if q == 0:
                        continue
                    def at(yy, xx):
                        return ii[yy: yy + (ny - 1) * step + 1: step, xx: xx + (nx - 1) * step + 1: step]
                    v += q * (at(y + h, x + w) - at(y, x + w) - at(y + h, x) + at(y, x))
                tot += np.where(v / nfg < t, lf, rt)
            alive &= tot >= st["thr"] - 1e-6
        keep = np.flatnonzero(alive.ravel())
        if not len(keep):
            return []
        for st in stages[2:]:
            b = base[keep][:, None, None]
            r = st["rects"]
            x, y, w, h = r[..., 0], r[..., 1], r[..., 2], r[..., 3]
            tl, tr = y * S + x, y * S + x + w
            bl, br = (y + h) * S + x, (y + h) * S + x + w
            rs = fi[b + br] - fi[b + tr] - fi[b + bl] + fi[b + tl]           # windows x checks x rects
            val = (rs * st["wts"]).sum(-1) / nf[keep][:, None]
            score = np.where(val < st["nthr"], st["left"], st["right"]).sum(-1)
            keep = keep[score >= st["thr"] - 1e-6]
            if not len(keep):
                return []
        b = base[keep]
        return list(zip((b % S).tolist(), (b // S).tolist()))


def group(boxes, min_hits=3, eps=0.2):
    """Merges overlapping hits into one box each; keeps clusters with at least min_hits hits."""
    clusters = []
    for bx in boxes:
        for c in clusters:
            m = c["box"]
            d = eps * (min(m[2], bx[2]) + min(m[3], bx[3])) * 0.5
            if all(abs(m[i] - bx[i]) <= d for i in (0, 1)) and abs(m[2] - bx[2]) <= d * 2:
                c["all"].append(bx); n = len(c["all"])
                c["box"] = tuple(np.mean(c["all"], 0)); break
        else:
            clusters.append(dict(box=bx, all=[bx]))
    out = [c for c in clusters if len(c["all"]) >= min_hits]
    out.sort(key=lambda c: -c["box"][2])
    res = []
    for c in out:                                  # drop a box that sits inside a bigger one
        x, y, w, h = c["box"]
        if any(x >= X - .1 * W and y >= Y - .1 * H and x + w <= X + W * 1.1 and y + h <= Y + H * 1.1 for X, Y, W, H, _ in res):
            continue
        res.append((x, y, w, h, len(c["all"])))
    return res


_CASCADES = {}


def _cascade(name):
    if name not in _CASCADES:
        _CASCADES[name] = Cascade(os.path.join(HERE, f"haarcascade_{name}.xml"))
    return _CASCADES[name]


@dataclass
class Face:
    box: tuple                     # x, y, w, h in the photo's pixels (the copy that was searched)
    eyes: int = 0                  # open eyes found (0 to 2)
    smile: bool = False
    facing: bool = False           # both eyes, level and either side of the middle
    cut: bool = False              # touching the edge of the frame
    sharp: float = 0.0             # detail in the face, compared with the whole photo (1 = the same)


@dataclass
class People:
    faces: list = field(default_factory=list)
    width: int = 0
    height: int = 0


def _detail(g):
    if g.shape[0] < 4 or g.shape[1] < 4:
        return 0.0
    lap = 4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    return float(lap.var())


def find_people(im: Image.Image, side=512) -> People:
    """Faces in the photo with their eyes, smiles, facing, edge and focus checks."""
    small = im.copy(); small.thumbnail((side, side))
    g = np.asarray(small.convert("L"), np.float64)
    H, W = g.shape
    k = im.width / W                                    # small-copy pixels to full-photo pixels
    hits = _cascade("frontalface_default").run(g, step=2, scale=1.2, min_side=max(24, min(W, H) * 0.08))
    whole = _detail(g) + 1e-6
    out = People(width=W, height=H)
    for x, y, w, h, n in group(hits, min_hits=2)[:8]:        # the 8 biggest faces are plenty
        f = Face(box=(x, y, w, h))
        x0, y0, x1, y1 = int(x), int(y), int(x + w), int(y + h)
        f.sharp = _detail(g[max(0, y0):y1, max(0, x0):x1]) / whole
        m = 0.02 * max(W, H)
        f.cut = x < m or y < m or x + w > W - m or y + h > H - m
        # eyes and smile from the full photo, with the face scaled to 128 pixels across
        crop = im.crop((int(x * k), int(y * k), int((x + w) * k), int((y + h) * k))).convert("L")
        crop = crop.resize((128, max(1, int(128 * crop.height / max(1, crop.width)))), Image.BILINEAR)
        fg = np.asarray(crop, np.float64)
        fw = fg.shape[1]
        top = fg[int(fg.shape[0] * 0.12): int(fg.shape[0] * 0.6)]
        eyes = group(_cascade("eye").run(top, step=1, scale=1.1, min_side=fw * 0.14, max_side=fw * 0.42),
                     min_hits=2, eps=0.3)
        left = [e for e in eyes if e[0] + e[2] / 2 < fw / 2]
        right = [e for e in eyes if e[0] + e[2] / 2 >= fw / 2]
        f.eyes = int(bool(left)) + int(bool(right))
        if left and right:
            ay, by = left[0][1] + left[0][3] / 2, right[0][1] + right[0][3] / 2
            f.facing = abs(ay - by) < fw * 0.1
        low = fg[int(fg.shape[0] * 0.55):]
        sm = group(_cascade("smile").run(low, step=1, scale=1.1, min_side=fw * 0.3, max_side=fw * 0.8),
                   min_hits=6, eps=0.3)
        f.smile = bool(sm)
        out.faces.append(f)
    return out
