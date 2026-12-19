"""Is M31 detected in a derot-sky stack? Median surface brightness along M31's major axis vs minor axis vs
background, using star-robust medians in boxes. Major axis from projecting +-0.7 deg along PA 35 deg."""
import sys, datetime as dt, numpy as np
from astropy.io import fits
from scipy.ndimage import median_filter
exec(open("m31_crop.py").read().split("m = CameraModel")[0].split("d, cmf, ref, out")[0])
d, cmf, ref = sys.argv[1:4]
t = dt.datetime.fromisoformat(ref); LAT, LON = np.radians(51.395), -0.292
def enu(ra, de):
    ra, de = np.radians(ra), np.radians(de); jd = t.timestamp() / 86400 + 2440587.5
    H = np.radians((280.46061837 + 360.98564736629 * (jd - 2451545)) % 360) + np.radians(LON) - ra
    return np.array([-np.cos(de) * np.sin(H), np.sin(de) * np.cos(LAT) - np.cos(de) * np.cos(H) * np.sin(LAT),
                     np.sin(de) * np.sin(LAT) + np.cos(de) * np.cos(H) * np.cos(LAT)])
m = CameraModel(cmf); h = fits.open(f"{d}/derot-sky.fits")
img = np.asarray(h[0].data, float); img = img.sum(0) if img.ndim == 3 else img
ra0, de0, pa = 10.6847, 41.2687, np.radians(35)
def sky_off(along, across):          # deg offsets on the sky along/across the major axis -> pixel
    dn = along * np.cos(pa) - across * np.sin(pa); de_ = along * np.sin(pa) + across * np.cos(pa)
    return np.array(m.project(enu(ra0 + de_ / np.cos(np.radians(de0)), de0 + dn)), float)
c = sky_off(0, 0)
# star-suppressed image: 7x7 median, then box means
sm = median_filter(np.nan_to_num(img), size=7)
def box(p, r=4): x, y = int(round(p[0])), int(round(p[1])); return sm[y - r:y + r + 1, x - r:x + r + 1]
print("centre px", c.round(0))
bgs = [box(sky_off(a, b)).mean() for a, b in [(0, 1.2), (0, -1.2), (1.6, 0.8), (-1.6, -0.8), (1.6, -0.8), (-1.6, 0.8)]
       if 10 < sky_off(a, b)[0] < img.shape[1] - 10 and 10 < sky_off(a, b)[1] < img.shape[0] - 10]
bg, bsd = np.mean(bgs), np.std(bgs)
print(f"background boxes n={len(bgs)} mean {bg:.4f} spread {bsd:.4f}")
for lab, pts in [("major", [(a, 0) for a in (-1.2, -0.8, -0.5, -0.25, 0, 0.25, 0.5, 0.8, 1.2)]),
                 ("minor", [(0, b) for b in (-0.6, -0.3, -0.15, 0, 0.15, 0.3, 0.6)])]:
    print(lab, "  ".join(f"{a if lab=='major' else b:+.2f}:{(box(sky_off(a, b)).mean() - bg) / max(bsd, 1e-6):+.1f}" for a, b in pts))
