"""Detailed head-on pro camera for the splash: long lens with hood pointing at the viewer, no brand.
Its front ring uses the Good Eye logo's lens scales (tools/lens_ring.png), so it matches the puck."""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
SS = 2

def mask_of(size, fn):
    m = Image.new('L', size, 0); fn(ImageDraw.Draw(m)); return m

def shaded(size, m, top, bottom, side_dark=0.55, light_from=(-0.4, -1.0)):
    """Fill a mask with a vertical gradient, darkened toward its left/right edges for roundness."""
    W, H = size
    bbox = m.getbbox()
    if not bbox: return Image.new('RGBA', size, (0, 0, 0, 0))
    x0, y0, x1, y1 = bbox
    ys = np.clip((np.arange(H) - y0) / max(1, y1 - y0), 0, 1)[:, None, None]
    xs = np.clip((np.arange(W) - x0) / max(1, x1 - x0), 0, 1)[None, :, None]
    base = np.array(top) * (1 - ys) + np.array(bottom) * ys
    edge = 1 - side_dark * (np.abs(xs - 0.42) * 2) ** 3
    arr = np.clip(base * edge, 0, 255)
    img = Image.fromarray(np.repeat(arr, W, 1) if arr.shape[1] == 1 else arr.astype('uint8') if arr.shape[1] == W else np.broadcast_to(arr, (H, W, 3)).astype('uint8'))
    out = Image.new('RGBA', size, (0, 0, 0, 0)); out.paste(img.convert('RGB'), (0, 0), m); return out

def radial_button(d, x, y, r, base, hi):
    for k in range(int(r), 0, -1):
        t = k / r
        c = tuple(int(base[i] * t + hi[i] * (1 - t)) for i in range(3))
        d.ellipse([x - k - r * .15 * (1 - t), y - k - r * .15 * (1 - t), x + k - r * .15 * (1 - t), y + k - r * .15 * (1 - t)], fill=c)

_RING = None


def _lens_ring(px):
    global _RING
    if _RING is None:
        from pathlib import Path
        _RING = Image.open(Path(__file__).resolve().parent / 'lens_ring.png').convert('RGBA')
    return _RING.resize((px, px), Image.LANCZOS)


