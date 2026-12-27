"""Combine per-night M31 window stacks onto the 10-13 grid: register each night's crop to 10-13 by
FFT cross-correlation of star-dominated high-pass images (integer px), then inverse-variance mean.
Writes STACKDIR-out/derot-sky.fits (full 10-13 frame, combined crop pasted in) for m31_crop.py.
usage: m31_combine.py OUT REF_STACK OTHER_STACK... [--flatten [--flat-w F]]"""
import sys, os, numpy as np
from astropy.io import fits
from scipy.ndimage import median_filter, maximum_filter, affine_transform, shift as ndshift
out, ref, others = sys.argv[1], sys.argv[2], sys.argv[3:]
CX, CY, H = 2151, 1098, 300            # M31 (shifted label centre) on the 10-13 grid
def load(d):
    h = fits.open(f"{d}/derot-sky.fits"); im = np.asarray(h[0].data, float); im = im.sum(0) if im.ndim == 3 else im
    w = np.asarray(h[1].data, float) if len(h) > 1 else np.ones_like(im); return im, w
def crop(a): return a[CY - H:CY + H, CX - H:min(CX + H, a.shape[1])]
def hp(c, w):
    c = np.where(w > 0.2 * w.max(), np.nan_to_num(c), 0.0); return np.clip(c - median_filter(c, 9), 0, None)
FLAT = "--flatten" in others; others = [o for o in others if o != "--flatten"]
# --flat-w F: fit the flatten over weight > F of each night's max (default 0.5). Use 0.2, the inclusion
# threshold below: a night whose part of the crop is all 0.2-0.5 (10-09 at M31) is otherwise never fitted,
# and the steps at the nights' coverage edges survive (the 3n/4n "shaft", astro-deliverables 2026-12-21).
FLATW = 0.5
if "--flat-w" in others: k = others.index("--flat-w"); FLATW = float(others[k + 1]); del others[k:k + 2]
# --flatten: per-night sky gradients (moonlight, glow-model residuals) set the large-scale floor: the
# background-box spread grew 0.045 -> 0.060 from 4 to 19 nights unflattened. Subtract a sigma-clipped
# quadratic fitted outside an 80 px disc around M31 from each night before combining.
def flatten(c, w):
    yy, xx = np.mgrid[:c.shape[0], :c.shape[1]] / 300.0 - 1; ok = (w > FLATW * w.max()) & np.isfinite(c) & (np.hypot(yy, xx) * 300 > 80)
    A = np.stack([np.ones_like(xx), xx, yy, xx * xx, xx * yy, yy * yy], -1); v = np.nan_to_num(c)
    for _ in range(4):
        p = np.linalg.lstsq(A[ok], v[ok], rcond=None)[0]; r = v - A @ p
        ok &= np.abs(r) < 2.5 * 1.4826 * np.median(np.abs(r[ok]))
    return c - A @ p
R, RW = load(ref); rc, rw = crop(R), crop(RW); rh = hp(rc, rw)
# Integer shift alone left 2-4.5 px of rotation/scale drift across the crop on the September nights
# (each night's refined camera model differs that far off-axis), widening stars 1.77 -> 2.14 px over
# 19 nights. So after the shift: centroid the reference's bright stars in both, fit an affine of the
# offsets against position (sigma-clipped) and resample the night with it.
pk = (rh == maximum_filter(rh, 11)) & (rh > np.percentile(rh, 99.7)); SY, SX = np.where(pk)
_k = (SY > 8) & (SY < rh.shape[0] - 8) & (SX > 8) & (SX < rh.shape[1] - 8); SY, SX = SY[_k], SX[_k]
def cen(a, y, x):
    p = a[y - 3:y + 4, x - 3:x + 4]; s = p.sum(); g = np.arange(-3, 4)
    return ((p.sum(1) * g).sum() / s, (p.sum(0) * g).sum() / s) if s > 0 else (np.nan, np.nan)
R0 = np.array([cen(rh, y, x) for y, x in zip(SY, SX)])
def affine(h):
    o = np.array([cen(h, y, x) for y, x in zip(SY, SX)]) - R0
    ok = np.isfinite(o).all(1) & (np.hypot(*o.T) < 2.5); A = np.c_[np.ones(len(SY)), SY, SX]
    for _ in range(3):
        cy = np.linalg.lstsq(A[ok], o[ok, 0], rcond=None)[0]; cx = np.linalg.lstsq(A[ok], o[ok, 1], rcond=None)[0]
        r = np.hypot(o[:, 0] - A @ cy, o[:, 1] - A @ cx); ok &= r < max(3 * np.median(r[ok]), 0.3)
    return np.array([[1 + cy[1], cy[2]], [cx[1], 1 + cx[2]]]), np.array([cy[0], cx[0]]), ok.sum(), np.median(r[ok])
def noise(c, w):
    g = c[w > 0.5 * w.max()]; g = g - median_filter(np.nan_to_num(c), 9)[w > 0.5 * w.max()]
    return 1.4826 * np.median(np.abs(g - np.median(g)))
num = np.zeros_like(rc); den = np.zeros_like(rc)
for d, c, w in [(ref, rc, rw)] + [(d, crop(load(d)[0]), crop(load(d)[1])) for d in others]:
    if d != ref:
        F = np.fft.ifft2(np.fft.fft2(rh) * np.conj(np.fft.fft2(hp(c, w)))).real
        j, i = np.unravel_index(np.argmax(F), F.shape)
        dy, dx = (j if j < F.shape[0] // 2 else j - F.shape[0]), (i if i < F.shape[1] // 2 else i - F.shape[1])
        c, w = ndshift(np.nan_to_num(c), (dy, dx), order=0), ndshift(w, (dy, dx), order=0)
        Mx, off, na, rr = affine(hp(c, w))
        c, w = affine_transform(c, Mx, off, order=3), affine_transform(w, Mx, off, order=1)
        reg = f"affine on {na} stars, residual {rr:.2f} px, scale {np.sqrt(abs(np.linalg.det(Mx))):.4f}"
    else: dy = dx = 0; reg = ""
    if FLAT: c = flatten(c, w)
    # photometric scale onto the reference: stars' high-pass flux (exposure 15 s vs 60 s, transparency)
    a, b = hp(c, w), rh; k = (a > np.percentile(a, 99.5)) & (b > 0)
    f = float((a[k] * b[k]).sum() / (a[k] ** 2).sum()); c = c * f
    s = noise(c, w); good = (w > 0.2 * w.max()).astype(float)
    print(f"{d}: shift ({dx:+d},{dy:+d}) px, flux scale {f:.3f}, noise {s:.3f}, weight {1 / s ** 2:.1f}  {reg}")
    num += good * np.nan_to_num(c) / s ** 2; den += good / s ** 2
comb = np.where(den > 0, num / np.maximum(den, 1e-12), np.nan)
full = np.full_like(R, np.nan); fw = np.zeros_like(R)
full[CY - H:CY + H, CX - H:CX - H + comb.shape[1]] = comb; fw[CY - H:CY + H, CX - H:CX - H + comb.shape[1]] = den
os.makedirs(out, exist_ok=True)
fits.HDUList([fits.PrimaryHDU(full.astype(np.float32)), fits.ImageHDU(fw.astype(np.float32))]).writeto(f"{out}/derot-sky.fits", overwrite=True)
print("combined noise", f"{noise(comb, den):.3f}", "->", out)
