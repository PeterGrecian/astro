"""Combine per-night M31 window stacks onto the 10-13 grid: register each night's crop to 10-13 by
FFT cross-correlation of star-dominated high-pass images (integer px), then inverse-variance mean.
Writes STACKDIR-out/derot-sky.fits (full 10-13 frame, combined crop pasted in) for m31_crop.py.
usage: m31_combine.py OUT REF_STACK OTHER_STACK..."""
import sys, os, numpy as np
from astropy.io import fits
from scipy.ndimage import median_filter, shift as ndshift
out, ref, others = sys.argv[1], sys.argv[2], sys.argv[3:]
CX, CY, H = 2151, 1098, 300            # M31 (shifted label centre) on the 10-13 grid
def load(d):
    h = fits.open(f"{d}/derot-sky.fits"); im = np.asarray(h[0].data, float); im = im.sum(0) if im.ndim == 3 else im
    w = np.asarray(h[1].data, float) if len(h) > 1 else np.ones_like(im); return im, w
def crop(a): return a[CY - H:CY + H, CX - H:min(CX + H, a.shape[1])]
def hp(c, w):
    c = np.where(w > 0.2 * w.max(), np.nan_to_num(c), 0.0); return np.clip(c - median_filter(c, 9), 0, None)
R, RW = load(ref); rc, rw = crop(R), crop(RW); rh = hp(rc, rw)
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
    else: dy = dx = 0
    # photometric scale onto the reference: stars' high-pass flux (exposure 15 s vs 60 s, transparency)
    a, b = hp(c, w), rh; k = (a > np.percentile(a, 99.5)) & (b > 0)
    f = float((a[k] * b[k]).sum() / (a[k] ** 2).sum()); c = c * f
    s = noise(c, w); good = (w > 0.2 * w.max()).astype(float)
    print(f"{d}: shift ({dx:+d},{dy:+d}) px, flux scale {f:.3f}, noise {s:.3f}, weight {1 / s ** 2:.1f}")
    num += good * np.nan_to_num(c) / s ** 2; den += good / s ** 2
comb = np.where(den > 0, num / np.maximum(den, 1e-12), np.nan)
full = np.full_like(R, np.nan); fw = np.zeros_like(R)
full[CY - H:CY + H, CX - H:CX - H + comb.shape[1]] = comb; fw[CY - H:CY + H, CX - H:CX - H + comb.shape[1]] = den
os.makedirs(out, exist_ok=True)
fits.HDUList([fits.PrimaryHDU(full.astype(np.float32)), fits.ImageHDU(fw.astype(np.float32))]).writeto(f"{out}/derot-sky.fits", overwrite=True)
print("combined noise", f"{noise(comb, den):.3f}", "->", out)
