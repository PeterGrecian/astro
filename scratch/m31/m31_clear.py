"""Clean-frame check for M31's window: per night, sample a frame every 10 min while M31 is in astrocam's
epoch-3 field (same sidereal window as 10-13 19:10-22:20 UTC) and count stars (>8 sigma local maxima
after a 15-px median background). Calibrate against 10-13 (clear) and 10-11 (cloudy window)."""
import sys, os, glob, datetime as dt, numpy as np
from astropy.io import fits
from scipy.ndimage import median_filter, maximum_filter
from concurrent.futures import ProcessPoolExecutor
BASE = "/mnt/bigstore/astro-data/astrocam-frames"
SID = 86164.0905 / 86400
def window(night):
    d = (dt.date(2026, 10, 13) - dt.date.fromisoformat(night)).days
    t0 = dt.datetime.fromisoformat(f"{night}T19:10:00+00:00") + dt.timedelta(seconds=d * 86400 * (1 - SID))
    return t0, t0 + dt.timedelta(minutes=190)
def stars(path):
    try:
        h = fits.open(path); a = next(x.data for x in h if x.data is not None).astype(np.float32)
        a = a[: a.shape[0] // 4 * 4, : a.shape[1] // 4 * 4].reshape(a.shape[0] // 4, 4, a.shape[1] // 4, 4).sum((1, 3))
        r = a - median_filter(a, 15); s = 1.4826 * np.median(np.abs(r - np.median(r)))
        return int(((r > 8 * s) & (r == maximum_filter(r, 5))).sum())
    except Exception as e:
        return -1
def night(n):
    t0, t1 = window(n); ms0, ms1 = t0.timestamp() * 1000, t1.timestamp() * 1000
    fs = sorted((f for f in glob.glob(f"{BASE}/{n}/[0-2][0-9]/*.fits*") if ms0 <= int(os.path.basename(f).split(".")[0]) <= ms1), key=lambda f: int(os.path.basename(f).split(".")[0]))
    if not fs: return n, t0, 0, []
    pick, last = [], -1e18
    for f in fs:
        ms = int(os.path.basename(f).split(".")[0])
        if ms - last >= 600000: pick.append(f); last = ms
    return n, t0, len(fs), pick
if __name__ == "__main__":
    nights = sys.argv[1:]
    jobs = [night(n) for n in nights]
    with ProcessPoolExecutor(4) as ex:
        res = {f: c for f, c in zip([p for j in jobs for p in j[3]], ex.map(stars, [p for j in jobs for p in j[3]]))}
    for n, t0, nf, pick in jobs:
        cs = [res[p] for p in pick]
        print(f"{n} {t0:%H:%M}+190m frames {nf:4d}  stars/10min: {' '.join(f'{c:4d}' for c in cs)}")
