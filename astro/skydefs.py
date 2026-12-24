"""skydefs — the sky objects astro's annotated stills and splay's overlays both
draw, defined once (astro-science + splay, 2026-12-24), so a label in splay
sits where the same label sits on a night page.

ICRS J2000 degrees. Sizes are visual extents in arcmin (major, minor) with
the major axis's position angle east of north: for drawing outlines, not
photometry.

    STARS        name -> (ra, dec): astro.skypos.BRIGHT_NORTH, the bright
                 stars bin/derot-annotate names, and a few more navigational
                 northern stars. Stars only.
    ASTERISMS    name -> (ra, dec): labelled points that are not one star.
    DSOS         name -> {ra, dec, maj, min, pa, kind, label?}
    MILKY_WAY_B  the galactic latitudes drawn as the Milky Way band (deg).
    galactic_line(b, step)    (ra, dec) arrays along galactic latitude b.
    outline(dso, n)           (ra, dec) arrays: a DSO's ellipse on the sky.

derot-annotate's 24-name STARS = STARS (its 21 stars, same values) plus
ASTERISMS["Orion's belt"] plus DSOS["M42"] and DSOS["M45"] (labels "Orion
Nebula", "Pleiades").
"""
from __future__ import annotations

import numpy as np

from astro.skypos import BRIGHT_NORTH

# bin/derot-annotate's bright stars, with its values (2026-11-13).
_ANNOTATE = {
    "Betelgeuse": (88.79, 7.41), "Rigel": (78.63, -8.20), "Bellatrix": (81.28, 6.35),
    "Saiph": (86.94, -9.67), "Sirius": (101.29, -16.72), "Procyon": (114.83, 5.23),
    "Aldebaran": (68.98, 16.51), "Pollux": (116.33, 28.03), "Castor": (113.65, 31.89),
    "Capella": (79.17, 46.00), "Regulus": (152.09, 11.97), "Fomalhaut": (344.41, -29.62),
    "Altair": (297.70, 8.87), "Vega": (279.23, 38.78), "Deneb": (310.36, 45.28),
    "Antares": (247.35, -26.43), "Spica": (201.30, -11.16), "Arcturus": (213.92, 19.18),
    "Diphda": (10.90, -17.99), "Hamal": (31.79, 23.46), "Mira": (34.84, -2.98),
}
# More navigational northern stars, Hipparcos J2000 (typed 12-24, splay #1191).
_MORE = {
    "Thuban": (211.0973, 64.3758), "Rastaban": (262.6082, 52.3014),
    "Errai": (354.8366, 77.6323), "Sadr": (305.5571, 40.2567),
    "Albireo": (292.6803, 27.9597), "Alpheratz": (2.0969, 29.0904),
    "Mirach": (17.4330, 35.6206), "Almach": (30.9748, 42.3297),
    "nu And": (12.4535, 41.0789), "Menkalinan": (89.8822, 44.9474),
    "Elnath": (81.5730, 28.6074), "Alphecca": (233.6720, 26.7147),
    "Denebola": (177.2649, 14.5721), "Scheat": (345.9436, 28.0828),
    "Markab": (346.1902, 15.2053), "Algenib": (3.3090, 15.1836),
    "Enif": (326.0465, 9.8750), "Rasalhague": (263.7336, 12.5600),
}

STARS = {name: (ra, dec) for name, ra, dec, *_ in BRIGHT_NORTH}
for _d in (_ANNOTATE, _MORE):
    for _n, _p in _d.items():
        STARS.setdefault(_n, _p)

ASTERISMS = {"Orion's belt": (84.05, -1.20)}

