"""The wider grading: what a photographer looks at beyond sharpness, light, level and the thirds.

Every check works on the small copy (about 512 px) with numpy alone, so it runs on a phone.
Each one gives a score or a find, a short reason, and a tip for next time. Finds that make a
photo special earn bonus points; problems lower the technical or colour score instead.
Faces, eyes and smiles need a face model and are not checked here yet.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
import numpy as np

# Points for how you shot it. Every point on a card has a name, and the parts add up to the
# "BONUS +N" total. Composition parts (with where the subject sits) are capped at 30; light, colour,
# people and rare finds at 10. The names on the left are the finds from grade(); CARD_NAME is how a
# part reads on a card.
COMPOSITION_FINDS = {
    "Leading lines": 6, "Symmetry": 5, "Natural frame": 4, "Layers of depth": 4,
    "Negative space": 4, "Subject fills the frame": 4, "More than one subject": 2,
    "Diagonal lines": 4, "Level horizon": 3,
}
EXTRA_FINDS = {
    "Golden hour light": 6, "Blue hour light": 5, "Sunset": 4, "Side light": 3, "Backlight": 3,
    "Color pop": 4, "Complementary colors": 3, "Vibrant color": 2,
    "Smile": 4, "Whole group": 4, "Looking at the camera": 3,
    "People": 8, "Clear subject": 8, "Scenery": 7, "Beautiful sky": 8, "Dramatic clouds": 4,
    "Full moon": 5, "Rainbow": 5,
}
PLACEMENT = {"golden": ("golden spiral", 10), "thirds": ("rule of thirds", 22), "centre": ("balanced center", 20)}
# the golden spiral now counts only with the subject right at its eye, and gives up to 10 (FJ, Dec 26)
COMPOSITION_CAP, EXTRA_CAP = 30, 10
CARD_NAME = {
    "Leading lines": "leading lines", "Symmetry": "symmetry", "Natural frame": "natural frame",
    "Layers of depth": "layers of depth", "Negative space": "negative space",
    "Subject fills the frame": "fills the frame", "More than one subject": "two subjects",
    "Diagonal lines": "diagonal lines", "Level horizon": "level horizon",
    "Golden hour light": "golden hour", "Blue hour light": "blue hour", "Sunset": "sunset",
    "Side light": "side light", "Backlight": "backlight", "Color pop": "color pop",
    "Complementary colors": "matching colors", "Vibrant color": "vibrant color",
    "Smile": "smile", "Whole group": "whole group", "Looking at the camera": "eyes on camera",
    "People": "people", "Clear subject": "clear subject", "Scenery": "scenery", "Beautiful sky": "beautiful sky", "Dramatic clouds": "dramatic clouds",
    "Full moon": "full moon", "Rainbow": "rainbow",
}
BONUS = {**COMPOSITION_FINDS, **EXTRA_FINDS}       # every find and its points
POINTS = BONUS                                      # older name, used for the chips on an open card


# A plain scene (simple rules, no model) earns fewer bonus points for its framing. It is never shown as
# points off: Good Eye never tells anyone a photo shouldn't have been taken.
DULL = ("screen", "clutter", "plain")


def subject_interest(a, people=None):
    """What the photo is of, by simple cues. Returns (finds, dull_key):
    finds may hold "People" (faces found) or "Scenery" (sky over land, greenery, water);
    dull_key is "screen", "clutter" or "plain" for a low-interest shot, or None."""
    h, s, v = _hsv(a)
    H, W = v.shape
    g = _gray(a)
    gy, gx = np.gradient(g)
    mag = np.hypot(gx, gy)
    smooth = _blur(mag, 3) < 6
    finds = []
    faces = people is not None and getattr(people, "faces", None)
    if faces:
        finds.append("People")
    top = slice(0, H // 3)
    sky_blue = (h > 0.5) & (h < 0.72) & (s > 0.15) & (v > 0.35) & smooth
    sky_top = float(sky_blue[top].mean())
    top_rows = float(sky_blue[: max(2, H // 20)].mean())           # blue sky reaches the top edge
    ground = slice(H // 2, H)
    ground_detail = float(mag[ground].mean())
    green = float(((h > 0.17) & (h < 0.45) & (s > 0.25) & (v > 0.15)).mean())
    water = float(((h > 0.5) & (h < 0.66) & (s > 0.2) & (v > 0.25))[ground].mean())
    warm_sky = float((((h < 0.12) | (h > 0.95)) & (s > 0.3) & (v > 0.55) & smooth)[top].mean())
    outdoors = (sky_top > 0.45 and top_rows > 0.6 and ground_detail > 2.0) or green > 0.3 or \
               (sky_top > 0.35 and water > 0.25) or (warm_sky > 0.4 and float(s.mean()) > 0.35)
    if outdoors:
        finds.append("Scenery")
    if finds:
        return finds, None
    # nothing that draws the eye: a screen, clutter or a plain wall?
    sat = float(s.mean())
    bright = (v > 0.72) & (s < 0.2)
    near_bright = _blur(bright.astype(np.float32), 4) > 0.6
    text = float(((mag > 20) & near_bright).mean() / (near_bright.mean() + 1e-6))   # small sharp marks on white
    if float(bright.mean()) > 0.3 and sat < 0.15 and text > 0.01:
        return finds, "screen"
    busy = mag > 14
    cells = [float(busy[i * H // 3:(i + 1) * H // 3, j * W // 3:(j + 1) * W // 3].mean())
             for i in range(3) for j in range(3)]
    if sum(c > 0.1 for c in cells) >= 7 and sat < 0.35:            # busy all over, no clear subject
        return finds, "clutter"
    if float(mag.mean()) < 4.5 and sat < 0.3:
        return finds, "plain"
    return finds, None


def capped(parts, cap):
    """Keeps the biggest parts until the cap; the last one kept is cut so the total is exactly the cap."""
    out, total = [], 0
    for pts, name in sorted(parts, key=lambda t: -t[0]):
        if total >= cap:
            break
        pts = min(pts, cap - total)
        if pts > 0:
            out.append((pts, name)); total += pts
    return out


TIPS = {
    "clipping": "Tap the bright part of the screen before you shoot, so the sky keeps its detail.",
    "crushed": "Lighting the subject from the front, or tapping the shadows to focus, brings back dark detail.",
    "noise": "More light, or holding very still, keeps the photo clean of grain.",
    "cast": "Turning off colored lights or shooting near a window keeps colors true.",
    "motion": "A faster moment, or bracing against something, freezes the movement.",
    "glare": "Shading the lens with your hand, or stepping a little to the side, cuts glare.",
    "cut": "Leaving a little room around the subject keeps it whole in the frame.",
    "harsh": "Midday sun gives hard shadows; shade or early morning light is softer.",
    "dull": "A colorful subject or a bit of side light makes the colors stand out.",
    "garish": "Colors look strong already; a gentler filter, or none, will look more natural.",
    "lines": "Roads, rails or fences that run toward the subject lead the eye into the photo.",
    "fill": "Stepping closer so the subject fills more of the frame makes it stand out.",
    "blink": "Taking a few shots in a row gives you one with everyone's eyes open.",
    "face cut": "Stepping back a little keeps every face whole in the frame.",
    "face focus": "Tapping the face on the screen before you shoot keeps it sharp.",
}


@dataclass
class Grade:
    technical: float = 100.0              # 0-100: clipping, grain, colour cast, blur, glare, edges, harsh light
    color: float = 70.0                   # 0-100: how pleasing the colour is
    finds: list = field(default_factory=list)       # names from BONUS that this photo earned
    problems: list = field(default_factory=list)    # keys from TIPS, worst first
    details: dict = field(default_factory=dict)
    dull: str | None = None               # screen, clutter or plain: a low-interest photo (earns fewer points)
    sky: float = 0.0                      # 0 to 1: how much a mostly-sky photo's sky is worth looking at


# ---------- helpers ----------
def _gray(a): return a[..., 0] * .299 + a[..., 1] * .587 + a[..., 2] * .114


_HSV_CACHE = {}


def _hsv(a):
    """Hue (0..1), saturation and value (0..1) for an RGB float array 0..255. The last photo's
    answer is kept, because several checks ask about the same photo."""
    key = (id(a), a.shape, float(a[::17, ::17].sum()))
    if key in _HSV_CACHE:
        return _HSV_CACHE[key]
    _HSV_CACHE.clear()
    _HSV_CACHE[key] = out = _hsv_calc(a)
    return out


def _hsv_calc(a):
    x = a / 255.0
    mx = x.max(2); mn = x.min(2); d = mx - mn + 1e-6
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) / 6
    s = np.where(mx > 1e-6, (mx - mn) / (mx + 1e-6), 0)
    return h % 1.0, s, mx


def _blur(g, k=5):
    """Box blur (separable), keeps the shape."""
    k = max(1, k)
    c = np.cumsum(np.pad(g, ((k, k), (0, 0)), mode="edge"), 0)
    g = (c[2 * k:] - c[:-2 * k]) / (2 * k)
    c = np.cumsum(np.pad(g, ((0, 0), (k, k)), mode="edge"), 1)
    return (c[:, 2 * k:] - c[:, :-2 * k]) / (2 * k)


def saliency(a):
    """Where the eye goes: detail plus colour contrast, normalised to about 1 on average."""
    g = _gray(a)
    gy, gx = np.gradient(g)
    detail = np.hypot(gx, gy)
    mean = a.reshape(-1, 3).mean(0)
    contrast = np.linalg.norm(a - mean, axis=2)
    w = detail / (detail.mean() + 1e-6) + contrast / (contrast.mean() + 1e-6)
    return _blur(w, max(2, a.shape[1] // 64))


def _blobs(mask, cells=24):
    """Separate regions of a boolean mask, counted on a coarse grid. Returns their sizes (share of frame)."""
    h, w = mask.shape
    gh, gw = cells, max(1, int(cells * w / h))
    grid = np.zeros((gh, gw), bool)
    for i in range(gh):
        for j in range(gw):
            cell = mask[i * h // gh:(i + 1) * h // gh, j * w // gw:(j + 1) * w // gw]
            grid[i, j] = cell.size > 0 and cell.mean() > 0.35
    seen = np.zeros_like(grid); sizes = []
    for i in range(gh):
        for j in range(gw):
            if grid[i, j] and not seen[i, j]:
                stack = [(i, j)]; seen[i, j] = True; n = 0
                while stack:
                    y, x = stack.pop(); n += 1
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        yy, xx = y + dy, x + dx
                        if 0 <= yy < gh and 0 <= xx < gw and grid[yy, xx] and not seen[yy, xx]:
                            seen[yy, xx] = True; stack.append((yy, xx))
                sizes.append(n / (gh * gw))
    return sorted(sizes, reverse=True)


# ---------- composition ----------
def leading_lines(a, point=None, out=None):
    """Lines that run toward one spot in the frame (a road, rails, a fence). Each slanted edge
    votes for every place its line passes through; a strong shared spot means leading lines.
    With out (a dict), also says where to draw them: the shared spot and the lines running into it."""
    g = _blur(_gray(a), 1)
    gy, gx = np.gradient(g)
    mag = np.hypot(gx, gy)
    strong = mag > max(10.0, np.percentile(mag, 92))
    h, w = g.shape
    ys, xs = np.nonzero(strong)
    if len(xs) < 150:
        return 0.0
    tx, ty = -gy[strong], gx[strong]
    n = np.hypot(tx, ty) + 1e-6; tx, ty = tx / n, ty / n
    diag = (np.abs(tx) > 0.25) & (np.abs(ty) > 0.25)
    if diag.sum() < 80:
        return 0.0
    idx = np.nonzero(diag)[0]
    idx = idx[np.linspace(0, len(idx) - 1, min(500, len(idx))).astype(int)]
    cells = 16; votes = np.zeros((cells, cells))
    t = np.linspace(-1.5, 1.5, 90) * max(w, h)
    for i in idx:
        px = xs[i] + t * tx[i]; py = ys[i] + t * ty[i]
        ok = (px >= 0) & (px < w) & (py >= 0) & (py < h) & (np.abs(t) > 0.18 * max(w, h))   # far from the edge itself
        cx = (px[ok] / w * cells).astype(int); cy = (py[ok] / h * cells).astype(int)
        hit = np.zeros((cells, cells), bool); hit[cy, cx] = True
        votes += hit
    best = votes.max() / len(idx)
    if out is not None:
        cy, cx = np.unravel_index(int(votes.argmax()), votes.shape)
        vx, vy = (cx + 0.5) / cells * w, (cy + 0.5) / cells * h
        px, py, ux, uy = xs[idx], ys[idx], tx[idx], ty[idx]
        off = np.abs((vx - px) * uy - (vy - py) * ux)            # how far each edge's line passes from the spot
        far = np.hypot(px - vx, py - vy) > 0.15 * max(w, h)
        ok = (off < 0.06 * max(w, h)) & far
        rays = []
        if ok.sum() >= 10:
            ang = np.degrees(np.arctan2(py[ok] - vy, px[ok] - vx)) % 360
            hist = np.bincount((ang // 15).astype(int), minlength=24).astype(float)
            first = float(hist.max())
            for _ in range(4):
                b = int(hist.argmax())
                if hist[b] < max(4.0, 0.3 * first):              # only the clear lines, not every stray edge
                    break
                sel = (ang // 15).astype(int) == b
                th = math.radians(float(np.median(ang[sel])))
                rays.append(_to_edge(vx / w, vy / h, math.cos(th) / w, math.sin(th) / h))
                for k in (b - 1, b, b + 1):
                    hist[k % 24] = 0
        out.update(vp=(float(vx / w), float(vy / h)), rays=rays)
    return float(best)


def _to_edge(x, y, dx, dy):
    """Where a line from (x, y) going (dx, dy) leaves the 0 to 1 frame."""
    n = math.hypot(dx, dy) or 1.0
    dx, dy = dx / n, dy / n
    ts = []
    for t in ((0 - x) / dx if dx else None, (1 - x) / dx if dx else None,
              (0 - y) / dy if dy else None, (1 - y) / dy if dy else None):
        if t is not None and t > 0:
            ts.append(t)
    t = min(ts) if ts else 0.0
    return (float(min(1, max(0, x + dx * t))), float(min(1, max(0, y + dy * t))))


def diagonal_lines(a):
    """'/' or '\\' when the strong lines of the photo mostly run corner to corner one way, else None."""
    g = _blur(_gray(a), 1)
    gy, gx = np.gradient(g)
    mag = np.hypot(gx, gy)
    strong = mag > max(12.0, np.percentile(mag, 90))
    if strong.mean() < 0.03:
        return None
    tx, ty = -gy[strong], gx[strong]
    ang = np.degrees(np.arctan2(-ty, tx)) % 180          # 45 runs up to the right, 135 down to the right
    wt = mag[strong]
    up = float(wt[(ang > 28) & (ang < 62)].sum()); down = float(wt[(ang > 118) & (ang < 152)].sum())
    tot = float(wt.sum()) + 1e-6
    if up / tot > 0.42 and up > 2.5 * down:
        return "/"
    if down / tot > 0.42 and down > 2.5 * up:
        return "\\"
    return None


def symmetry(a):
    """Left-right mirror likeness, after taking out plain bands (a sky over grass is not symmetry)."""
    g = _gray(a)
    g = g - g.mean(1, keepdims=True)
    small = g[:: max(1, g.shape[0] // 64), :: max(1, g.shape[1] // 64)]
    m = small[:, ::-1]
    s0, s1 = small - small.mean(), m - m.mean()
    if small.std() < 12:
        return 0.0
    return float((s0 * s1).sum() / (np.sqrt((s0 ** 2).sum() * (s1 ** 2).sum()) + 1e-6))


def frame_box(a):
    """The opening inside a darker natural frame (a doorway, a window, an arch), 0 to 1 of the photo:
    each darker side ends where the brightness climbs halfway to the middle's."""
    g = _gray(a) / 255
    h, w = g.shape
    bh, bw = int(h * .14), int(w * .14)
    c = g[bh:h - bh, bw:w - bw].mean()
    cols, rows = g.mean(0), g.mean(1)
    def edge(profile, side_mean, forward):
        if c - side_mean <= 0.16:
            return 0.0 if forward else 1.0
        half = (c + side_mean) / 2
        n = len(profile)
        rng = range(n // 2) if forward else range(n - 1, n // 2, -1)
        for i in rng:
            if profile[i] >= half:
                return i / n if forward else (i + 1) / n
        return 0.0 if forward else 1.0
    x0 = edge(cols, g[:, :bw].mean(), True); x1 = edge(cols, g[:, w - bw:].mean(), False)
    y0 = edge(rows, g[:bh].mean(), True); y1 = edge(rows, g[h - bh:].mean(), False)
    return (float(x0), float(y0), float(x1), float(y1))


def natural_frame(a):
    g = _gray(a) / 255
    h, w = g.shape; bh, bw = int(h * .14), int(w * .14)
    centre = g[bh:h - bh, bw:w - bw].mean()
    sides = [g[:bh].mean(), g[h - bh:].mean(), g[:, :bw].mean(), g[:, w - bw:].mean()]
    darker = sum(1 for s in sides if centre - s > 0.16)
    return darker


def negative_space(a, sal):
    calm = sal < np.percentile(sal, 50) * 0.6
    busy = sal > np.percentile(sal, 97)
    return float(calm.mean()), float(busy.mean())


def subject_region(sal):
    m = sal > np.percentile(sal, 96)
    ys, xs = np.nonzero(m)
    if len(xs) == 0:
        return m, (0, 0, 1, 1), 0.0
    h, w = sal.shape
    x0, x1 = np.percentile(xs, [10, 90]); y0, y1 = np.percentile(ys, [10, 90])
    return m, (x0 / w, y0 / h, x1 / w, y1 / h), float((x1 - x0) * (y1 - y0) / (w * h))


def layers(a):
    g = _gray(a)
    h = g.shape[0]
    bands = [g[i * h // 3:(i + 1) * h // 3] for i in range(3)]
    det = [float(np.abs(np.diff(b, axis=1)).mean()) for b in bands]
    lum = [float(b.mean()) for b in bands]
    # foreground (bottom) busier than the far band (top), and the far band lighter (haze) or softer
    return det[0] > 1.0 and det[1] > det[0] * 1.5 and det[2] > det[1] * 1.1 and lum[0] >= lum[2] - 5


# ---------- technical ----------
def motion_blur(gx, gy, n=8):
    """Shake or movement smears every edge the same way: most textured patches lose detail
    along one direction. A single horizon only affects the patches it crosses."""
    h, w = gx.shape
    votes, total = {"h": 0, "v": 0}, 0
    energy = gx ** 2 + gy ** 2
    cut = max(float(energy.mean()) * 0.5, 1e-3)
    for i in range(n):
        for j in range(n):
            sl = (slice(i * h // n, (i + 1) * h // n), slice(j * w // n, (j + 1) * w // n))
            ex, ey = float((gx[sl] ** 2).mean()), float((gy[sl] ** 2).mean())
            if ex + ey < cut:
                continue
            r = ex / (ey + 1e-6)
            if r < 0.05 or r > 20:          # one straight line (a horizon, a wall edge), not a smear
                continue
            total += 1
            if r < 0.6: votes["h"] += 1
            elif r > 1 / 0.6: votes["v"] += 1
    return total >= 8 and max(votes.values()) >= 0.65 * total


def technical(a, sal, box, sun_elev, sharp=None):
    g = _gray(a) / 255
    probs, score = [], 100.0
    hi = float((g > 0.985).mean()); lo = float((g < 0.015).mean())
    if hi > 0.04:
        score -= min(25, hi * 250); probs.append(("clipping", hi))
    if lo > 0.08:
        score -= min(20, lo * 120); probs.append(("crushed", lo))
    lap = np.abs(4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:])
    flat = sal[1:-1, 1:-1] < np.percentile(sal, 40)
    noise = float(np.median(lap[flat])) if flat.any() else 0.0
    if noise > 0.035:
        score -= min(20, (noise - 0.035) * 600); probs.append(("noise", noise))
    _, s_, _v = _hsv(a)
    grey = (g > 0.25) & (g < 0.8) & (s_ < 0.3)        # things that should look neutral: walls, clouds, roads
    if grey.mean() > 0.08:
        r, gg, b = (a[..., i][grey].mean() for i in range(3))
        cast = max(abs(r - gg), abs(b - gg), abs(r - b)) / 255
        if cast > 0.1:
            score -= min(15, (cast - 0.1) * 150); probs.append(("cast", cast))
    gy, gx = np.gradient(_gray(a))
    if motion_blur(gx, gy) and (sharp is None or sharp < 70):
        score -= 15; probs.append(("motion", 1.0))
    _, s, v = _hsv(a)
    glare = float(((v > 0.92) & (s < 0.12)).mean())
    if glare > 0.06 and float(np.abs(gx).mean()) < 6:
        score -= 10; probs.append(("glare", glare))
    h, w = sal.shape
    edge = np.zeros_like(sal, bool); bw = max(2, w // 40)
    edge[:bw] = edge[-bw:] = True; edge[:, :bw] = edge[:, -bw:] = True
    top = sal > np.percentile(sal, 97)
    cut = float((top & edge).sum() / max(1, top.sum()))
    if cut > 0.35:
        score -= 10; probs.append(("cut", cut))
    if sun_elev is not None and sun_elev > 55 and float(np.percentile(g, 95) - np.percentile(g, 5)) > 0.8:
        score -= 8; probs.append(("harsh", sun_elev))
    probs.sort(key=lambda p: -p[1] if p[0] != "harsh" else 0)
    return float(np.clip(score, 0, 100)), [p[0] for p in probs]


# ---------- light ----------
def light_shape(a, box):
    g = _gray(a) / 255
    h, w = g.shape
    x0, y0, x1, y1 = box
    xs = slice(int(x0 * w), max(int(x0 * w) + 1, int(x1 * w))); ys = slice(int(y0 * h), max(int(y0 * h) + 1, int(y1 * h)))
    subj = g[ys, xs]
    if subj.size < 50 or g.mean() < 0.15:          # night shots: no shaping light to speak of
        return None
    outside = np.ones_like(g, bool); outside[ys, xs] = False
    bg = g[outside].mean() if outside.any() else g.mean()
    if bg - subj.mean() > 0.18 and g[: h // 3].mean() > 0.55:
        return "Backlight"
    half = subj.shape[1] // 2
    if half > 4 and abs(subj[:, :half].mean() - subj[:, half:].mean()) > 0.2:
        return "Side light"
    return None


# ---------- colour ----------
def colourfulness(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    rg, yb = r - g, 0.5 * (r + g) - b
    return float(np.hypot(rg.std(), yb.std()) + 0.3 * np.hypot(rg.mean(), yb.mean()))


def colour_finds(a):
    h, s, v = _hsv(a)
    finds = []
    sat = (s > 0.35) & (v > 0.2)
    if sat.mean() > 0.12:
        hist, _ = np.histogram(h[sat], bins=12, range=(0, 1))
        hist = hist / hist.sum()
        for i in range(12):
            if hist[i] > 0.15 and hist[(i + 6) % 12] + max(hist[(i + 5) % 12], hist[(i + 7) % 12]) > 0.12:
                finds.append("Complementary colors"); break
    if np.median(s) < 0.18:
        pop = (s > 0.55) & (v > 0.3)
        if 0.01 < pop.mean() < 0.18:
            blobs = _blobs(pop)
            if blobs and blobs[0] > 0.005:
                finds.append("Color pop")
    return finds


# ---------- special sights ----------
def sunset(a, golden):
    """A warm, smooth sky: orange or red in the top half, with little fine detail, brighter than the ground."""
    h, s, v = _hsv(a)
    n = a.shape[0]
    top = slice(0, n // 2)
    warm = ((h[top] < 0.11) | (h[top] > 0.95)) & (s[top] > 0.5) & (v[top] > 0.45)
    if not (warm.mean() > 0.25 or (golden and warm.mean() > 0.12)):
        return False
    hh = h[top][warm]
    if ((hh > 0.035) & (hh < 0.12)).mean() < 0.25:                  # sunsets glow orange, skin and walls lean pink
        return False
    g = _gray(a)
    gy, gx = np.gradient(g[top])
    smooth = float(np.hypot(gx, gy)[warm].mean()) < 6.0            # skies are gradients, not texture
    sky_bright = g[: n // 4].mean() > g[3 * n // 4:].mean()
    # a real sunset glows: its colour or brightness changes across the sky, or the sun is in it. An even warm
    # colour is a wall, a desk or a floor
    gt = g[top]
    rows = [(float(gt[i][warm[i]].mean()), float(h[i][warm[i]].mean())) for i in range(n // 2) if warm[i].sum() > 20]
    span = (max(r[0] for r in rows) - min(r[0] for r in rows) > 10 or
            max(r[1] for r in rows) - min(r[1] for r in rows) > 0.02) if rows else False
    sun = 0.001 < float((gt > 228).mean()) < 0.15
    return smooth and sky_bright and (span or sun)


def sky_quality(a):
    """(quality, dramatic) for a photo that is mostly sky, read from the sky part at the top.
    quality is 0 to 1: how much the sky itself is worth looking at. White clouds against blue, rich colour
    with a gradient across it, or storm clouds and sun breaking through score high; a dull grey, pale or
    empty sky scores little. dramatic is True for strong, contrasty clouds. (0, False) when under half
    the photo is smooth sky (a wall, floor or carpet has fine texture that a sky doesn't)."""
    h, s, v = _hsv(a)
    n = a.shape[0]
    bluish = (h > 0.5) & (h < 0.75)
    blue = bluish & (s > 0.2) & (v > 0.3)
    pale = bluish & (s <= 0.2) & (v > 0.6)
    cloud = (s < 0.25) & (v > 0.55) & ((s < 0.08) | ((h > 0.45) & (h < 0.8)))   # white or bluish, never beige
    dusk = ((h < 0.12) | (h > 0.72)) & (s > 0.2) & (v > 0.3)     # pink, orange and purple skies
    dark_cloud = (s < 0.3) & (v <= 0.55) & (v > 0.12)
    sky = blue | pale | cloud | dusk | dark_cloud
    rows = (sky.mean(1) >= 0.85).astype(float)
    run = np.cumsum(rows) / np.arange(1, n + 1)
    ok = np.nonzero(run >= 0.9)[0]
    top = int(ok[-1]) + 1 if len(ok) else 0                       # how far down the sky reaches
    if top < n // 2:
        return 0.0, False
    m = np.zeros_like(sky); m[:top] = sky[:top]
    g = _gray(a)
    from PIL import Image, ImageFilter
    soft = np.asarray(Image.fromarray(np.clip(g, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(3)),
                      dtype=np.float32)
    if float((g - soft)[m].std()) > 5.0:                          # fine texture: a wall, floor or carpet
        return 0.0, False
    frac = lambda x: float((x & m).sum()) / max(float(m.sum()), 1.0)
    if frac(blue | dusk | dark_cloud) < 0.25:                       # all white or grey: overcast, or a white wall
        return 0.0, False
    sat = float(s[m].mean())
    colour = float(np.clip((sat - 0.2) / 0.3, 0, 1))
    q = max(top // 5, 1)
    t, b = m[:q], m[top - q:top]
    dv = abs(float(v[:q][t].mean()) - float(v[top - q:top][b].mean())) if t.any() and b.any() else 0.0
    ch = s > 0.2                                                   # hue only means something where there's colour
    t2, b2 = t & ch[:q], b & ch[top - q:top]
    dh = abs(float(h[:q][t2].mean()) - float(h[top - q:top][b2].mean())) if t2.sum() > 50 and b2.sum() > 50 else 0.0
    grad = float(np.clip(dv / 0.25 + dh / 0.12, 0, 1))
    # a real sky has colour: blue, or the warm and purple of dusk changing down the sky. Grey and white with no
    # tint is a room (a screen, a wall, a keyboard), or an overcast sky, which earns nothing anyway
    if frac(s <= 0.04) > 0.25:
        return 0.0, False
    if frac(bluish & (s > 0.04)) < 0.5 and not (frac(dusk) >= 0.25 and grad >= 0.4):
        return 0.0, False
    if frac(blue) >= 0.3:                                          # a clear blue sky: rich colour, best with a gradient
        plain = 0.35 * colour + 0.65 * grad * colour
    else:                                                          # warm or purple skies change from top to bottom;
        plain = 0.65 * grad * colour                               # an even warm colour is a wall or a desk
    bl, cl = frac(blue), frac(cloud | dark_cloud)
    sb = float(s[blue & m].mean()) if bl > 0 else 0.0
    sc = float(s[(cloud | dark_cloud) & m].mean()) if cl > 0 else 0.0
    clouds = float(np.clip(min(bl, cl) / 0.12, 0, 1) * np.clip((sb - sc - 0.15) / 0.2, 0, 1))
    spread = float(v[m].std())
    bright = frac(blue | pale | cloud)
    drama = float(np.clip((spread - 0.12) / 0.12, 0, 1)) * float(cl > 0.15 and bright > 0.25)   # light breaking through
    quality = max(plain, clouds, drama * 0.9)
    return float(quality), bool(drama >= 0.6)


def full_moon(a):
    g = _gray(a) / 255
    if g.mean() > 0.28:
        return False
    bright = g > 0.8
    frac = bright.mean()
    if not 0.0005 < frac < 0.04:
        return False
    ys, xs = np.nonzero(bright)
    hgt, wid = ys.max() - ys.min() + 1, xs.max() - xs.min() + 1
    fill = len(xs) / (hgt * wid)
    return 0.6 < hgt / wid < 1.6 and fill > 0.6       # one round, solid bright disc


def rainbow(a):
    """A band of bands: in the sky half, columns that pass red, yellow, green and blue in order, close together."""
    h, s, v = _hsv(a)
    top = a.shape[0] * 2 // 3
    hh, ss = h[:top], s[:top]
    hits = 0; cols = range(0, hh.shape[1], max(1, hh.shape[1] // 60))
    for x in cols:
        col = hh[:, x][ss[:, x] > 0.25]
        if len(col) < 12:
            continue
        runs = []                                   # (band, rows) of the bands down this column, in order
        for val in col:
            band = 0 if val < .06 or val > .95 else 1 if val < .19 else 2 if val < .45 else 3 if val < .7 else None
            if band is None:
                continue
            if runs and runs[-1][0] == band:
                runs[-1][1] += 1
            else:
                runs.append([band, 1])
        span_max = top * 0.25
        for k in range(len(runs) - 3):              # four bands right next to each other, each a few rows thick
            four = runs[k:k + 4]
            bands = [b for b, _ in four]
            if bands in ([0, 1, 2, 3], [3, 2, 1, 0]) and all(n >= 2 for _, n in four) \
                    and sum(n for _, n in four) <= span_max:
                hits += 1
                break
    return hits >= max(6, len(cols) // 5)


# ---------- the whole grade ----------
def people_checks(people, gr: Grade, finds: list):
    """Faces: eyes open, smiles, looking at the camera, cut off by the edge, in focus, the whole group."""
    fs = people.faces
    if not fs:
        return
    big = max(f.box[2] for f in fs)
    blinks = [f for f in fs if f.eyes == 0 and f.box[2] >= big * 0.5]
    if blinks:
        gr.technical -= min(30, 15 * len(blinks)); gr.problems.insert(0, "blink")
    cut = [f for f in fs if f.cut]
    if cut:
        gr.technical -= 10; gr.problems.append("face cut")
    soft = [f for f in fs if f.sharp < 0.35 and f.box[2] >= big * 0.7]
    if soft and len(soft) == len([f for f in fs if f.box[2] >= big * 0.7]):
        gr.technical -= 10; gr.problems.append("face focus")
    if any(f.smile for f in fs):
        finds.append("Smile")
    if any(f.facing for f in fs):
        finds.append("Looking at the camera")
    if len(fs) >= 2 and not cut and not blinks:
        finds.append("Whole group")
    gr.technical = float(max(0.0, gr.technical))


def grade(a: np.ndarray, point, golden: bool | None = None, sun_elev: float | None = None,
          sharp: float | None = None, people=None) -> Grade:
    sal = saliency(a)
    mask, box, fill = subject_region(sal)
    gr = Grade()
    gr.technical, gr.problems = technical(a, sal, box, sun_elev, sharp)
    m = colourfulness(a)
    gr.color = float(np.clip(30 + m * 0.8, 0, 100)) if m < 110 else float(np.clip(140 - m * 0.6, 40, 100))
    if m < 22:
        gr.problems.append("dull")
    elif m > 120:
        gr.problems.append("garish")
    finds = []
    geo = {}                               # where to draw each framing guide (see guides.py)
    ll = leading_lines(a, point, geo)
    if ll > 0.33 and geo.get("rays"):
        finds.append("Leading lines")
        gr.details["guides"] = [dict(name="leading lines", vp=geo["vp"], rays=geo["rays"])]
    else:
        gr.details["guides"] = []
    if symmetry(a) > 0.82:
        finds.append("Symmetry")
        gr.details["guides"].append(dict(name="symmetry", x=0.5))
    if natural_frame(a) >= 3:
        finds.append("Natural frame")
        gr.details["guides"].append(dict(name="natural frame", box=frame_box(a)))
    way = None if "Leading lines" in finds else diagonal_lines(a)
    if way:
        finds.append("Diagonal lines")
        gr.details["guides"].append(dict(name="diagonal lines", ways=[way]))
    calm, busy = negative_space(a, sal)
    if calm > 0.55 and busy > 0.01 and fill < 0.35:
        finds.append("Negative space")
    if layers(a):
        finds.append("Layers of depth")
    if fill > 0.38:
        finds.append("Subject fills the frame")
    elif fill < 0.08 and "Negative space" not in finds:
        gr.problems.append("fill")
    if sun_elev is not None and -6.0 <= sun_elev <= -4.0:
        finds.append("Blue hour light")
    shape = light_shape(a, box)
    if shape:
        finds.append(shape)
    if 45 < m < 110:
        finds.append("Vibrant color")
    finds += colour_finds(a)
    if sunset(a, bool(golden)):
        finds.append("Sunset")
    if full_moon(a):
        finds.append("Full moon")
    if rainbow(a):
        finds.append("Rainbow")
    sq, dramatic = sky_quality(a)
    if sq >= 0.3:                          # a sky worth looking at earns points, sunset or not
        finds.append("Beautiful sky")
        gr.sky = sq
        if dramatic:
            finds.append("Dramatic clouds")
    if len([b for b in _blobs(sal > np.percentile(sal, 95)) if b > 0.025]) >= 2:
        finds.append("More than one subject")
    if people is not None and people.faces:
        if "fill" in gr.problems:
            gr.problems.remove("fill")
        people_checks(people, gr, finds)
    elif "Leading lines" not in finds and gr.technical > 80 and "fill" not in gr.problems:
        gr.problems.append("lines")
    interest, dull = subject_interest(a, people)
    finds += [f for f in interest if f not in finds]
    gr.dull = dull
    gr.finds = finds
    gr.details["faces"] = len(people.faces) if people is not None else 0
    gr.details.update({"leading": round(ll, 3), "fill": round(fill, 3), "colourfulness": round(m, 1)})
    return gr
