#!/usr/bin/env python3
"""HQ16 sky surface brightness from stars, one night (astro-science #568, 2026-12-13).

Same method as scratch/skymag/starzp.py (which calibrated v3w): for each Hipparcos star in a
frame, mu = V - 2.5 log10((S/A)/F), with F the star's flux summed over photosites (local
per-CFA-phase background removed), S the local sky above black per photosite, A arcsec^2 per
photosite there. Vignetting cancels: star and sky are measured at the same spot.

Placement: a fixed camera maps (hour angle, dec) to pixels, so one astrometry.net WCS of a
reference frame places stars in any frame of the epoch by shifting RA by the change in LST.
The WCS is on the 2x2-binned grid (solve_recent.py); raw photosite = 2 x binned + 0.5.
Trails: 60 s at ~15"/s is ~45 photosites, so the box is wide (half 34) and the frame time is
mid-exposure. Clouds: per frame zero point (V + 2.5 log10 F) is kept only within 0.15 mag
of the night's best, so thin cloud (low F, high S) does not drag mu bright.

Stops are the chart basis: log2(whole-frame mean - black 256), 60 s.
Run: bigstore-run scratch/hq16/skymag_stars.py <night> <wcs-on-muppet> [ref_epoch_ms]
"""
import sys, os, glob, math, numpy as np, warnings
warnings.filterwarnings("ignore")
from astropy.io import fits
from astropy.wcs import WCS
from astropy.time import Time
import astropy.units as u
from astropy.coordinates import EarthLocation

night, wcsf = sys.argv[1], os.path.expanduser(sys.argv[2])
ref_ms = int(sys.argv[3]) if len(sys.argv) > 3 else 1797013856377
root = os.environ.get("BIGSTORE", "/mnt/bigstore/astro-data") + "/eclipticam-frames/night"
BLACK, HALF, PAD, METHOD_OFFSET = 256.0, 34, 14, 0.19   # 0.19: method vs astrocam 09-21 control (starzp.py)
loc = EarthLocation(lat=51.3948 * u.deg, lon=-0.2923 * u.deg, height=30 * u.m)
w = WCS(fits.getheader(wcsf))
hip = np.load(os.path.expanduser("~/astro/scratch/saturn-walk/hip75-allsky.npy"))
hip = hip[(hip[:, 2] > 2.5) & (hip[:, 2] < 6.5)]
allh = np.load(os.path.expanduser("~/astro/scratch/saturn-walk/hip75-allsky.npy"))

def lst(ms):
    return Time(ms / 1000, format="unix").sidereal_time("apparent", longitude=loc.lon).deg

lst_ref = lst(ref_ms)

def place(ra, dec, ms):
    """raw photosite x, y of (ra, dec) at time ms, through the reference WCS."""
    ra_ref = (np.asarray(ra) - (lst(ms) - lst_ref)) % 360
    dec = np.asarray(dec)
    c0, d0 = np.radians(w.wcs.crval)
    cs = (np.sin(d0) * np.sin(np.radians(dec)) +
          np.cos(d0) * np.cos(np.radians(dec)) * np.cos(np.radians(ra_ref) - c0))
    ok = cs > math.cos(math.radians(15))     # SIP inversion diverges far outside the field
    bx = np.full(ra_ref.shape, np.nan); by = bx.copy()
    if ok.any():
        bx[ok], by[ok] = w.all_world2pix(ra_ref[ok], dec[ok], 0, quiet=True)
    return 2 * bx + 0.5, 2 * by + 0.5, ra_ref

def area(ra_ref, dec):
    """arcsec^2 per raw photosite at a position, from the WCS Jacobian (binned px = 4 photosites)."""
    e = 1e-3
    x0, y0 = w.all_world2pix(ra_ref, dec, 0)
    x1, y1 = w.all_world2pix(ra_ref + e / math.cos(math.radians(dec)), dec, 0)
    x2, y2 = w.all_world2pix(ra_ref, dec + e, 0)
    J = abs((x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)) / (e * 3600) ** 2  # binned px per arcsec^2
    return 1 / (4 * J)

