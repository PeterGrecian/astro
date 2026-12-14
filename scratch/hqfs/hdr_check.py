"""Check the HDR still: are stars points (derotation right) and where is the seam round Polaris?"""
import os, json, numpy as np
from scipy import ndimage as ndi
D = os.path.expanduser("~/tmp/hqfs-hdr-2026-12-11")
L = np.load(f"{D}/long.npz"); S = np.load(f"{D}/short.npz")
Li, Lw, Lc = L["img"], L["w"], L["cover"]; Si = S["img"]
lum = Li.mean(0); good = Lc >= np.percentile(Lc[Lc > 0], 50)
noise = 1.4826 * np.median(np.abs(lum[good] - np.median(lum[good])))
sm = ndi.gaussian_filter(lum, 1.5)
lab, n = ndi.label((sm > 8 * noise) & good)
H, W = lum.shape
# pole position on the canvas: Polaris and the arch centre are not needed; use moment orientation vs radial from the canvas pole
# the canvas pole is where the derotated pole lands: recompute from the run (stored implicitly), so estimate it as the centre of curvature of the coverage edge
ys, xs = np.nonzero(Lc > 0)
print("sources >8 sigma:", n, " noise", round(float(noise), 4))
rows = []
for i, sl in enumerate(ndi.find_objects(lab), 1):
    y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
    if (y1 - y0) * (x1 - x0) > 4000 or (y1 - y0) < 2: continue
    pad = 4; ya, xa = max(y0 - pad, 0), max(x0 - pad, 0)
    cut = np.clip(lum[ya:y1 + pad, xa:x1 + pad], 0, None)
    yy, xx = np.mgrid[:cut.shape[0], :cut.shape[1]]
    f = cut.sum(); cy = (cut * yy).sum() / f; cx = (cut * xx).sum() / f
    myy = (cut * (yy - cy) ** 2).sum() / f; mxx = (cut * (xx - cx) ** 2).sum() / f; mxy = (cut * (yy - cy) * (xx - cx)).sum() / f
    tr = myy + mxx; det = myy * mxx - mxy ** 2
    l1 = tr / 2 + np.sqrt(max(tr * tr / 4 - det, 0)); l2 = tr / 2 - np.sqrt(max(tr * tr / 4 - det, 0))
    ang = 0.5 * np.degrees(np.arctan2(2 * mxy, mxx - myy))
    rows.append((ya + cy, xa + cx, float(f), np.sqrt(l1), np.sqrt(max(l2, 1e-6)), ang))
a = np.array(rows); a = a[np.argsort(-a[:, 2])][:60]
print("brightest 60 (excluding huge blobs): median major/minor sigma %.2f / %.2f px, elongation median %.2f, p90 %.2f"
      % (np.median(a[:, 3]), np.median(a[:, 4]), np.median(a[:, 3] / a[:, 4]), np.percentile(a[:, 3] / a[:, 4], 90)))
for r in a[:12]:
    print("  y %6.0f x %6.0f flux %9.1f sig %.2f/%.2f elong %.2f angle %+.0f" % (r[0], r[1], r[2], r[3], r[4], r[3] / r[4], r[5]))
# seam round Polaris: radial profile of short*k and long, and of the blend
k = 29.46
yp, xp = 832, 624
rr = np.hypot(*(np.mgrid[:H, :W] - np.array([yp, xp])[:, None, None]))
frac = (Lw / np.maximum(Lc, 1)).min(0)
print("radius  long  k*short  unsat_frac   (Polaris, output px)")
for r0 in (0, 2, 4, 6, 8, 10, 14, 20, 30, 45, 60, 80, 100):
    m = (rr >= r0) & (rr < r0 + 2)
    print("  %3d  %8.2f  %8.2f  %.2f" % (r0, lum[m].mean(), k * Si.mean(0)[m].mean(), frac[m].mean()))
# square seam check: k*short minus long, outside the core, in 64-superpx blocks (~58 output px)
ring = (rr > 30) & (rr < 140) & good
d = k * Si.mean(0) - lum
print("k*short - long outside core: mean %.3f, std %.3f (long noise %.3f)" % (d[ring].mean(), d[ring].std(), noise))
