"""Delta Cephei wide figure, step 1b: stack N astrocam frames around a solved reference frame.
The camera is fixed, so a star with hour angle H always lands on the same pixel: the sky part of frame k
is taken from the reference solution at RA - (sidereal turn since the reference), then the frames are
averaged with a 3-sigma clip (drops aircraft and satellite trails). The foreground (tree, roof: the
dark regions of the reference's sky glow) does not turn, so there the frames are averaged unshifted.
usage: dc_wide_stack.py REFDIR OUTDIR [n=21]   (REFDIR holds src, flat.fits and flat.wcs of the reference)"""
import sys, os, glob, shutil, warnings, numpy as np
from astropy.io import fits; from astropy.wcs import WCS
from scipy.ndimage import median_filter, zoom, map_coordinates, binary_dilation, gaussian_filter
warnings.simplefilter("ignore")
ref, out = sys.argv[1], sys.argv[2]; n = int(sys.argv[3]) if len(sys.argv) > 3 else 21
src = open(f"{ref}/src").read().strip(); w = WCS(fits.getheader(f"{ref}/flat.wcs"))
B = os.path.dirname(os.path.dirname(src)); t0 = int(os.path.basename(src).split(".")[0]) / 1000
allf = sorted(glob.glob(f"{B}/[0-2][0-9]/*.fits.fz"), key=lambda p: abs(int(os.path.basename(p).split(".")[0]) / 1000 - t0))[:n]
def green(p):
    a = np.asarray(fits.open(p)[1].data, np.float32) - 64.0; g = 0.5 * (a[0::2, 1::2] + a[1::2, 0::2]); H, W = g.shape
    bg = zoom(median_filter(g[::4, ::4], 15), 4, order=1)
    bg = np.pad(bg, ((0, max(0, H - bg.shape[0])), (0, max(0, W - bg.shape[1]))), mode="edge")[:H, :W]
    return g, g - bg
g0, f0 = green(src); H, W = f0.shape
yy, xx = np.mgrid[0:H, 0:W]; ra, de = w.all_pix2world(xx.ravel(), yy.ravel(), 0)
fg = median_filter(g0[::8, ::8], 9) < 12                                        # dark = tree and roof, measured on this frame
fg = binary_dilation(fg, iterations=2); m = np.clip(gaussian_filter(zoom(fg.astype(float), 8, order=1)[:H, :W], 6), 0, 1)
SID = 360.98564736629 / 86400.0
def warp(f, dt, sign):
    x, y = w.all_world2pix(ra - sign * SID * dt, de, 0)
    return map_coordinates(f, [y.reshape(H, W), x.reshape(H, W)], order=1, cval=np.nan)
far = max(allf, key=lambda p: abs(int(os.path.basename(p).split(".")[0]) / 1000 - t0)); dtf = int(os.path.basename(far).split(".")[0]) / 1000 - t0
ff = green(far)[1]; core = (m < 0.01) & (f0 > 20)
sign = max((+1, -1), key=lambda s: np.nansum(warp(ff, dtf, s)[core] * f0[core]))  # which way the sky turns, from the data
sky, raw = [], []
for p in allf:
    dt = int(os.path.basename(p).split(".")[0]) / 1000 - t0; g, f = green(p)
    sky.append(warp(f, dt, sign).astype(np.float32)); raw.append(f.astype(np.float32))
S = np.array(sky); R = np.array(raw); del sky, raw
def clipmean(A):
    med = np.nanmedian(A, 0); sd = 1.4826 * np.nanmedian(np.abs(A - med), 0) + 1e-3
    A = np.where(np.abs(A - med) < 3 * sd, A, np.nan); return np.nanmean(A, 0)
st = (1 - m) * np.nan_to_num(clipmean(S)) + m * clipmean(R)
os.makedirs(out, exist_ok=True); shutil.copy(f"{ref}/flat.wcs", f"{out}/flat.wcs"); np.save(f"{out}/fgmask.npy", m.astype(np.float32))
fits.PrimaryHDU(st.astype(np.float32)).writeto(f"{out}/flat.fits", overwrite=True)
sd0 = 1.4826 * np.median(np.abs(f0[core] - np.median(f0[core]))); sd1 = 1.4826 * np.median(np.abs(st[core] - np.median(st[core])))
print(f"{len(allf)} frames over {dtf/60:+.1f} min, sky turns sign {sign:+d}; sky noise {sd0:.2f} -> {sd1:.2f} ADU")
