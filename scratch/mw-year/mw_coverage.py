"""Milky Way through the year: which galactic longitudes each camera had in frame on clear dark nights,
2026-06-09..12-23 (astro-science, Peter 12-24 "go, coverage map"). No frames read: camera models per
epoch (astrocam per-night/epoch models; eclipticam-v3w lens model + the position registry's per-epoch
pointing; hq16 epochs 3-5), the ephemeris, and the one-dark-hour clarity record (dark-hours.csv).
For each night, every 10 min with the Sun below -12 deg: points on the band (b = -10, -5, 0, +5, +10)
in frame AND above 10 deg altitude count 10 min x (fraction of the 5 in frame). A night counts as
clear at clarity >= 0.75; nights with no record are drawn grey. Output: coverage.csv, coverage.png.
usage (muppet, astro venv): mw_coverage.py"""
import sys, os, csv, json, numpy as np, datetime as dt, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser("~/astro")); from astro.skyglow import CameraModel
from astropy.coordinates import SkyCoord, get_sun, EarthLocation, AltAz; from astropy.time import Time; import astropy.units as u
A = os.path.expanduser("~/astro"); BIG = "/mnt/bigstore/astro-data"
LAT, LON = np.radians(51.3948), -0.2923
L = np.arange(0, 360, 2.0); B = np.array([-10, -5, 0, 5, 10.0])
g = SkyCoord(l=np.repeat(L, len(B)) * u.deg, b=np.tile(B, len(L)) * u.deg, frame="galactic").icrs
RA, DE = g.ra.rad, g.dec.rad
def enu(t):                                   # J2000 RA/Dec -> ENU at t (no precession: coverage only)
    jd = t.timestamp() / 86400 + 2440587.5; gmst = np.radians((280.46061837 + 360.98564736629 * (jd - 2451545)) % 360)
    H = gmst + np.radians(LON) - RA
    return np.stack([-np.cos(DE) * np.sin(H), np.sin(DE) * np.cos(LAT) - np.cos(DE) * np.cos(H) * np.sin(LAT),
                     np.sin(DE) * np.sin(LAT) + np.cos(DE) * np.cos(H) * np.cos(LAT)], -1)
def jl(p): return json.load(open(p))
reg = jl(f"{A}/eclipticam-v3w/camera.json")["position_registry"]; v3lens = jl(f"{A}/eclipticam-v3w/cammodel-2026-10-07.json")
def v3w_model(night):
    for k in sorted(reg, key=int):
        a, _, b = reg[k]["dates"].partition("..")
        if (not a or night >= a[:10]) and (not b or night < b[:10] or (night == b[:10] and "T" in b)):
            q = dict(v3lens); pt = reg[k]["pointing"]
            q.update(az0=np.radians(pt["az0_deg"]), alt0=np.radians(pt["alt0_deg"]), roll=np.radians(pt["roll_deg"]), f=pt["f_px"])
            return CameraModel(q), f"v3w e{k}"
    return None, ""
ac9 = f"{A}/astrocam/cammodel-2026-09-22.json"; ac5 = os.path.expanduser("~/tmp/m31/astrocam-1115.json")
def astrocam_model(night):
    if night < "2026-07-29" or night == "2026-10-17": return None, ""         # imx219 era, 10-17 refit: no model
    p = f"{BIG}/astrocam-frames/{night}/skyglow-cammodel.json"
    if night >= "2026-10-18": return CameraModel(p if os.path.exists(p) else ac5), "astrocam e5"
    return CameraModel(p if os.path.exists(p) else ac9), "astrocam e3" if night >= "2026-08-20" else "astrocam e2 (e3 model)"
hq = os.path.expanduser("~/tmp/m31/hq16-1211.json")
def hq16_model(night): return (CameraModel(hq), "hq16 e3-5") if night >= "2026-11-02" else (None, "")
CAMS = [("astrocam", astrocam_model, 2304, 1296), ("eclipticam-v3w", v3w_model, 2304, 1296), ("eclipticam-hq16", hq16_model, 2028, 1520)]
clar = {r["night"]: float(r["clarity"]) for r in csv.DictReader(open("dark-hours.csv")) if r["clarity"]}
loc = EarthLocation(lat=51.3948 * u.deg, lon=LON * u.deg)
nights = [dt.date(2026, 6, 9) + dt.timedelta(days=i) for i in range((dt.date(2026, 12, 23) - dt.date(2026, 6, 9)).days + 1)]
rows = []; maxalt = np.full(len(L), -90.0)
for nd in nights:
    n = nd.isoformat(); t0 = dt.datetime(nd.year, nd.month, nd.day, 12, tzinfo=dt.timezone.utc)
    ts = [t0 + dt.timedelta(minutes=10 * i) for i in range(144)]
    sa = get_sun(Time(ts)).transform_to(AltAz(obstime=Time(ts), location=loc)).alt.deg
    ts = [t for t, s in zip(ts, sa) if s < -12]
    V = [enu(t) for t in ts]
    for v in V: maxalt = np.maximum(maxalt, np.degrees(np.arcsin(v[:, 2])).reshape(len(L), len(B))[:, 2])
    for cam, fn, W, H in CAMS:
        m, ep = fn(n)
        if m is None: continue
        acc = np.zeros(len(L))
        for v in V:
            x, y = m.project(v); ok = (x >= 0) & (x < W) & (y >= 0) & (y < H) & (v[:, 2] > np.sin(np.radians(10)))
            acc += 10 * ok.reshape(len(L), len(B)).mean(1)
        rows.append((n, cam, ep, clar.get(n), acc))
    print(n, len(ts), "dark samples", flush=True)
with open("coverage.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["night", "camera", "epoch", "clarity"] + [f"l{int(l)}" for l in L])
    for n, c, e, cl, a in rows: w.writerow([n, c, e, "" if cl is None else cl] + [f"{x:.0f}" for x in a])
np.save("maxalt.npy", np.c_[L, maxalt])
print("wrote coverage.csv", len(rows), "rows")
