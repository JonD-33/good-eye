"""Opening photos and reading the bits of EXIF that Good Eye uses."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from PIL import Image, ImageOps

try:  # HEIC photos (optional, desktop and phone builds that include it)
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:
    pillow_heif = None
try:  # camera RAW files (optional, Windows build)
    import rawpy
except ImportError:
    rawpy = None

RAW_EXT = {".cr2", ".cr3", ".nef", ".arw", ".dng", ".orf", ".rw2", ".raf"}

EXIF_IFD = 0x8769
GPS_IFD = 0x8825
DATETIME_ORIGINAL = 0x9003
OFFSET_TIME_ORIGINAL = 0x9011


@dataclass
class PhotoInfo:
    taken: datetime | None = None      # timezone-aware when the photo says its offset
    lat: float | None = None
    lon: float | None = None


def open_photo(path) -> Image.Image:
    """Open a photo upright (EXIF rotation applied) as RGB. RAW files need rawpy."""
    from pathlib import Path
    if Path(path).suffix.lower() in RAW_EXT:
        if rawpy is None:
            raise ValueError("RAW photos need the Windows version of Good Eye")
        with rawpy.imread(str(path)) as raw:
            return Image.fromarray(raw.postprocess(use_camera_wb=True))
    im = Image.open(path)
    im = ImageOps.exif_transpose(im)
    return im.convert("RGB")


def open_small(path, side: int = 1024) -> Image.Image:
    """A quick, small upright copy for scoring and the near-same check (JPEGs decode at reduced size)."""
    from pathlib import Path
    if Path(path).suffix.lower() in RAW_EXT:
        if rawpy is None:
            raise ValueError("RAW photos need the Windows version of Good Eye")
        with rawpy.imread(str(path)) as raw:
            im = Image.fromarray(raw.postprocess(use_camera_wb=True, half_size=True))
    else:
        im = Image.open(path)
        try:
            im.draft("RGB", (side, side))
        except Exception:
            pass
        im = ImageOps.exif_transpose(im)
    im = im.convert("RGB")
    im.thumbnail((side, side))
    return im


def _dms(v, ref) -> float | None:
    try:
        deg = float(v[0]) + float(v[1]) / 60 + float(v[2]) / 3600
    except (TypeError, ValueError, IndexError, ZeroDivisionError):
        return None
    return -deg if ref in ("S", "W") else deg


def read_info(path) -> PhotoInfo:
    info = PhotoInfo()
    try:
        exif = Image.open(path).getexif()
    except Exception:
        return info
    sub = exif.get_ifd(EXIF_IFD)
    raw = sub.get(DATETIME_ORIGINAL) or exif.get(0x0132)
    if raw:
        try:
            dt = datetime.strptime(str(raw).strip(), "%Y:%m:%d %H:%M:%S")
            off = sub.get(OFFSET_TIME_ORIGINAL)
            if off and len(str(off)) >= 6:
                s = str(off)
                sign = -1 if s[0] == "-" else 1
                dt = dt.replace(tzinfo=timezone(sign * timedelta(hours=int(s[1:3]), minutes=int(s[4:6]))))
            info.taken = dt
        except ValueError:
            pass
    gps = exif.get_ifd(GPS_IFD)
    if gps and 2 in gps and 4 in gps:
        info.lat = _dms(gps[2], gps.get(1, "N"))
        info.lon = _dms(gps[4], gps.get(3, "E"))
    return info
