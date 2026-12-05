"""The science the app already computes, kept here as the benchmark's ground truth.

Section 14 of `index.html` shows these formulas and prints the substitution.
The generator uses the same numbers to *create* the images, which is what makes
every answer verifiable: the truth is in the parameters, not guessed from pixels.

`vtf/selftest.py` re-reads the constants out of `index.html` and fails if these
drift apart, so the benchmark cannot quietly disagree with the page it came from.
"""

from __future__ import annotations

import math

R_EARTH_KM = 6371.0            # volumetric mean radius (IUGG)
MU_EARTH = 398600.4418         # km^3 / s^2
SYNODIC_MONTH_D = 29.530588853

# US EPA PM2.5 breakpoints: (concentration low, high, index low, high)
PM_BREAKS = (
    (0.0, 12.0, 0, 50),
    (12.1, 35.4, 51, 100),
    (35.5, 55.4, 101, 150),
    (55.5, 150.4, 151, 200),
    (150.5, 250.4, 201, 300),
    (250.5, 500.4, 301, 500),
)


def orbit(altitude_km: float) -> dict:
    """Circular orbit: Kepler III, and everything that follows from it."""
    a = R_EARTH_KM + altitude_km
    period_s = 2 * math.pi * math.sqrt(a ** 3 / MU_EARTH)
    speed = math.sqrt(MU_EARTH / a)
    return {
        "altitude_km": altitude_km,
        "period_min": period_s / 60.0,
        "period_h": period_s / 3600.0,
        "speed_km_s": speed,
        "revs_per_day": 86400.0 / period_s,
        "horizon_km": R_EARTH_KM * math.acos(R_EARTH_KM / a),
    }


def aqi_from_pm25(pm: float) -> dict:
    """US EPA piecewise-linear index from a PM2.5 concentration."""
    value = max(0.0, float(pm))
    for c_lo, c_hi, i_lo, i_hi in PM_BREAKS:
        if value <= c_hi:
            aqi = round((i_hi - i_lo) / (c_hi - c_lo) * (value - c_lo) + i_lo)
            return {"aqi": aqi, "c_lo": c_lo, "c_hi": c_hi, "i_lo": i_lo, "i_hi": i_hi}
    return {"aqi": 500, "c_lo": 250.5, "c_hi": 500.4, "i_lo": 301, "i_hi": 500}


def heat_index_c(temp_c: float, rh: float) -> dict:
    """NWS Rothfusz regression, with the two official adjustments."""
    t = temp_c * 9 / 5 + 32
    simple = 0.5 * (t + 61 + (t - 68) * 1.2 + rh * 0.094)
    hi = simple
    adjusted = "none"
    if simple >= 80:
        hi = (-42.379 + 2.04901523 * t + 10.14333127 * rh - 0.22475541 * t * rh
              - 0.00683783 * t * t - 0.05481717 * rh * rh + 0.00122874 * t * t * rh
              + 0.00085282 * t * rh * rh - 0.00000199 * t * t * rh * rh)
        if rh < 13 and 80 <= t <= 112:
            hi -= ((13 - rh) / 4) * math.sqrt((17 - abs(t - 95)) / 17)
            adjusted = "dry"
        elif rh > 85 and 80 <= t <= 87:
            hi += ((rh - 85) / 10) * ((87 - t) / 5)
            adjusted = "humid"
    return {"c": (hi - 32) * 5 / 9, "f": hi, "simple": simple < 80, "adjusted": adjusted}


def subsolar_point(day_of_year: int, utc_hour: float) -> dict:
    """Declination and longitude of the point where the Sun is overhead.

    A two-term ephemeris — accurate to a couple of degrees, which is all the
    terminator task needs, and the task states that limit in its facts.
    """
    geom_mean_long = 280.46 + 0.9856474 * (day_of_year - 1)
    geom_mean_anom = math.radians(357.528 + 0.9856003 * (day_of_year - 1))
    ecliptic_long = math.radians(geom_mean_long
                                + 1.915 * math.sin(geom_mean_anom)
                                + 0.020 * math.sin(2 * geom_mean_anom))
    obliquity = math.radians(23.4397)
    declination = math.degrees(math.asin(math.sin(obliquity) * math.sin(ecliptic_long)))
    longitude = -15.0 * (utc_hour - 12.0)
    return {"declination_deg": declination, "longitude_deg": ((longitude + 180) % 360) - 180}


def great_circle_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R_EARTH_KM * math.asin(min(1.0, math.sqrt(h)))
