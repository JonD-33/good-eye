"""Milestones: moments worth a celebration, like a first golden spiral or 10 Rubies (FJ, Dec 26).

Each one is earned once and kept in the collection's store. Some come from the photos Good Eye grades (a first
golden spiral, every framing guide), some from the cards you save (10, 30 and 50 of a gem; 3, 5 and 10
Masterpieces, which are rare), and one from the camera (a first Sport mode burst)."""
from __future__ import annotations

from .rarity import TIERS

PLURAL = {"Quartz": "Quartz cards", "Sapphire": "Sapphires", "Emerald": "Emeralds", "Ruby": "Rubies",
          "Diamond": "Diamonds", "Masterpiece": "Masterpieces"}
STEPS = {t: (3, 5, 10) if t == "Masterpiece" else (10, 30, 50) for t in TIERS}
GUIDES = ["golden spiral", "rule of thirds", "leading lines", "symmetry", "diagonal lines", "level horizon",
          "natural frame"]


def _all():
    """(key, title, what it's for, how many there are of it, how many it needs)."""
    def have(store, what):
        if what == "graded":
            return store.photos_seen
        if what == "spiral":
            return int("golden spiral" in store.seen_parts)
        if what == "guides":
            return sum(1 for g in GUIDES if g in store.seen_parts)
        if what == "sport":
            return store.sport_bursts
        if what == "saved":
            return len(store.cards)
        if what.startswith("seen:"):
            return int(what[5:] in store.seen_tiers)
        if what.startswith("count:"):
            t = what[6:]
            return sum(1 for c in store.cards if c.get("tier") == t)
        return 0
    out = [("first-photo", "First photo graded", "Good Eye graded your first photo.", "graded", 1),
           ("first-spiral", "First golden spiral", "A subject right at the eye of the golden spiral.", "spiral", 1),
           ("first-ruby", "First Ruby", "A photo scored 80 or more.", "seen:Ruby", 1),
           ("first-diamond", "First Diamond", "A photo scored 90 or more.", "seen:Diamond", 1),
           ("first-masterpiece", "First Masterpiece", "A photo scored 97 or more.", "seen:Masterpiece", 1),
           ("all-guides", "Every framing guide", "All 7 framing guides earned at least once.", "guides", len(GUIDES)),
           ("first-sport", "First Sport mode burst", "10 photos in a row with Sport mode.", "sport", 1),
           ("saved-50", "50 cards saved", "50 cards in your collection.", "saved", 50)]
    for t in TIERS:
        for n in STEPS[t]:
            out.append((f"{t.lower()}-{n}", f"{n} {PLURAL[t]}", f"{n} {PLURAL[t]} saved in your collection.",
                        f"count:{t}", n))
    return out, have


def progress(store):
    """Every milestone as (title, what it's for, how many you have, how many it needs, earned)."""
    items, have = _all()
    return [(title, desc, min(have(store, what), need), need, key in store.milestones)
            for key, title, desc, what, need in items]


def check(store, celebrate=True):
    """Marks every milestone now reached. Returns the new ones as (title, what it's for), to celebrate."""
    items, have = _all()
    new = []
    for key, title, desc, what, need in items:
        if key not in store.milestones and have(store, what) >= need:
            store.milestones.append(key)
            new.append((title, desc))
    return new if celebrate else []


def note_graded(store, cards):
    """Remembers what the new photos earned: the bonus parts (for a first golden spiral or every guide) and
    the gems. Returns the gems seen for the first time ever, each with its best card from these photos,
    lowest gem first, so each first gets one full reveal."""
    first = {}
    for c in cards:
        if getattr(c, "skipped", None) is not None or not getattr(c, "output", None):
            continue
        for _, name in getattr(c, "parts", None) or []:
            name = str(name).lower()
            if name not in store.seen_parts:
                store.seen_parts.append(name)
        t = c.tier
        if t not in store.seen_tiers:
            if t not in first or c.after > first[t].after:
                first[t] = c
    for t in first:
        store.seen_tiers.append(t)
    return [first[t] for t in TIERS if t in first]


def next_one(store):
    """The unearned count milestone you're closest to, as (title, have, need), or None."""
    left = [(have / need, title, have, need) for title, _, have, need, done in progress(store)
            if not done and need > 1]
    if not left:
        return None
    _, title, have, need = max(left)
    return title, have, need
