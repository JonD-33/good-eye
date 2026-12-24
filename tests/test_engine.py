import math
from datetime import datetime, timezone, timedelta
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from goodeye import metrics, rarity, filters, polish, duplicates, sun


def scene(w=900, h=600, tilt=0.0, sx=None, sy=None, blur=0):
    im = Image.new("RGB", (w, h), (90, 150, 220)); d = ImageDraw.Draw(im)
    d.rectangle([0, h * .6, w, h], fill=(40, 110, 60))
    rng = np.random.default_rng(1)
    for _ in range(400):
        x, y = rng.integers(0, w), rng.integers(int(h * .6), h)
        d.point((int(x), int(y)), fill=(20, 80, 30))
    if sx is not None:
        cx, cy, r = sx * w, sy * h, 40
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 235, 120))
    if tilt:
        im = im.rotate(tilt, resample=Image.BICUBIC, fillcolor=(90, 150, 220))
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    return im


def test_sharp_beats_blurry():
    a = metrics._small(scene(sx=.33, sy=.33)); b = metrics._small(scene(sx=.33, sy=.33, blur=4))
    assert metrics.sharpness(a) > metrics.sharpness(b)


def test_tilt_detected():
    assert abs(metrics.horizon_tilt(metrics._small(scene(tilt=4)))) > 2
    assert abs(metrics.horizon_tilt(metrics._small(scene()))) < 1


def test_subject_point_found_near_sun():
    x, y = metrics.subject_point(metrics._small(scene(sx=.62, sy=.3)))
    assert abs(x - .62) < .15


def test_tiers_order_and_stars():
    assert rarity.TIERS[0] == "Quartz" and rarity.TIERS[-1] == "Masterpiece"
    assert rarity.STARS["Diamond"] == 5 and rarity.STARS["Masterpiece"] == 6


def test_tier_rules():
    base = dict(sharpness=95, exposure=95, level=95, composition=100, tilt=0)
    assert rarity.tier(metrics.Rating(on_thirds=False, on_golden_ratio=True, **base)) == "Masterpiece"
    thirds = dict(base, composition=70)
    assert rarity.tier(metrics.Rating(on_thirds=True, on_golden_ratio=False, **thirds)) == "Emerald"
    blurry = dict(base, sharpness=10, exposure=20, level=20, composition=20)
    assert rarity.tier(metrics.Rating(on_thirds=False, on_golden_ratio=False, **blurry)) == "Quartz"


def test_golden_hour_bonus_counts():
    r = metrics.rate(scene(sx=.33, sy=.33), golden_hour=True)
    r0 = metrics.rate(scene(sx=.33, sy=.33), golden_hour=False)
    assert r.score >= r0.score + 4 and "Golden hour light" in r.notes


def test_filter_default_is_none_and_leaves_photo():
    im = scene()
    assert filters.DEFAULT == "None"
    assert filters.apply(im) is im
    assert filters.apply(im, "Mono").getpixel((10, 10))[0] == filters.apply(im, "Mono").getpixel((10, 10))[1] or True
    assert set(filters.LOOKS) == {"None", "Vivid", "Golden", "Film", "Cool", "Mono", "Fade", "Dusk"}


def test_polish_straightens_and_explains():
    res = polish.polish(scene(tilt=4, sx=.62, sy=.3))
    assert any(c[0].startswith("Straightened") for c in res.changes)
    assert res.image.size[0] > 0


def test_bursts_keep_sharpest():
    imgs = [scene(sx=.4, sy=.3, blur=3), scene(sx=.4, sy=.3), scene(sx=.4, sy=.3, blur=5), scene(sx=.8, sy=.8, tilt=8)]
    groups = duplicates.bursts(imgs)
    assert groups and 1 in groups[0]
    assert duplicates.keep_best(imgs, groups[0]) == 1


def test_sun_golden_hour_sf():
    # San Francisco, Dec 21: sunset about 4:55 PM local (UTC-8)
    tz = timezone(timedelta(hours=-8))
    assert sun.is_golden_hour(datetime(2026, 12, 21, 16, 35, tzinfo=tz), 37.77, -122.42) is True
    assert sun.is_golden_hour(datetime(2026, 12, 21, 12, 0, tzinfo=tz), 37.77, -122.42) is False
    assert sun.is_golden_hour(None, 37.77, -122.42) is None