# M31/M32/M110 positions and M31's extent/PA: scratch/m31/m31_crop.py
# (astro-science). The rest: standard J2000 catalogue values (12-24).
DSOS = {
    "M31":  dict(ra=10.6847, dec=41.2687, maj=190, min=60, pa=35, kind="galaxy"),
    "M32":  dict(ra=10.674, dec=40.865, maj=8.7, min=6.5, pa=170, kind="galaxy"),
    "M110": dict(ra=10.092, dec=41.685, maj=21.9, min=10.9, pa=170, kind="galaxy"),
    "M33":  dict(ra=23.4621, dec=30.6599, maj=70.8, min=41.7, pa=23, kind="galaxy"),
    "M81":  dict(ra=148.8882, dec=69.0653, maj=26.9, min=14.1, pa=157, kind="galaxy"),
    "M82":  dict(ra=148.9685, dec=69.6797, maj=11.2, min=4.3, pa=65, kind="galaxy"),
    "M101": dict(ra=210.8023, dec=54.3489, maj=28.8, min=26.9, pa=0, kind="galaxy"),
    "M51":  dict(ra=202.4696, dec=47.1952, maj=11.2, min=6.9, pa=163, kind="galaxy"),
    "NGC 869": dict(ra=34.750, dec=57.133, maj=30, min=30, pa=0, kind="cluster", label="h Per"),
    "NGC 884": dict(ra=35.583, dec=57.150, maj=30, min=30, pa=0, kind="cluster", label="chi Per"),
    "Mel 20": dict(ra=51.68, dec=49.86, maj=185, min=185, pa=0, kind="cluster", label="alpha Per cluster"),
    "M45":  dict(ra=56.75, dec=24.12, maj=110, min=110, pa=0, kind="cluster", label="Pleiades"),
    "M44":  dict(ra=130.10, dec=19.67, maj=95, min=95, pa=0, kind="cluster", label="Beehive"),
    "M36":  dict(ra=84.075, dec=34.140, maj=12, min=12, pa=0, kind="cluster"),
    "M37":  dict(ra=88.075, dec=32.553, maj=24, min=24, pa=0, kind="cluster"),
    "M38":  dict(ra=82.17, dec=35.83, maj=21, min=21, pa=0, kind="cluster"),
    "M39":  dict(ra=323.0, dec=48.43, maj=32, min=32, pa=0, kind="cluster"),
    "M52":  dict(ra=351.20, dec=61.59, maj=13, min=13, pa=0, kind="cluster"),
    "M103": dict(ra=23.342, dec=60.658, maj=6, min=6, pa=0, kind="cluster"),
    "M13":  dict(ra=250.4235, dec=36.4613, maj=20, min=20, pa=0, kind="globular"),
    "M92":  dict(ra=259.2808, dec=43.1359, maj=14, min=14, pa=0, kind="globular"),
    "M57":  dict(ra=283.3963, dec=33.0292, maj=1.4, min=1.0, pa=0, kind="nebula", label="Ring"),
    "M27":  dict(ra=299.9016, dec=22.7211, maj=8.0, min=5.7, pa=0, kind="nebula", label="Dumbbell"),
    "M42":  dict(ra=83.82, dec=-5.39, maj=85, min=60, pa=0, kind="nebula", label="Orion Nebula"),
    "NGC 7000": dict(ra=314.75, dec=44.53, maj=120, min=100, pa=0, kind="nebula", label="North America"),
    "IC 1805": dict(ra=38.175, dec=61.45, maj=60, min=60, pa=0, kind="nebula", label="Heart"),
    "IC 1848": dict(ra=42.80, dec=60.43, maj=60, min=30, pa=0, kind="nebula", label="Soul"),
}

MILKY_WAY_B = (-10, -5, 0, 5, 10)


def galactic_line(b, step=1.0):
    """(ra, dec) degree arrays along galactic latitude b, l = 0..360."""
    from astropy.coordinates import SkyCoord
    import astropy.units as u
    l = np.arange(0.0, 360.0 + step / 2, step)
    c = SkyCoord(l=l * u.deg, b=np.full_like(l, float(b)) * u.deg, frame="galactic").icrs
    return c.ra.deg, c.dec.deg


def outline(dso, n=72):
    """(ra, dec) degree arrays tracing a DSO's ellipse (name or dict): the
    ellipse is laid out on the tangent plane at its centre and mapped back
    to the sphere (inverse gnomonic), so it stays right at any declination."""
    o = DSOS[dso] if isinstance(dso, str) else dso
    t = np.linspace(0, 2 * np.pi, n + 1)
    a, b, pa = np.radians(o["maj"] / 120), np.radians(o["min"] / 120), np.radians(o["pa"])
    u_, w_ = a * np.cos(t), b * np.sin(t)               # along major, minor
    xi = u_ * np.sin(pa) + w_ * np.cos(pa)              # east
    eta = u_ * np.cos(pa) - w_ * np.sin(pa)             # north
    ra0, d0 = np.radians(o["ra"]), np.radians(o["dec"])
    rho = np.hypot(xi, eta)
    c = np.arctan(rho)
    with np.errstate(invalid="ignore", divide="ignore"):
        dec = np.arcsin(np.cos(c) * np.sin(d0) + np.where(rho > 0, eta * np.sin(c) * np.cos(d0) / rho, 0))
        ra = ra0 + np.arctan2(xi * np.sin(c), rho * np.cos(d0) * np.cos(c) - eta * np.sin(d0) * np.sin(c))
    return np.degrees(ra) % 360, np.degrees(dec)
