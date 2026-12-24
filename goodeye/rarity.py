"""Card tiers (Quartz to the secret Masterpiece), earned from a photo's ratings."""
from __future__ import annotations
from .metrics import Rating

TIERS = ["Quartz", "Sapphire", "Emerald", "Ruby", "Diamond", "Masterpiece"]
STARS = {n: i + 1 for i, n in enumerate(TIERS)}
SECRET = "Masterpiece"


# The tier follows the score out of 100: the lowest score for each tier.
FLOOR = {"Quartz": 0, "Sapphire": 60, "Emerald": 70, "Ruby": 80, "Diamond": 90, "Masterpiece": 97}


def tier_for(score: int) -> str:
    return [t for t in TIERS if score >= FLOOR[t]][-1]


def tier(r: Rating) -> str:
    return tier_for(r.score)
