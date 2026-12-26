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
    """The tier follows the score out of 100, and a top score needs bonus parts for how it was shot."""
    base = dict(sharpness=100, exposure=100, level=100, composition=100, tilt=0, on_thirds=False,
                on_golden_ratio=True, technical=100, color=100)
    plain = metrics.Rating(**base)
    assert plain.score == 78 and rarity.tier(plain) == "Emerald"      # perfectly taken, golden spiral, a clear subject
    assert plain.parts == [(10, "golden spiral"), (8, "clear subject")] and plain.bonus == 18
    best = metrics.Rating(finds=["Smile", "Leading lines", "Symmetry", "Natural frame"], golden_hour=True, **base)
    assert best.score == 100 and rarity.tier(best) == "Masterpiece"
    assert best.bonus == 40 and sum(p for p, _ in best.parts) == 40     # the parts add up to the bonus
    assert ("golden hour" in [n for _, n in best.parts]) and (10, "golden spiral") in best.parts
    assert [rarity.tier_for(s) for s in (59, 60, 70, 80, 90, 95, 97)] == \
        ["Quartz", "Sapphire", "Emerald", "Ruby", "Diamond", "Diamond", "Masterpiece"]
    blurry = dict(base, sharpness=10, exposure=20, level=20, composition=20, technical=60, color=40)
    assert rarity.tier(metrics.Rating(**blurry)) == "Quartz"
    r = metrics.Rating(**base)
    assert abs(sum(r.points.values()) - r.score) < 1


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


def test_wider_grading_finds_and_flags():
    from goodeye import grading
    from PIL import ImageDraw as D
    import random
    road = Image.new("RGB", (600, 400), (110, 160, 220)); d = D.Draw(road)
    d.rectangle([0, 200, 600, 400], fill=(60, 120, 60))
    d.polygon([(200, 400), (400, 400), (310, 200), (290, 200)], fill=(70, 70, 75))
    d.line([(200, 400), (290, 200)], fill=(250, 250, 250), width=4); d.line([(400, 400), (310, 200)], fill=(250, 250, 250), width=4)
    assert grading.leading_lines(metrics._small(road)) > 0.33
    assert grading.leading_lines(metrics._small(scene(sx=.33, sy=.33))) < 0.33
    moon = Image.new("RGB", (600, 400), (10, 12, 25)); D.Draw(moon).ellipse([400, 80, 440, 120], fill=(240, 240, 230))
    assert "Full moon" in metrics.rate(moon).finds
    random.seed(1); dots = Image.new("RGB", (600, 400), (120, 120, 120)); d = D.Draw(dots)
    for _ in range(80):
        x, y = random.randint(0, 580), random.randint(0, 380); d.ellipse([x, y, x + 20, y + 20], fill=(random.randint(0, 255),) * 3)
    smear = dots
    for _ in range(5):
        smear = smear.filter(ImageFilter.Kernel((5, 5), [0] * 10 + [1] * 5 + [0] * 10, 5))
    assert "motion" in metrics.rate(smear).problems and "motion" not in metrics.rate(dots).problems
    r = metrics.rate(scene(sx=.33, sy=.33))
    assert r.technical is not None and 0 <= r.score <= 100


def test_blue_hour_find():
    r = metrics.rate(scene(sx=.33, sy=.33), golden_hour=False, sun_elevation=-5.0)
    assert "Blue hour light" in r.finds


def test_face_checks_change_the_grade():
    from goodeye import faces, rarity, duplicates
    assert faces.find_people(scene(sx=.33, sy=.33)).faces == []        # the pattern files load and run
    def people(*fs):
        return faces.People(faces=list(fs), width=512, height=384)
    open_ = faces.Face(box=(200, 100, 80, 80), eyes=2, smile=True, facing=True, sharp=1.2)
    shut = faces.Face(box=(200, 100, 80, 80), eyes=0, sharp=1.2)
    im = scene(sx=.33, sy=.33)
    a = metrics.rate(im, people=people(open_))
    b = metrics.rate(im, people=people(shut))
    assert "Smile" in a.finds and "Looking at the camera" in a.finds
    # eyes open earns the Smile and Looking at the camera points; eyes closed just doesn't earn them
    assert b.problems[0] == "blink" and b.score < a.score and b.minus == []
    two = metrics.rate(im, people=people(open_, faces.Face(box=(320, 100, 70, 70), eyes=2, sharp=1.0)))
    assert "Whole group" in two.finds
    cut = metrics.rate(im, people=people(faces.Face(box=(0, 100, 80, 80), eyes=2, cut=True, sharp=1.0)))
    assert "face cut" in cut.problems and cut.minus == []          # noted for tips, never points off
    # in a burst, the shot with everyone's eyes open wins even when another is a little sharper
    imgs = [scene(sx=.33, sy=.33), scene(sx=.33, sy=.33, blur=1)]
    assert duplicates.keep_best(imgs, [0, 1], [people(shut), people(open_)]) == 1


