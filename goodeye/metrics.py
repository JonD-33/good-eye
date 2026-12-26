"""Photo ratings: sharpness, exposure, level horizon and composition.

Every rating is 0 to 100. Images are scored on a small copy (512 px long side)
so it stays quick on a phone.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import math
import numpy as np
from PIL import Image, ImageFilter

PHI = (math.sqrt(5) - 1) / 2  # 0.618


def _small(im: Image.Image, side=512) -> np.ndarray:
    im = im.copy(); im.thumbnail((side, side))
    return np.asarray(im.convert("RGB"), dtype=np.float32)


def _gray(a): return a[..., 0] * .299 + a[..., 1] * .587 + a[..., 2] * .114


def sharpness(a: np.ndarray) -> float:
    g = _gray(a)
    lap = (-4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:])
    v = float(lap.var())
    return float(np.clip(100 * (1 - math.exp(-v / 180.0)), 0, 100))


def exposure(a: np.ndarray) -> float:
    g = _gray(a) / 255.0
    mean = float(g.mean())
    clip_hi = float((g > 0.98).mean()); clip_lo = float((g < 0.02).mean())
    spread = float(np.percentile(g, 95) - np.percentile(g, 5))
    s = 100 - abs(mean - 0.48) * 140 - (clip_hi + clip_lo) * 250 + (spread - 0.5) * 40
    return float(np.clip(s, 0, 100))


def horizon_fit(a: np.ndarray):
    """The horizon line as (tilt in degrees, y at the left edge, y at the right edge, how strong), with y in
    0 to 1 of the height, or None when there's no clear line. Tilt is positive when rotated counter-clockwise.

    Finds the strongest top-to-bottom change in each column, then fits a straight line
    through those points and keeps it only when they line up well.
    """
    gi = Image.fromarray(np.clip(_gray(a), 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.5))
    g = np.asarray(gi, dtype=np.float32)
    gy = np.abs(g[2:, :] - g[:-2, :])
    h, w = gy.shape
    m = max(2, h // 20)
    gy = gy[m:h - m, m:w - m]
    rows = gy.argmax(0).astype(np.float32); strength = gy.max(0)
    xs = np.arange(len(rows), dtype=np.float32)
    keep = strength >= np.percentile(strength, 40) * 0.9
    if keep.sum() < len(rows) * 0.3 or strength.max() < 8:
        return None
    x, y = xs[keep], rows[keep]
    for _ in range(3):  # refit without outliers (a sun, a tree) so the long line wins
        slope, icpt = np.polyfit(x, y, 1)
        resid = np.abs(y - (slope * x + icpt))
        good = resid <= max(2.0, float(np.percentile(resid, 60)))
        if good.sum() < len(rows) * 0.3:
            return None
        x, y = x[good], y[good]
    if np.median(resid) > 3 or len(x) < len(rows) * 0.3:
        return None
    tilt = -float(np.degrees(np.arctan(slope)))
    if abs(tilt) > 15:
        return None
    H = a.shape[0]; Wd = a.shape[1]
    yl = (icpt + slope * (0 - m) + m + 1) / H
    yr = (icpt + slope * (Wd - m) + m + 1) / H
    span = float(len(x)) / len(rows)
    return tilt, float(yl), float(yr), float(np.median(strength[keep])) * span


def horizon_tilt(a: np.ndarray) -> float:
    """Tilt in degrees of the horizon line (positive = rotated counter-clockwise, 0 if none)."""
    f = horizon_fit(a)
    return f[0] if f else 0.0


def level(a: np.ndarray) -> float:
    return float(np.clip(100 - abs(horizon_tilt(a)) * 12, 0, 100))


def subject_point(a: np.ndarray) -> tuple[float, float]:
    """Where the eye goes: a weighted centre of detail and colour contrast (0..1, 0..1)."""
    g = _gray(a)
    gy, gx = np.gradient(g)
    detail = np.hypot(gx, gy)
    mean = a.reshape(-1, 3).mean(0)
    contrast = np.linalg.norm(a - mean, axis=2)
    w = detail / (detail.mean() + 1e-6) + contrast / (contrast.mean() + 1e-6)
    w = np.where(w > np.percentile(w, 93), w, 0)
    h, wd = w.shape
    ys, xs = np.mgrid[0:h, 0:wd]
    tot = w.sum() + 1e-6
    return float((xs * w).sum() / tot / wd), float((ys * w).sum() / tot / h)


def subject_strength(im: Image.Image) -> float:
    """0 to 1: how much there is to compose with. The picture is smoothed so fine texture (a wall, carpet,
    grain) falls away, then the strong edges left are counted: a plain wall, sky, floor or a blurred shot
    has almost none, so its framing earns no points. 1 means a clear subject."""
    from PIL import ImageFilter
    if is_blurry(im):                    # a blurred shot: there's something there, but nothing sharp to frame
        return 0.0
    s = im.copy(); s.thumbnail((256, 256))
    g = np.asarray(s.convert("L").filter(ImageFilter.GaussianBlur(2)), dtype=np.float32)
    gy, gx = np.gradient(g)
    dens = float((np.hypot(gx, gy) > 6).mean())
    return float(np.clip((dens - 0.015) / 0.02, 0, 1))


def is_blurry(im: Image.Image) -> bool:
    """True when the photo has clear shapes but every edge is smeared (out of focus or shaken). At each of the
    photo's strongest edges, seen from afar (a quarter-size copy), it checks how steep the same edge is close
    up: in a sharp photo it's steeper close up, in a blurred one the edge has spread out. Photos with no strong
    shapes at all (a plain sky or wall) are not called blurry."""
    a = im.copy(); a.thumbnail((512, 512))
    g1 = np.asarray(a.convert("L"), dtype=np.float32)
    gy, gx = np.gradient(g1); near = np.hypot(gx, gy)
    b = a.copy(); b.thumbnail((128, 128))
    g2 = np.asarray(b.convert("L"), dtype=np.float32)
    gy, gx = np.gradient(g2); far = np.hypot(gx, gy)
    if float(np.sort(far.ravel())[-max(1, far.size // 100):].mean()) <= 8:
        return False
    up = np.asarray(Image.fromarray(far).resize(a.size, Image.BILINEAR), dtype=np.float32)
    strong = up > np.percentile(up, 95)
    steep = np.asarray(Image.fromarray(near).filter(ImageFilter.MaxFilter(9)), dtype=np.float32)
    return float(np.median(steep[strong] / (up[strong] + 1e-6))) < 1.15


def _closest(p, lines):
    return min(abs(p - l) for l in lines)


GOLDEN_NEAR = 0.05      # the subject must sit this close to the golden spiral's eye for the spiral to count


def composition(a: np.ndarray, point=None) -> dict:
    """Where the subject sits. `point` is the subject when it's known (the biggest face), else a guess from
    detail and colour. The golden spiral only counts when the subject sits right at its eye (FJ, Dec 26: a
    spiral whose eye lands on the gym equipment beside you isn't a golden spiral); otherwise it's the thirds
    or the centre, whichever is closer."""
    x, y = point if point is not None else subject_point(a)
    thirds = math.hypot(_closest(x, (1/3, 2/3)), _closest(y, (1/3, 2/3)))
    golden = math.hypot(_closest(x, (1 - PHI, PHI)), _closest(y, (1 - PHI, PHI)))
    centre = math.hypot(x - .5, y - .5)
    on_golden = golden < GOLDEN_NEAR and golden <= min(thirds, centre * 1.3)
    best = min(thirds, centre * 1.3, golden if on_golden else 9)
    score = float(np.clip(100 - best * 260, 0, 100))
    kind = "golden" if on_golden else ("thirds" if thirds <= centre * 1.3 else "centre")
    return {"point": (x, y), "on_thirds": thirds < 0.06, "on_golden_ratio": on_golden,
            "score": score, "kind": kind}


@dataclass
class Rating:
    sharpness: float
    exposure: float
    level: float
    composition: float
    on_thirds: bool
    on_golden_ratio: bool
    tilt: float
    golden_hour: bool | None = None
    light_bonus: float = 0.0
    notes: list = field(default_factory=list)
    technical: float | None = None      # the wider grading (see grading.py); None when not graded
    color: float | None = None
    finds: list = field(default_factory=list)      # things that earned bonus points
    problems: list = field(default_factory=list)   # what held it back, worst first
    placement: str | None = None                   # golden, thirds or centre: the strong spot the subject is nearest
    dull: str | None = None                        # screen, clutter or plain: framing earns half, never points off
    subject: float = 1.0                           # 0 to 1, how much there is to compose with (subject_strength)
    sky: float = 0.0                               # 0 to 1, how good the sky is in a mostly-sky photo
    taken_hour: int | None = None                  # the hour the photo says it was taken, if it says
    guide_geo: list = field(default_factory=list)  # where each framing guide would go (see guides.py)

    @property
    def guides(self) -> list:
        """The framing guides to draw on the card: one for each framing bonus this photo earned."""
        from . import guides
        return guides.earned(self.guide_geo, self.parts)

    # The score is out of 100: up to 60 points for how well the photo is taken (sharp focus, exposure,
    # clean detail, a level horizon, true colour), plus up to 40 for how you shot it. Those 40 are the
    # card's "BONUS +N": every one has a name (rule of thirds, leading lines, golden hour...) and the
    # parts always add up to N. Nothing ever takes points away.
    WEIGHTS = {"sharpness": 15, "exposure": 15, "level": 10, "technical": 15, "color": 5}
    MAX_BONUS = 40
    PENALTY = {"blink": 12, "face cut": 6, "face focus": 8}

    @property
    def parts(self) -> list:
        """(points, name) for how you shot it, biggest first. They add up to `bonus`."""
        from .grading import (COMPOSITION_FINDS, EXTRA_FINDS, PLACEMENT, COMPOSITION_CAP, EXTRA_CAP,
                              CARD_NAME, capped)
        frac = max(0.0, min(100.0, self.composition)) / 100
        kind = self.placement or ("golden" if self.on_golden_ratio else "thirds" if self.on_thirds else "centre")
        name, top = PLACEMENT[kind]
        if frac >= 0.6:
            place = (int(round(top * frac)), name)
        else:                                      # not quite on a strong spot, but close
            place = (int(round(20 * frac)), "near a strong spot")
        if self.dull:                              # a plain scene: framing earns half (fewer points, never points off)
            place = (int(round(place[0] * 0.5)), place[1])
        # framing points only when there's a real subject at that spot; nothing to compose with earns none
        place = (int(round(place[0] * self.subject)), place[1])
        comp = [place] + ([(v, CARD_NAME[f]) for f, v in COMPOSITION_FINDS.items() if f in self.finds]
                          if self.subject >= 0.5 else [])
        found = set(self.finds) | ({"Golden hour light"} if self.golden_hour else set())
        # one bonus for having a clear subject, whatever it is: a person, a pet, a building or a view. A photo
        # without people isn't quietly worth less (FJ, Dec 26). Smile and eyes on camera stay extras for people.
        if "People" in found or (self.subject >= 0.8 and not self.dull):
            found.add("Clear subject")
        found.discard("People")
        if self.subject < 0.5:                     # little or nothing to look at: not scenery, a sunset or a backlit subject
            found -= {"Scenery", "Sunset", "Rainbow", "Full moon", "Backlight", "Side light"}
        def name(f):
            if f == "Sunset":                      # the photo's own time tells sunrise from sunset; none: golden hour
                h = self.taken_hour
                return "golden hour" if h is None else ("sunrise" if h < 12 else "sunset")
            return CARD_NAME[f]

        def value(f, v):
            return max(3, int(round(v * self.sky))) if f == "Beautiful sky" else v
        what = ("Clear subject", "Scenery")
        if self.taken_hour is None and "Sunset" in found:
            found.discard("Golden hour light")     # one golden hour line, not two
        extra = [(value(f, v), name(f)) for f, v in EXTRA_FINDS.items() if f in found and f not in what]
        subject = [(value(f, v), name(f)) for f, v in EXTRA_FINDS.items() if f in found and f in what]
        out = capped([p for p in comp if p[0] > 0], COMPOSITION_CAP) + capped(extra, EXTRA_CAP) + \
            capped(subject, 8)                     # a clear subject or scenery: what the photo is of
        return sorted(capped(out, self.MAX_BONUS), key=lambda t: -t[0])   # up to 40 in all

    @property
    def minus(self) -> list:
        """Always empty: Good Eye never takes points off a photo. It only gives points for what it can rate as
        good, so a photo without those simply earns fewer."""
        return []

    @property
    def bonus(self) -> int:
        return int(sum(p for p, _ in self.parts))

    @property
    def points(self) -> dict:
        """Where the score comes from, part by part (adds up to the score before rounding)."""
        tech = 100.0 if self.technical is None else self.technical
        col = 70.0 if self.color is None else self.color
        vals = {"sharpness": self.sharpness, "exposure": self.exposure, "level": self.level,
                "technical": tech, "color": col}
        out = {k: self.WEIGHTS[k] * max(0.0, min(100.0, v)) / 100 for k, v in vals.items()}
        out["bonus"] = float(self.bonus)
        out["penalty"] = -float(sum(p for p, _ in self.minus))
        return out

    @property
    def taken_well(self) -> int:
        """The 60 points for how well the photo is taken, rounded."""
        p = self.points
        return int(round(sum(v for k, v in p.items() if k not in ("bonus", "penalty"))))

    @property
    def score(self) -> int:
        """Whole points: how well it's taken, plus every bonus part. Nothing is ever taken off."""
        return int(max(0, min(100, self.taken_well + self.bonus)))


def rate(im: Image.Image, golden_hour: bool | None = None, sun_elevation: float | None = None,
         wide: bool = True, people=None) -> Rating:
    """Scores a photo. `wide` adds the wider grading: composition finds, technical checks, colour and bonuses."""
    a = _small(im)
    face = None                       # a face, when there is one, is the subject
    fs = getattr(people, "faces", None) if people is not None else None
    if fs and getattr(people, "width", 0) and getattr(people, "height", 0):
        f = max(fs, key=lambda f: f.box[2] * f.box[3])
        fx, fy, fw, fh = f.box
        face = ((fx + fw / 2) / people.width, (fy + fh / 2) / people.height)
    comp = composition(a, face)
    r = Rating(sharpness=sharpness(a), exposure=exposure(a), level=level(a),
               composition=comp["score"], on_thirds=comp["on_thirds"],
               on_golden_ratio=comp["on_golden_ratio"], tilt=horizon_tilt(a), golden_hour=golden_hour)
    r.placement = comp["kind"]
    r.subject = subject_strength(im)
    if golden_hour:
        r.light_bonus = 6.0
        r.notes.append("Golden hour light")
    if wide:
        from .grading import grade
        g = grade(a, comp["point"], golden=golden_hour, sun_elev=sun_elevation, sharp=r.sharpness, people=people)
        r.technical, r.color, r.finds, r.problems = g.technical, g.color, g.finds, g.problems
        r.dull = g.dull
        r.sky = g.sky
        x, y = comp["point"]
        ex = PHI if abs(x - PHI) < abs(x - (1 - PHI)) else 1 - PHI      # the golden point nearest the subject
        ey = PHI if abs(y - PHI) < abs(y - (1 - PHI)) else 1 - PHI
        tx = 2 / 3 if abs(x - 2 / 3) < abs(x - 1 / 3) else 1 / 3
        ty = 2 / 3 if abs(y - 2 / 3) < abs(y - 1 / 3) else 1 / 3
        r.guide_geo = [dict(name="golden spiral", eye=(ex, ey)), dict(name="rule of thirds", dot=(tx, ty)),
                       dict(name="balanced center")]
        r.guide_geo += list(g.details.get("guides", []))
        hz = horizon_fit(a)
        if hz and abs(hz[0]) <= 0.5 and hz[3] >= 14 and 0.15 < (hz[1] + hz[2]) / 2 < 0.85 \
                and "Natural frame" not in r.finds:      # a frame's straight top edge isn't a horizon
            r.finds = list(r.finds) + ["Level horizon"]     # a clear, straight horizon across the photo
            r.guide_geo.append(dict(name="level horizon", y0=hz[1], y1=hz[2]))
        if r.on_golden_ratio:
            r.notes.append("Subject on the golden ratio")
        elif r.on_thirds:
            r.notes.append("Subject on a third line")
        if abs(r.tilt) <= 0.5 and r.level >= 95:
            r.notes.append("Level horizon")
        r.notes += [f for f in g.finds if f not in r.notes]
    return r
