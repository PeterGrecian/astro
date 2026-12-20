"""Per-night star sharpness and registration check for m31_combine inputs (astro-science #1187):
after the integer FFT shift onto the 10-13 crop, fit the residual sub-pixel offset of each bright
star (centroid) and report the median offset, its spread across the crop (rotation/scale shows as a
gradient) and the stars' mean second-moment width. usage: m31_sharp.py REF STACK..."""
import sys, numpy as np
from scipy.ndimage import median_filter, maximum_filter
exec(open("m31_combine.py").read().split("R, RW = load(ref)")[0].replace("out, ref, others = sys.argv[1], sys.argv[2], sys.argv[3:]", "ref, others = sys.argv[1], sys.argv[2:]"))
R, RW = load(ref); rc, rw = crop(R), crop(RW); rh = hp(rc, rw)
pk = (rh == maximum_filter(rh, 15)) & (rh > np.percentile(rh, 99.9)); ys, xs = np.where(pk)
sel = (ys > 10) & (ys < rh.shape[0] - 10) & (xs > 10) & (xs < rh.shape[1] - 10); ys, xs = ys[sel], xs[sel]
def cen(a, y, x):
    p = a[y - 3:y + 4, x - 3:x + 4]; s = p.sum(); g = np.arange(-3, 4)
    if s <= 0: return np.nan, np.nan, np.nan
    cy, cx = (p.sum(1) * g).sum() / s, (p.sum(0) * g).sum() / s
    return cy, cx, np.sqrt(((p.sum(1) * (g - cy) ** 2).sum() + (p.sum(0) * (g - cx) ** 2).sum()) / s)
r0 = np.array([cen(rh, y, x) for y, x in zip(ys, xs)])
print(f"{len(ys)} reference stars; ref width {np.nanmedian(r0[:, 2]):.2f}")
for d in others:
    c, w = crop(load(d)[0]), crop(load(d)[1]); h = hp(c, w)
    F = np.fft.ifft2(np.fft.fft2(rh) * np.conj(np.fft.fft2(h))).real; j, i = np.unravel_index(np.argmax(F), F.shape)
    dy, dx = (j if j < F.shape[0] // 2 else j - F.shape[0]), (i if i < F.shape[1] // 2 else i - F.shape[1])
    h = np.roll(h, (dy, dx), (0, 1)); r = np.array([cen(h, y, x) for y, x in zip(ys, xs)])
    oy, ox = r[:, 0] - r0[:, 0], r[:, 1] - r0[:, 1]; ok = np.isfinite(oy) & (np.hypot(oy, ox) < 2.5)
    # linear fit of offset vs position: rotation/scale across the 600 px crop
    A = np.c_[np.ones(ok.sum()), xs[ok] - 300, ys[ok] - 300]
    gx = np.linalg.lstsq(A, ox[ok], rcond=None)[0]; gy = np.linalg.lstsq(A, oy[ok], rcond=None)[0]
    edge = 300 * np.hypot(*gx[1:]) + 300 * np.hypot(*gy[1:])
    print(f"{d:24s} shift ({dx:+3d},{dy:+3d}) matched {ok.sum():3d}/{len(ys)} off ({np.median(ox[ok]):+.2f},{np.median(oy[ok]):+.2f}) "
          f"edge drift {edge:.2f} px width {np.nanmedian(r[ok, 2]):.2f}")
