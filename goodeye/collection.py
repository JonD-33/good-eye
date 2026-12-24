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


@dataclass
class Store:
    cards: list = field(default_factory=list)     # {"path", "tier", "score"}
    unlocked: list = field(default_factory=list)
    settings: Settings = field(default_factory=Settings)
    seen_secret: bool = False


def data_dir() -> Path:
    d = os.environ.get("FLET_APP_STORAGE_DATA") or os.path.join(Path.home(), ".goodeye")
    p = Path(d); p.mkdir(parents=True, exist_ok=True); return p


def load(path: Path | None = None) -> Store:
    path = path or data_dir() / "goodeye.json"
    if not path.exists():
        return Store()
    raw = json.loads(path.read_text(encoding="utf-8"))
    s = Store(cards=raw.get("cards", []), unlocked=raw.get("unlocked", []),
              seen_secret=raw.get("seen_secret", False))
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
            store.cards.append({"path": str(c.output), "tier": c.tier, "score": c.after})
    n = counts(store)
    earned = []
    for name, tier, need in UNLOCKS:
        if name not in store.unlocked and n[tier] >= need:
            store.unlocked.append(name); earned.append(name)
    first_secret = n[SECRET] > 0 and not store.seen_secret
    if first_secret:
        store.seen_secret = True
    return {"unlocked": earned, "first_masterpiece": first_secret}


def next_unlock(store: Store):
    n = counts(store)
    left = [(name, tier, need, n[tier]) for name, tier, need in UNLOCKS if name not in store.unlocked]
    if not left:
        return None
    return max(left, key=lambda x: x[3] / x[2])
