"""Large-scale floor of M31 combines with many boxes (m31_measure uses 6, and its spread moved 0.029 -> 0.047 on
dropping ONE night). 9x9 px medians on a 24 px grid, star-suppressed, 0.9-5 deg from M31, inside the covered area;
MAD spread, and M31's core/ellipse level over it. Error = bootstrap over boxes. usage: m31_floor.py STACK..."""
import sys, numpy as np
from astropy.io import fits
from scipy.ndimage import median_filter
CX, CY, DEG = 2151, 1098, 41.05; rng = np.random.default_rng(0)
S = {}
for d in sys.argv[1:]:
    h = fits.open(f"{d}/derot-sky.fits"); a = np.asarray(h[0].data, float)[CY-300:CY+300, CX-300:]; w = np.asarray(h[1].data, float)[CY-300:CY+300, CX-300:]
    S[d] = median_filter(np.nan_to_num(a), 7), np.isfinite(a) & (w > 0.5 * np.nanmax(w))
ok = np.all([v[1] for v in S.values()], 0)          # the same boxes for every stack
P = [(y, x) for y in range(12, ok.shape[0] - 12, 24) for x in range(12, ok.shape[1] - 12, 24)
     if ok[y-4:y+5, x-4:x+5].all() and np.hypot(y - 300, x - 300) > 0.9 * DEG]
sd = lambda v: 1.4826 * np.median(np.abs(v - np.median(v)))
near = np.array([np.hypot(y - 300, x - 300) < 2.5 * DEG for y, x in P])
for d, (s, _) in S.items():
    v = np.array([np.median(s[y-4:y+5, x-4:x+5]) for y, x in P]); e = np.std([sd(rng.choice(v, len(v))) for _ in range(500)])
    core = np.median(s[296:305, 296:305]) - np.median(v[near])
    print(f"{d:18s} boxes {len(v)} floor {sd(v):.4f} +- {e:.4f}; within 2.5 deg ({near.sum()}) {sd(v[near]):.4f}; core {core:.2f} = {core / sd(v):.0f} floor")
