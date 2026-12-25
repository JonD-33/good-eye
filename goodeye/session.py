"""One polishing run: open each photo, rate it, polish it, rate again, give it a card tier.

The UI calls `run()`; it knows nothing about screens, so it is tested on its own.
Originals are never changed: polished copies go to a "Polished" folder.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable
from . import photoio, metrics, polish, rarity, filters, duplicates, sun, faces


@dataclass
class Options:
    auto: bool = True                 # Good Eye Auto
    settings: polish.Settings = field(default_factory=polish.Settings)
    filter_name: str = filters.DEFAULT
    filter_strength: float = 0.7
    golden_hour_check: bool = True
    home_lat: float | None = None     # used when a photo has no location
    home_lon: float | None = None
    blink_blur_check: bool = True
    face_checks: bool = True          # eyes open, smiles, facing the camera (finds faces only, never who)
    out_dir: Path | None = None


@dataclass
class Card:
    source: Path
    output: Path | None
    before: int
    after: int
    tier: str
    stars: int
    changes: list
    golden_hour: bool | None
    skipped: str | None = None        # kept for old data; near-same shots are no longer left out
    tip: str | None = None            # one idea for next time (shown while shooting tips are on)
    tips: list = field(default_factory=list)    # every idea, most useful first (the card shows the first)
    finds: list = field(default_factory=list)   # what scored well: thirds, leading lines, golden hour...
    burst_size: int = 1               # how many near-same shots this one was taken with
    best_of_burst: bool = False       # the best of those near-same shots
    kept: bool = False                # saved into the collection (new cards wait until they're kept)
    deleted: bool = False             # its polished copy was deleted
    parts: list = field(default_factory=list)   # (points, name) for how it was shot; they add up to the bonus
    minus: list = field(default_factory=list)   # kept for old data; Good Eye never takes points off
    guides: list = field(default_factory=list)  # the framing guides drawn on the card (see guides.py)


def tips_for(r: metrics.Rating, tilt: float | None = None) -> list[str]:
    """Ideas for a better shot next time, most useful first. `tilt` is the tilt as shot, when r is the polished photo."""
    from .grading import TIPS
    out = []
    if abs(r.tilt if tilt is None else tilt) > 1:
        out.append("Holding the phone level keeps the horizon straight.")
    for p in r.problems:
        if p in TIPS and TIPS[p] not in out and p != "lines":
            out.append(TIPS[p])
    if not r.on_thirds and not r.on_golden_ratio:
        out.append("Placing the subject a third of the way in, or on the golden ratio, gives the photo more room.")
    if r.exposure < 60:
        out.append("Facing a little away from bright light can even out the exposure.")
    if r.sharpness < 60:
        out.append("Bracing your arms or leaning on something helps the photo stay sharp.")
    if "lines" in r.problems:
        out.append(TIPS["lines"])
    if not r.golden_hour and "Blue hour light" not in r.finds:
        out.append("The hour after sunrise or before sunset gives warm, soft golden hour light.")
    return out


def tip_for(r: metrics.Rating) -> str | None:
    t = tips_for(r)
    return t[0] if t else None


def run(paths: Iterable[str | Path], opts: Options | None = None,
        progress: Callable[[int, int, Card], None] | None = None) -> list[Card]:
    opts = opts or Options()
    paths = [Path(p) for p in paths]
    # small copies for scoring and the near-same check; the full photo is opened only to polish it
    images = [photoio.open_small(p) for p in paths]
    # near-same shots (a burst) are all scored and polished on their own merits; the best one is marked
    people = [faces.find_people(im) for im in images] if opts.face_checks else [None] * len(images)
    burst_of: dict[int, tuple[int, bool]] = {}
    if opts.blink_blur_check and len(images) > 1:
        for group in duplicates.bursts(images):
            best = duplicates.keep_best(images, group, people)
            for i in group:
                burst_of[i] = (len(group), i == best)
    cards = []
    for i, (p, im) in enumerate(zip(paths, images)):
        info = photoio.read_info(p)
        lat, lon = info.lat, info.lon
        if lat is None and opts.home_lat is not None:
            lat, lon = opts.home_lat, opts.home_lon
        gh = sun.is_golden_hour(info.taken, lat, lon) if opts.golden_hour_check else None
        elev = None
        if opts.golden_hour_check and info.taken is not None and lat is not None:
            try:
                elev = sun.sun_elevation(info.taken, lat, lon)
            except Exception:
                elev = None
        before = metrics.rate(im, gh, elev, people=people[i])
        s = opts.settings if not opts.auto else polish.Settings(strength=opts.settings.strength,
                                                                 straighten=opts.settings.straighten)
        full = photoio.open_photo(p)
        res = polish.polish(full, s, preview=im)
        out_im = filters.apply(res.image, opts.filter_name, opts.filter_strength)
        small_after = res.image.copy(); small_after.thumbnail((1024, 1024))
        after = metrics.rate(small_after, gh, elev, people=people[i])  # filters change the look, not the score
        if info.taken is not None:            # the photo's own time, for telling sunrise from sunset
            before.taken_hour = after.taken_hour = info.taken.hour
        t = rarity.tier_for(max(after.score, before.score))    # the tier always matches the score shown
        out_dir = opts.out_dir or (p.parent / "Polished")
        out_dir.mkdir(parents=True, exist_ok=True)
        out = out_dir / (p.stem + "_goodeye.jpg")
        k = 2
        while out.exists():                  # never write over an earlier copy, which may be a saved card
            out = out_dir / f"{p.stem}_{k}_goodeye.jpg"; k += 1
        out_im.save(out, quality=94)
        changes = list(res.changes)
        del full, out_im, res
        if gh:
            changes.append(("Golden hour light", "taken near sunrise or sunset, so it gets a light bonus"))
        size, best = burst_of.get(i, (1, False))
        shown = after if after.score >= before.score else before     # the parts match the score on the card
        card = Card(p, out, before.score, shown.score, t, rarity.STARS[t], changes, gh,
                    tip=(tips_for(after, before.tilt) or [None])[0], tips=tips_for(after, before.tilt),
                    finds=list(after.notes),
                    burst_size=size, best_of_burst=best, parts=[tuple(x) for x in shown.parts],
                    minus=[tuple(x) for x in shown.minus], guides=shown.guides)
        cards.append(card)
        if progress:
            progress(i + 1, len(paths), card)
    return cards


def summary(cards: list[Card]) -> dict:
    done = [c for c in cards if c.skipped is None]
    tiers = {t: sum(1 for c in done if c.tier == t) for t in rarity.TIERS}
    gain = (sum(c.after for c in done) - sum(c.before for c in done)) / max(1, len(done))
    return {"polished": len(done), "skipped": len(cards) - len(done), "tiers": tiers,
            "bursts": sum(1 for c in done if c.best_of_burst),
            "average_gain": round(gain, 1)}
