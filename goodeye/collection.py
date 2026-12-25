"""The card collection, unlocks and settings, saved as one small JSON file on the device."""
from __future__ import annotations
import json, os
from dataclasses import dataclass, field, asdict
from pathlib import Path
from .rarity import TIERS, SECRET

UNLOCKS = [  # (name, tier needed, how many)
    ("Aurora card frame", "Ruby", 5),
    ("Ember card frame", "Emerald", 10),
    ("Diamond shine reveal", "Diamond", 3),
    ("Honey filter look", "Sapphire", 20),
]


@dataclass
class Settings:
    card_reveal: bool = True
    rarities: bool = True
    shooting_tips: bool = True        # on from the start; one switch in Settings turns them off
    tips_hint_seen: bool = False      # the one-time pointer to that switch
    version: int = 2
    blink_blur_check: bool = True
    golden_hour_check: bool = True
    home_lat: float | None = None
    home_lon: float | None = None
    card_back: str = "Indigo"         # the inside of the cards; see goodeye/cardbacks.py
    shutter_sound: bool = True        # the camera clicks on each shot; one switch in Settings turns it off


@dataclass
class Store:
    cards: list = field(default_factory=list)     # {"path", "tier", "score"}
    unlocked: list = field(default_factory=list)
    settings: Settings = field(default_factory=Settings)
    seen_secret: bool = False
    pending: list = field(default_factory=list)   # polished copies not saved yet; cleared when kept or deleted
    photos_seen: int = 0          # photos graded on this install, for the one-time "You've got a Good Eye" boost
    good_eye_given: bool = False  # that boost happens once per install


def data_dir() -> Path:
    d = os.environ.get("FLET_APP_STORAGE_DATA") or os.path.join(Path.home(), ".goodeye")
    p = Path(d); p.mkdir(parents=True, exist_ok=True); return p


def load(path: Path | None = None) -> Store:
    path = path or data_dir() / "goodeye.json"
    if not path.exists():
        return Store()
    raw = json.loads(path.read_text(encoding="utf-8"))
    s = Store(cards=raw.get("cards", []), unlocked=raw.get("unlocked", []),
              seen_secret=raw.get("seen_secret", False), pending=raw.get("pending", []),
              photos_seen=raw.get("photos_seen", 0), good_eye_given=raw.get("good_eye_given", False))
    raw_set = raw.get("settings", {})
    s.settings = Settings(**{k: v for k, v in raw_set.items() if k in Settings.__annotations__})
    if raw_set.get("version", 1) < 2:      # tips used to start off; they now start on
        s.settings.shooting_tips = True; s.settings.version = 2
    return s


def save(store: Store, path: Path | None = None) -> None:
    path = path or data_dir() / "goodeye.json"
    path.write_text(json.dumps(asdict(store), indent=1), encoding="utf-8")


def counts(store: Store) -> dict:
    return {t: sum(1 for c in store.cards if c["tier"] == t) for t in TIERS}


def add_cards(store: Store, new_cards) -> dict:
    """Adds polished cards. Returns what's new: unlocks earned and a first Masterpiece."""
    for c in new_cards:
        if c.skipped is None and c.output:
            store.cards.append({"path": str(c.output), "tier": c.tier, "score": c.after,
                                "parts": [list(x) for x in getattr(c, "parts", [])],
                                "changes": [list(x) for x in (c.changes or [])][:3],
                                "minus": [list(x) for x in getattr(c, "minus", [])],
                                "guides": list(getattr(c, "guides", None) or [])})
    n = counts(store)
    earned = []
    for name, tier, need in UNLOCKS:
        if name not in store.unlocked and n[tier] >= need:
            store.unlocked.append(name); earned.append(name)
    first_secret = n[SECRET] > 0 and not store.seen_secret
    if first_secret:
        store.seen_secret = True
    return {"unlocked": earned, "first_masterpiece": first_secret}


def is_copy(path) -> bool:
    """Only Good Eye's own polished copies can ever be deleted, never an original photo."""
    return Path(str(path)).name.endswith("_goodeye.jpg")


GOOD_EYE = "You've got a Good Eye"
GOOD_EYE_FROM, GOOD_EYE_BY = 10, 20      # it lands somewhere in a new user's first 10 to 20 photos


def good_eye_boost(store: Store, new_cards):
    """Once per install: the best photo among a new user's first 10 to 20 is lifted to Diamond, or to
    Masterpiece if it already scored 85 or more. The lift shows openly as its own bonus line,
    "You've got a Good Eye", so the parts on the card still add up to the BONUS total.
    Returns the card that got it, or None."""
    from . import rarity
    cards = [c for c in new_cards if c.skipped is None and c.output]
    before = store.photos_seen
    store.photos_seen = before + len(cards)
    if store.good_eye_given or not cards or before >= GOOD_EYE_BY or store.photos_seen < GOOD_EYE_FROM:
        return None
    store.good_eye_given = True
    best = max(cards, key=lambda c: c.after)
    target = rarity.FLOOR["Masterpiece"] if best.after >= 85 else rarity.FLOOR["Diamond"]
    lift = target - best.after
    if lift <= 0:                     # already a Diamond or better: they've had the moment
        return None
    best.parts = [(lift, GOOD_EYE)] + [tuple(x) for x in (best.parts or [])]
    best.after = target
    best.tier = rarity.tier_for(target); best.stars = rarity.STARS[best.tier]
    return best


def add_pending(store: Store, new_cards) -> None:
    """New cards wait here until they're kept; ones never kept are deleted."""
    for c in new_cards:
        if c.skipped is None and c.output and str(c.output) not in store.pending:
            store.pending.append(str(c.output))


def keep(store: Store, card) -> dict:
    """Saves one card into the collection."""
    p = str(card.output)
    if p in store.pending:
        store.pending.remove(p)
    if any(c["path"] == p for c in store.cards):
        return {"unlocked": [], "first_masterpiece": False}
    return add_cards(store, [card])


def delete_copy(store: Store, path) -> bool:
    """Deletes one polished copy (and its card). The original photo is never touched."""
    p = str(path)
    if p in store.pending:
        store.pending.remove(p)
    store.cards = [c for c in store.cards if c["path"] != p]
    if not is_copy(p):
        return False
    try:
        Path(p).unlink()
    except FileNotFoundError:
        pass
    return True


def purge_pending(store: Store) -> int:
    """Copies left unsaved when the app last closed are deleted on the next start."""
    n = 0
    for p in list(store.pending):
        n += delete_copy(store, p)
    store.pending = []
    return n


def next_unlock(store: Store):
    n = counts(store)
    left = [(name, tier, need, n[tier]) for name, tier, need in UNLOCKS if name not in store.unlocked]
    if not left:
        return None
    return max(left, key=lambda x: x[3] / x[2])
