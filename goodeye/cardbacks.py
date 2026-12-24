"""The colours you can pick for the inside of the cards (Settings > Card back).
Each back is a top and bottom colour for a gradient; Clear lets the app show through."""
from __future__ import annotations

DEFAULT = "Indigo"
BACKS = {                      # name: (top, bottom) as RGB
    "Indigo": ((52, 36, 128), (18, 14, 48)),
    "Clear": None,
    "White": ((252, 252, 254), (222, 224, 234)),
    "Black": ((22, 23, 30), (8, 8, 12)),
    "Red": ((214, 48, 64), (96, 12, 30)),
    "Orange": ((246, 136, 44), (150, 54, 12)),
    "Yellow": ((248, 212, 66), (176, 124, 12)),
    "Green": ((44, 176, 96), (10, 74, 42)),
    "Blue": ((52, 136, 234), (14, 42, 112)),
    "Violet": ((156, 76, 226), (62, 20, 112)),
}
CLEAR_SHARE = ((70, 52, 130), (26, 20, 52))     # a shared picture can't be see-through, so Clear shares as frosted purple
PLATE = (10, 9, 20, 178)                         # the dark plate behind card text, so it reads on every back


def pick(name: str | None) -> str:
    return name if name in BACKS else DEFAULT


def colors(name: str | None, for_share: bool = False):
    """(top, bottom) for a back, or None for Clear in the app."""
    b = BACKS[pick(name)]
    if b is None and for_share:
        return CLEAR_SHARE
    return b


def hexc(rgb, alpha: int | None = None) -> str:
    h = "#" + "".join(f"{v:02X}" for v in rgb)
    return h if alpha is None else "#" + f"{alpha:02X}" + h[1:]