def camera(w=1000, h=900, with_center=False, k=1.0):
    W, H = int(w * SS), int(h * SS); s = SS * k
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    cx, cy = W // 2, int(H * .40)
    L, R, T, B = cx - 340 * s, cx + 340 * s, cy - 165 * s, cy + 235 * s
    # drop shadow
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).ellipse([L + 40 * s, B + 10 * s, R - 40 * s, B + 70 * s], fill=(0, 0, 0, 150))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(22 * s)))
    # prism hump: three facets
    d = ImageDraw.Draw(im)
    d.polygon([(cx - 130 * s, T + 8), (cx - 86 * s, T - 128 * s), (cx - 60 * s, T - 128 * s), (cx - 70 * s, T + 8)], fill=(58, 60, 70))
    d.polygon([(cx - 70 * s, T + 8), (cx - 60 * s, T - 128 * s), (cx + 60 * s, T - 128 * s), (cx + 70 * s, T + 8)], fill=(42, 43, 52))
    d.polygon([(cx + 70 * s, T + 8), (cx + 60 * s, T - 128 * s), (cx + 86 * s, T - 128 * s), (cx + 130 * s, T + 8)], fill=(26, 27, 33))
    d.line([(cx - 86 * s, T - 128 * s), (cx + 86 * s, T - 128 * s)], fill=(110, 112, 126), width=int(3 * s))
    # hot shoe with contacts
    d.rounded_rectangle([cx - 46 * s, T - 150 * s, cx + 46 * s, T - 126 * s], radius=int(5 * s), fill=(150, 152, 164))
    d.rectangle([cx - 36 * s, T - 145 * s, cx + 36 * s, T - 132 * s], fill=(30, 30, 36))
    for k in range(5): d.ellipse([cx - 14 * s + k * 7 * s - 2 * s, T - 141 * s, cx - 14 * s + k * 7 * s + 2 * s, T - 136 * s], fill=(200, 170, 90))
    # microphone holes on prism front
    for k in range(3):
        for j in range(2): d.ellipse([cx - 40 * s + k * 8 * s, T - 40 * s + j * 8 * s, cx - 36 * s + k * 8 * s, T - 36 * s + j * 8 * s], fill=(12, 12, 16))
    # mode dial (left) with ridges, shutter + top LCD (right)
    d.rounded_rectangle([L + 50 * s, T - 56 * s, L + 170 * s, T + 4], radius=int(16 * s), fill=(48, 49, 58))
    d.rounded_rectangle([L + 50 * s, T - 56 * s, L + 170 * s, T - 48 * s], radius=int(4 * s), fill=(96, 98, 112))
    for k in range(13): d.line([(L + 56 * s + k * 9 * s, T - 46 * s), (L + 56 * s + k * 9 * s, T - 4 * s)], fill=(30, 31, 38), width=max(1, int(2 * s)))
    d.rounded_rectangle([R - 220 * s, T - 26 * s, R - 120 * s, T + 4], radius=int(6 * s), fill=(36, 37, 44))
    radial_button(d, R - 85 * s, T - 26 * s, 36 * s, (110, 112, 124), (225, 227, 236))
    d.ellipse([R - 104 * s, T - 44 * s, R - 66 * s, T - 8 * s], outline=(70, 72, 84), width=int(2 * s))
    # main body with rounded shading
    bm = mask_of((W, H), lambda dd: dd.rounded_rectangle([L, T, R, B], radius=int(64 * s), fill=255))
    im.alpha_composite(shaded((W, H), bm, (66, 68, 80), (16, 16, 20), side_dark=0.6))
    d = ImageDraw.Draw(im)
    d.arc([L, T, R, T + 128 * s], 180, 360, fill=(120, 122, 138), width=int(3 * s))       # top bevel highlight
    d.rounded_rectangle([L, T, R, B], radius=int(64 * s), outline=(8, 8, 10), width=int(2 * s))
    # textured leather grip (viewer's left) with rounded highlight
    gm = mask_of((W, H), lambda dd: dd.rounded_rectangle([L, T + 4 * s, L + 165 * s, B + 22 * s], radius=int(62 * s), fill=255))
    grip = shaded((W, H), gm, (44, 44, 52), (10, 10, 13), side_dark=0.7)
    rng = np.random.default_rng(3)
    noise = (rng.random((H, W)) * 28).astype('uint8')
    gn = Image.merge('RGBA', [Image.fromarray(noise)] * 3 + [ImageChops.multiply(gm, Image.new('L', (W, H), 60))])
    im.alpha_composite(grip); im.alpha_composite(gn)
    d = ImageDraw.Draw(im)
    d.arc([L + 16 * s, T + 30 * s, L + 150 * s, B], 200, 250, fill=(96, 98, 110), width=int(3 * s))
    # front details: AF lamp, two function buttons, DOF button, lens release, strap lugs, seam
    radial_button(d, L + 200 * s, T + 52 * s, 15 * s, (150, 60, 30), (255, 170, 110))
    for yy in (T + 60 * s, T + 110 * s): radial_button(d, R - 62 * s, yy, 17 * s, (40, 41, 50), (130, 132, 146))
    d.rounded_rectangle([R - 74 * s, B - 130 * s, R - 52 * s, B - 64 * s], radius=int(9 * s), fill=(78, 80, 94), outline=(20, 20, 24))
    for x in (L - 8 * s, R - 8 * s): d.rounded_rectangle([x, T + 26 * s, x + 18 * s, T + 70 * s], radius=int(7 * s), fill=(170, 172, 184), outline=(60, 62, 74))
    d.line([(L + 170 * s, B - 18 * s), (R - 40 * s, B - 18 * s)], fill=(28, 28, 34), width=int(2 * s))
    for x in (L + 190 * s, R - 30 * s):
        d.ellipse([x - 5 * s, B - 30 * s, x + 5 * s, B - 20 * s], fill=(90, 92, 104))   # screws
    # lens: one solid barrel from the mount out to the hood, shaded like a cylinder
    K = 0.26
    off = lambda depth: (cx, cy + depth * s * K)
    sections = [(0, 124, 'metal'), (70, 128, 'metal'), (150, 134, 'rubber'), (230, 137, 'metal'), (290, 142, 'rubber'), (360, 150, 'metal'), (440, 180, 'hood')]
    # contact shadow where the barrel meets the body
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).ellipse([cx - 150 * s, cy - 146 * s, cx + 150 * s, cy + 160 * s], fill=(0, 0, 0, 170))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12 * s)))
    # silhouette of the whole barrel: every cross-section circle swept along its length
    bm = Image.new('L', (W, H), 0); bd = ImageDraw.Draw(bm)
    prev = (0, 124)
    for depth, r, kind in sections:
        n = 60
        for k in range(n + 1):
            t = k / n; dep = prev[0] + (depth - prev[0]) * t; rr = (prev[1] + (r - prev[1]) * t) * s
            x, y = off(dep); bd.ellipse([x - rr, y - rr, x + rr, y + rr], fill=255)
        prev = (depth, r)
    # cylinder shading across the barrel: dark at both edges, light band upper-left
    x0b, y0b, x1b, y1b = bm.getbbox()
    xs = np.clip((np.arange(W) - x0b) / max(1, x1b - x0b), 0, 1)[None, :]
    ys = np.clip((np.arange(H) - y0b) / max(1, y1b - y0b), 0, 1)[:, None]
    shade = 0.35 + 0.65 * np.exp(-((xs - 0.38) / 0.28) ** 2) * (1.05 - 0.45 * ys)
    base = np.array([62, 63, 74])
    arr = np.clip(base[None, None, :] * shade[..., None], 0, 255).astype('uint8')
    barrel = Image.new('RGBA', (W, H), (0, 0, 0, 0)); barrel.paste(Image.fromarray(arr), (0, 0), bm)
    im.alpha_composite(barrel)
    d = ImageDraw.Draw(im)
    # chrome mount ring sitting flush on the body
    d.arc([cx - 132 * s, cy - 132 * s, cx + 132 * s, cy + 132 * s], 180, 360, fill=(185, 187, 198), width=int(9 * s))
    d.arc([cx - 124 * s, cy - 124 * s, cx + 124 * s, cy + 124 * s], 180, 360, fill=(70, 72, 84), width=int(2 * s))
    # section seams, rubber ribs and markings drawn on the visible top of the barrel
    prev = (0, 124)
    for depth, r, kind in sections:
        p0, p1 = off(prev[0]), off(depth); r0, r1 = prev[1] * s, r * s
        x1, y1 = p1
        if kind == 'rubber':
            rub = Image.new('L', (W, H), 0); rd = ImageDraw.Draw(rub)
            for k in range(31):
                t = k / 30; x, y = off(prev[0] + (depth - prev[0]) * t); rr = r0 + (r1 - r0) * t
                rd.ellipse([x - rr, y - rr, x + rr, y + rr], fill=255)
            dark = Image.new('RGBA', (W, H), (10, 10, 12, 150)); im.paste(dark, (0, 0), ImageChops.multiply(rub, bm))
            d = ImageDraw.Draw(im)
            for k in range(46):
                a = math.pi * 1.04 + k * math.pi * 0.92 / 45
                d.line([(p0[0] + math.cos(a) * r0, p0[1] + math.sin(a) * r0), (x1 + math.cos(a) * r1, y1 + math.sin(a) * r1)], fill=(40, 40, 46), width=max(1, int(2 * s)))
        if depth == 230:
            d.rounded_rectangle([x1 - 60 * s, y1 - r1 + 2 * s, x1 + 60 * s, y1 - r1 + 30 * s], radius=int(6 * s), fill=(10, 10, 12))
            for k in range(9):
                xx = x1 - 50 * s + k * 12.5 * s
                d.line([(xx, y1 - r1 + 10 * s), (xx, y1 - r1 + (22 if k % 2 == 0 else 16) * s)], fill=(235, 235, 240), width=max(1, int(2 * s)))
            d.line([(x1, y1 - r1 - 2 * s), (x1, y1 - r1 + 34 * s)], fill=(230, 80, 70), width=int(2 * s))
        if depth == 360:
            for j in range(2):
                d.rounded_rectangle([x1 + r1 - 30 * s, y1 - 76 * s + j * 46 * s, x1 + r1 - 10 * s, y1 - 40 * s + j * 46 * s], radius=int(4 * s), fill=(54, 56, 66))
                d.rectangle([x1 + r1 - 24 * s, y1 - 68 * s + j * 46 * s, x1 + r1 - 16 * s, y1 - 56 * s + j * 46 * s], fill=(200, 202, 212))
        # seam line: only the far (top) half is visible, the near half is hidden by the barrel itself
        d.arc([x1 - r1, y1 - r1, x1 + r1, y1 + r1], 185, 355, fill=(24, 24, 28), width=max(1, int(2 * s)))
        d.arc([x1 - r1, y1 - r1 + 2 * s, x1 + r1, y1 + r1 + 2 * s], 200, 340, fill=(110, 112, 126, 255), width=max(1, int(1 * s)))
        prev = (depth, r)
    prev = (440, 180)
    # hood front: glossy rim, flocked inside with ribs, receding to the glass
    fx, fy = off(prev[0]); Rr = prev[1] * s
    d.ellipse([fx - Rr, fy - Rr, fx + Rr, fy + Rr], fill=(30, 30, 34))
    d.ellipse([fx - Rr * .94, fy - Rr * .94, fx + Rr * .94, fy + Rr * .94], fill=(6, 6, 8))
    hl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); hd = ImageDraw.Draw(hl)
    hd.arc([fx - Rr, fy - Rr, fx + Rr, fy + Rr], 200, 300, fill=(200, 202, 220, 200), width=int(4 * s))
    hd.arc([fx - Rr, fy - Rr, fx + Rr, fy + Rr], 20, 70, fill=(120, 110, 200, 120), width=int(3 * s))
    im.alpha_composite(hl.filter(ImageFilter.GaussianBlur(1.5 * s)))
    d = ImageDraw.Draw(im)
    for k in range(10):    # ribs inside the hood, getting smaller toward the glass
        t = k / 10; rr = Rr * (.92 - .14 * t); yy = fy - 10 * s * t
        d.ellipse([fx - rr, yy - rr, fx + rr, yy + rr], outline=(22, 22, 26), width=max(1, int(1.5 * s)))
    gx, gy = fx, fy - 10 * s
    ringR = Rr * .9                       # front ring: the same scales as the Good Eye puck
    gr = ringR * 362 / 482 / .86          # glass fills the ring's opening
    d.ellipse([gx - ringR, gy - ringR, gx + ringR, gy + ringR], fill=(10, 11, 22))
    ring = _lens_ring(int(2 * ringR))
    im.alpha_composite(ring, (int(gx - ring.width / 2), int(gy - ring.height / 2)))
    d = ImageDraw.Draw(im)
    # black glass: layered elements with depth, coating colours and reflections
    for rr, c in [(.86, (8, 8, 11)), (.76, (18, 18, 26)), (.64, (5, 5, 9)), (.5, (22, 20, 38)), (.36, (3, 3, 6)), (.2, (14, 14, 22))]:
        d.ellipse([gx - gr * rr, gy - gr * rr, gx + gr * rr, gy + gr * rr], fill=c)
    gl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(gl)
    g.ellipse([gx - gr * .72, gy - gr * .7, gx - gr * .12, gy - gr * .2], fill=(150, 170, 255, 55))
    g.ellipse([gx - gr * .5, gy - gr * .52, gx - gr * .3, gy - gr * .36], fill=(255, 255, 255, 200))
    g.ellipse([gx - gr * .22, gy - gr * .58, gx - gr * .14, gy - gr * .5], fill=(255, 255, 255, 140))
    g.ellipse([gx + gr * .26, gy + gr * .28, gx + gr * .42, gy + gr * .44], fill=(140, 110, 255, 130))
    g.ellipse([gx + gr * .04, gy + gr * .52, gx + gr * .16, gy + gr * .62], fill=(80, 200, 170, 100))
    g.arc([gx - gr * .82, gy - gr * .82, gx + gr * .82, gy + gr * .82], 195, 250, fill=(255, 255, 255, 120), width=max(2, int(gr / 28)))
    g.arc([gx - gr * .58, gy - gr * .58, gx + gr * .58, gy + gr * .58], 20, 70, fill=(180, 160, 255, 90), width=max(2, int(gr / 36)))
    im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(1 * s)))
    out = im.resize((int(w), int(h)), Image.LANCZOS)
    return (out, (gx / SS, gy / SS)) if with_center else out