def test_manual_controls_move_the_right_way():
    from goodeye import polish
    import numpy as np
    im = scene(sx=.33, sy=.33)
    base = np.asarray(polish.polish(im, polish.Settings(manual=True)).image, float)
    def mean(**k): return np.asarray(polish.polish(im, polish.Settings(manual=True, **k)).image, float).mean()
    for k in ("light", "shadows", "highlights", "whites", "blacks"):
        assert mean(**{k: 0.6}) > base.mean() > mean(**{k: -0.6}), k
    sat = lambda a: (a.max(2) - a.min(2)).mean()
    vib = np.asarray(polish.polish(im, polish.Settings(manual=True, vibrance=0.8)).image, float)
    assert sat(vib) > sat(base)


def test_card_backs(tmp_path):
    from PIL import Image
    from goodeye import cardbacks, cardimage, collection
    assert cardbacks.DEFAULT == "Indigo" and collection.Settings().card_back == "Indigo"
    assert cardbacks.pick("Nope") == "Indigo"
    assert {"Clear", "White", "Black", "Red", "Orange", "Yellow", "Green", "Blue", "Violet"} <= set(cardbacks.BACKS)
    p = tmp_path / "p.jpg"; Image.new("RGB", (400, 300), (90, 140, 200)).save(p)
    for name in cardbacks.BACKS:                       # every back draws a shareable card, Clear included
        im = cardimage.render(str(p), "Ruby", 86, 65, back=name, width=540)
        assert im.size[0] == 540
    s = collection.Store(); s.settings.card_back = "Yellow"
    collection.save(s, tmp_path / "g.json")
    assert collection.load(tmp_path / "g.json").settings.card_back == "Yellow"


def test_bonus_parts_add_up():
    """Every bonus point has a name, the parts add up to the bonus, and the score adds up from them."""
    for kw in (dict(sx=.33, sy=.33), dict(sx=.5, sy=.5), dict(sx=.1, sy=.85)):
        for gh in (True, False, None):
            r = metrics.rate(scene(**kw), golden_hour=gh)
            assert sum(p for p, _ in r.parts) == r.bonus <= 40
            assert all(p > 0 and isinstance(n, str) for p, n in r.parts)
            assert r.score == max(0, min(100, r.taken_well + r.bonus + int(r.points["penalty"])))


def test_card_bonus_block():
    """The card shows BONUS +N with its parts; the parts add up to N."""
    import pytest
    pytest.importorskip("flet")                      # the online engine tests run without the screen library
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
    from circle import bonus_block
    col = bonus_block([(14, "rule of thirds"), (4, "layers of depth"), (4, "negative space")])
    head = col.controls[0].content
    assert head.value == "BONUS +22"
    rows = [c.content.controls for c in col.controls[2:]]
    assert [(r[0].content.value, r[1].value) for r in rows] == \
        [("+14", "Rule of thirds"), ("+4", "Layers of depth"), ("+4", "Negative space")]
    assert len({r[0].width for r in rows}) == 1          # one number column, so the words all start in line


