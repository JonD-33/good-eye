"""Card tiers (Quartz to the secret Masterpiece), earned from a photo's ratings."""
from __future__ import annotations
from .metrics import Rating

TIERS = ["Quartz", "Sapphire", "Emerald", "Ruby", "Diamond", "Masterpiece"]
STARS = {n: i + 1 for i, n in enumerate(TIERS)}
SECRET = "Masterpiece"


def tier(r: Rating) -> str:
    s = r.score
    steady = r.level >= 70 and r.sharpness >= 60 and r.exposure >= 60
    if (r.on_golden_ratio and s >= 96 and r.sharpness >= 85 and r.exposure >= 85
            and r.level >= 90):
        return "Masterpiece"
    if r.on_golden_ratio and s >= 90 and r.sharpness >= 75:
        return "Diamond"
    if r.on_golden_ratio and s >= 82:
        return "Ruby"
    if r.on_thirds and s >= 75:
        return "Emerald"
    if steady and s >= 65:
        return "Sapphire"
    return "Quartz"