frames = sorted(glob.glob(f"{root}/{night}/hq16/[0-2][0-9]/*.fits.fz"))
rows = []
for f in frames[::5]:                       # every 5th frame, ~5 min apart
    ms = int(os.path.basename(f).split(".")[0])
    with fits.open(f) as h:
        hd = [x for x in h if x.data is not None][0]
        d = hd.data.astype(np.float32); exp = float(hd.header.get("EXPTIME", 59.9))
    H, W = d.shape
    tmid = ms + exp * 500
    stops = math.log2(max(float(d.mean()) - BLACK, 0.5) * 60 / exp)
    x, y, rr = place(hip[:, 0], hip[:, 1], tmid)
    ax, ay, _ = place(allh[:, 0], allh[:, 1], tmid)
    o = HALF + PAD; n = 2 * o
    yy, xx = np.mgrid[:n, :n]; inner = (abs(yy - o) < HALF) & (abs(xx - o) < HALF)
    dmax = float(d.max())
    for i in range(len(hip)):
        if not np.isfinite(x[i]): continue
        xi, yi = int(round(x[i])), int(round(y[i]))
        if not (o < xi < W - o and o < yi < H - o): continue
        # another catalogue star (V<7.5) within the box spoils it
        near = np.isfinite(ax) & (abs(ax - x[i]) < o) & (abs(ay - y[i]) < o)
        if near.sum() > 1: continue
        xi &= ~1; yi &= ~1
        P = d[yi - o:yi + o, xi - o:xi + o]
        bg = np.zeros_like(P)
        for a in (0, 1):
            for b in (0, 1):
                m = (yy % 2 == a) & (xx % 2 == b); bg[m] = np.median(P[m & ~inner])
        F = float((P - bg)[inner].sum()) * 60 / exp
        S = (float(bg[~inner].mean()) - BLACK) * 60 / exp
        if P.max() >= 0.95 * dmax or F <= 0 or S <= 0: continue
        V = hip[i, 2]; A = area(rr[i], hip[i, 1])
        rows.append((ms, stops, V, F, S, A, V - 2.5 * math.log10((S / A) / F), V + 2.5 * math.log10(F), yi / H))
    print(os.path.basename(os.path.dirname(f)), ms, f"stops {stops:.2f}", "stars so far", len(rows), flush=True)

a = np.array(rows)
if not len(a): print("no stars"); sys.exit(1)
# per-frame zero point, keep clear frames
ms_u = np.unique(a[:, 0]); zp = {m: np.median(a[a[:, 0] == m, 7]) for m in ms_u if (a[:, 0] == m).sum() >= 5}
best = np.percentile(list(zp.values()), 90)
clear = [m for m, z in zp.items() if z > best - 0.15]
c = a[np.isin(a[:, 0], clear)]
st = np.array([c[c[:, 0] == m, 1][0] for m in clear])
mu_raw = np.median(c[:, 6]); mu = mu_raw - METHOD_OFFSET
print(f"\nnight {night}: frames with zp {len(zp)}, clear {len(clear)} (zp >= {best - 0.15:.2f}), stars {len(c)}")
print(f"zero point V+2.5log10(F/60s) median {np.median(c[:, 7]):.2f}; arcsec/photosite {np.median(np.sqrt(c[:, 5])):.1f}")
print(f"mu raw (Hip V) {mu_raw:.2f}  IQR {np.percentile(c[:, 6], 25):.2f}..{np.percentile(c[:, 6], 75):.2f}; "
      f"less method offset {METHOD_OFFSET}: {mu:.2f}")
print(f"stops (60 s, black {BLACK:.0f}) median {np.median(st):.2f}  IQR {np.percentile(st, 25):.2f}..{np.percentile(st, 75):.2f}")
print(f"top half mu {np.median(c[c[:, 8] < .5, 6]) - METHOD_OFFSET:.2f}  bottom half {np.median(c[c[:, 8] >= .5, 6]) - METHOD_OFFSET:.2f}")
print(f"V<4.5 mu {np.median(c[c[:, 2] < 4.5, 6]) - METHOD_OFFSET:.2f} n={int((c[:, 2] < 4.5).sum())}")
# per-frame mu vs stops: the slope should be ~0.753 mag/stop if the sky term behaves
fm = np.array([(c[c[:, 0] == m, 1][0], np.median(c[c[:, 0] == m, 6])) for m in clear])
if len(fm) > 3:
    s = np.polyfit(fm[:, 0], fm[:, 1], 1)[0]
    print(f"per-frame mu vs stops slope {s:.2f} mag/stop (expect -0.75)")
prov = 17.8 - 0.753 * (np.median(st) - 5.49)
print(f"camera.json provisional sky_mag at these stops: {prov:.2f}  -> star-based minus provisional {mu - prov:+.2f}")
import datetime as dt
np.save(os.path.expanduser(f"~/tmp/hq16-skymag-{night}.npy"), a)
print("\nclear frames by hour (UTC): n_frames, median mu, median stops")
hrs = {}
for m in clear:
    hrs.setdefault(dt.datetime.fromtimestamp(m / 1000, dt.timezone.utc).hour, []).append(m)
for hh in sorted(hrs, key=lambda h: (h + 12) % 24):
    sel = np.isin(c[:, 0], hrs[hh])
    print(f"  {hh:02d}  {len(hrs[hh]):3d}  mu {np.median(c[sel, 6]) - METHOD_OFFSET:.2f}  stops {np.median(c[sel, 1]):.2f}")