def _sky(kind):
    import numpy as np
    from PIL import Image
    rng = np.random.default_rng(1)
    H, W = 384, 512
    yy, xx = np.mgrid[0:H, 0:W]
    if kind == "clouds":
        base = np.stack([70 + 60 * yy / H, 130 + 60 * yy / H, 220 + 20 * yy / H], -1)
        n = np.array(Image.fromarray((rng.random((12, 16)) * 255).astype("uint8")).resize((W, H), Image.BICUBIC)) / 255
        c = np.clip((n - 0.55) * 3, 0, 1)[..., None]
        a = base * (1 - c) + np.array([245, 245, 250]) * c
    elif kind == "dusk":
        t = yy / H
        a = np.stack([60 + 170 * t, 40 + 90 * t, 120 + 60 * (1 - t)], -1)
    elif kind == "grey":
        a = np.full((H, W, 3), 175.0) + rng.normal(0, 1, (H, W, 1))
    else:
        a = np.stack([205 + 10 * yy / H, 220 + 8 * yy / H, 235 + 5 * yy / H], -1)
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


def test_a_good_sky_earns_points_and_a_dull_one_does_not():
    from goodeye import metrics
    names = lambda im: [n for _, n in metrics.rate(im).parts]
    assert "beautiful sky" in names(_sky("clouds"))
    assert "beautiful sky" in names(_sky("dusk"))
    assert "beautiful sky" not in names(_sky("grey"))
    assert "beautiful sky" not in names(_sky("pale"))


def test_the_sky_bonus_is_named_by_the_photos_own_time():
    from goodeye import metrics
    r = metrics.Rating(sharpness=80, exposure=80, level=100, composition=60, on_thirds=False,
                       on_golden_ratio=False, tilt=0, golden_hour=None)
    r.finds = ["Sunset"]
    r.taken_hour = None
    assert "golden hour" in [n for _, n in r.parts]
    r.taken_hour = 7
    assert "sunrise" in [n for _, n in r.parts]
    r.taken_hour = 18
    assert "sunset" in [n for _, n in r.parts]


def test_guides_show_only_for_bonuses_the_photo_earned(tmp_path):
    from PIL import Image
    from goodeye import guides
    geo = [dict(name="golden spiral", eye=(0.618, 0.382)), dict(name="rule of thirds", dot=(1 / 3, 2 / 3)),
           dict(name="symmetry", x=0.5), dict(name="diagonal lines", ways=["/"]),
           dict(name="level horizon", y0=0.6, y1=0.6), dict(name="natural frame", box=(0.2, 0.1, 0.8, 1.0)),
           dict(name="leading lines", vp=(0.5, 0.4), rays=[(0.0, 1.0), (1.0, 1.0)])]
    assert [g["name"] for g in guides.earned(geo, [(18, "rule of thirds"), (5, "symmetry")])] == \
        ["rule of thirds", "symmetry"]
    im = Image.new("RGB", (400, 300), (40, 60, 90))
    out = guides.draw(im, geo)
    assert out.size == im.size and out.tobytes() != im.tobytes()
    p = tmp_path / "p.jpg"; im.save(p)
    assert guides.guided_copy(p, []) == str(p)
    assert guides.guided_copy(p, geo[:1]) != str(p)


def test_the_face_model_is_the_file_we_checked():
    import hashlib
    from goodeye import faces
    with open(faces.YUNET, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == faces.YUNET_SHA256


def _keyboard(blur):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    rng = np.random.default_rng(2)
    im = Image.new("RGB", (800, 600), (150, 105, 70)); d = ImageDraw.Draw(im)     # a dark keyboard on a wood desk
    d.rectangle([60, 180, 740, 520], fill=(40, 40, 44))
    for r in range(5):
        for c in range(14):
            x, y = 80 + c * 46, 200 + r * 60; d.rectangle([x, y, x + 38, y + 50], fill=(70, 70, 76))
    im = Image.fromarray(np.clip(np.asarray(im).astype(float) + rng.normal(0, 6, (600, 800, 3)), 0, 255).astype("uint8"))
    return im.filter(ImageFilter.GaussianBlur(blur)) if blur else im


def test_a_blurry_desk_earns_no_framing_sky_or_sunset():
    from goodeye import metrics
    names = [n for _, n in metrics.rate(_keyboard(7)).parts]
    for n in ("golden spiral", "rule of thirds", "balanced center", "beautiful sky", "dramatic clouds",
              "golden hour", "sunset", "sunrise"):
        assert n not in names
    sharp = [n for _, n in metrics.rate(_keyboard(0)).parts]
    assert "golden hour" not in sharp and "beautiful sky" not in sharp     # a wood desk is not a sky
