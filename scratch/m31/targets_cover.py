"""Which ~1-3 deg targets cross which fixed camera field, Aug-Dec 2026: minutes per night in frame (dark,
alt > 15) at the 1st of each month, and the median off-axis angle. Cameras by model and its epoch."""
import sys, datetime as dt, numpy as np
import os
sys.path.insert(0, os.path.expanduser("~/astro"))
from astro.skyglow import CameraModel as CM
LAT, LON = np.radians(51.395), -0.292
ns = {"np": np, "LAT": LAT, "LON": LON}
src = open("m31_season.py").read(); exec(src[src.index("def sun_alt"):src.index("d0 =")], ns)
cams = {"astro-e3": ("astrocam-1013.json", 2304, 1296, "08-20..10-16"), "astro-e5": ("astrocam-1115.json", 2304, 1296, "10-18.."),
        "v3w": ("v3w-1216.json", 2304, 1296, "10-29.."), "hq16": ("hq16-1211.json", 2028, 1520, "12-07..")}
T = [("M31 Andromeda", 10.68, 41.27, "3x1 gal"), ("M45 Pleiades", 56.75, 24.12, "2 OC+refl"), ("IC1805 Heart", 38.2, 61.45, "2.5 Ha"),
     ("IC1848 Soul", 42.8, 60.4, "2 Ha"), ("h+chi Per", 34.75, 57.13, "1 OC pair"), ("Mel20 alpha Per", 51.7, 49.9, "3 OC"),
     ("M81/M82", 148.9, 69.07, "0.6 gal pair"), ("M33 Triangulum", 23.46, 30.66, "1 gal lowSB"), ("NGC7000 N.America", 314.7, 44.3, "2 Ha"),
     ("NGC1499 California", 60.4, 36.4, "2.5 Ha"), ("Kemble's Cascade", 56.0, 63.0, "2.5 asterism"), ("Stock 2", 33.6, 59.5, "1 OC"),
     ("M44 Beehive", 130.1, 19.67, "1.5 OC"), ("Hyades", 66.75, 15.87, "5 OC"), ("Coathanger Cr399", 291.3, 20.1, "1 asterism"),
     ("M101 Pinwheel", 210.8, 54.35, "0.5 gal lowSB"), ("Mel111 Coma", 186.0, 26.0, "5 OC"), ("NGC7789+M52 Cas", 359.3, 56.7, "0.3 OCs"),
     ("IC1396 Elephant", 324.7, 57.5, "3 Ha"), ("M42 Orion", 83.8, -5.4, "1 neb bright")]
models = {k: (CM(f), w, h) for k, (f, w, h, _) in cams.items()}
def enu_at(ra, de, t):
    ra, de = np.radians(ra), np.radians(de); jd = t.timestamp() / 86400 + 2440587.5
    H = np.radians((280.46061837 + 360.98564736629 * (jd - 2451545)) % 360) + np.radians(LON) - ra
    return np.array([-np.cos(de) * np.sin(H), np.sin(de) * np.cos(LAT) - np.cos(de) * np.cos(H) * np.sin(LAT),
                     np.sin(de) * np.sin(LAT) + np.cos(de) * np.cos(H) * np.cos(LAT)])
months = [dt.date(2026, m, 1) for m in (8, 9, 10, 11, 12)]
print("minutes/night in frame on the 1st of Aug..Dec (dark, alt>15); best camera(s)")
for name, ra, de, kind in T:
    row = []
    for k, (m, w, h) in models.items():
        mins = []
        for day in months:
            c = 0
            for s in range(0, 24 * 60, 15):
                t = dt.datetime(day.year, day.month, day.day, 12, tzinfo=dt.timezone.utc) + dt.timedelta(minutes=s)
                if ns["sun_alt"](t) > -12: continue
                v = enu_at(ra, de, t)
                if v[2] < np.sin(np.radians(15)): continue
                if np.arccos(np.clip(v @ m.b, -1, 1)) > np.pi / 2: continue
                x, y = m.project(v)
                if 40 <= x < w - 40 and 40 <= y < h - 40: c += 15
            mins.append(c)
        if any(mins): row.append(f"{k}[" + "/".join(str(c // 60) + "h" if c >= 60 else str(c) for c in mins) + "]")
    print(f"{name:20s} {kind:14s} " + ("  ".join(row) if row else "-- none"))
