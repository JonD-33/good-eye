"""Sun position worked out on the device (NOAA formulas), for the golden hour check.

Golden hour here means the sun is between 4 degrees below and 6 degrees above the
horizon, which is roughly the hour after sunrise and the hour before sunset.
"""
from __future__ import annotations
import math
from datetime import datetime, timezone

GOLDEN_LOW, GOLDEN_HIGH = -4.0, 6.0


def sun_elevation(when: datetime, lat: float, lon: float) -> float:
    """Sun elevation in degrees. `when` must be timezone-aware (or UTC)."""
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    u = when.astimezone(timezone.utc)
    jd = u.timestamp() / 86400.0 + 2440587.5
    t = (jd - 2451545.0) / 36525.0
    l0 = (280.46646 + t * (36000.76983 + 0.0003032 * t)) % 360
    m = 357.52911 + t * (35999.05029 - 0.0001537 * t)
    e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t)
    mr = math.radians(m)
    c = (math.sin(mr) * (1.914602 - t * (0.004817 + 0.000014 * t))
         + math.sin(2 * mr) * (0.019993 - 0.000101 * t) + math.sin(3 * mr) * 0.000289)
    true_long = l0 + c
    omega = 125.04 - 1934.136 * t
    app_long = true_long - 0.00569 - 0.00478 * math.sin(math.radians(omega))
    eps0 = 23 + (26 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60) / 60
    eps = eps0 + 0.00256 * math.cos(math.radians(omega))
    decl = math.asin(math.sin(math.radians(eps)) * math.sin(math.radians(app_long)))
    y = math.tan(math.radians(eps / 2)) ** 2
    l0r = math.radians(l0)
    eq_time = 4 * math.degrees(y * math.sin(2 * l0r) - 2 * e * math.sin(mr)
                               + 4 * e * y * math.sin(mr) * math.cos(2 * l0r)
                               - 0.5 * y * y * math.sin(4 * l0r) - 1.25 * e * e * math.sin(2 * mr))
    minutes = u.hour * 60 + u.minute + u.second / 60
    true_solar = (minutes + eq_time + 4 * lon) % 1440
    ha = true_solar / 4 - 180
    lat_r = math.radians(lat)
    cos_zen = (math.sin(lat_r) * math.sin(decl)
               + math.cos(lat_r) * math.cos(decl) * math.cos(math.radians(ha)))
    zen = math.degrees(math.acos(max(-1.0, min(1.0, cos_zen))))
    return 90.0 - zen


def is_golden_hour(when: datetime | None, lat: float | None, lon: float | None) -> bool | None:
    """True or False, or None when the photo lacks a time or a place."""
    if when is None or lat is None or lon is None:
        return None
    el = sun_elevation(when, lat, lon)
    return GOLDEN_LOW <= el <= GOLDEN_HIGH
