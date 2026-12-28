"""Plate-solve note figure, step 1: green channel of one astrocam frame (2x2 binned: mean of the two
greens, black level 64 off), a square crop about the frame centre, the sky glow flattened (minus a
41 px median), written as FITS for solve-field. usage: ps_crop.py RAW.fits.fz OUTDIR [size=600] [cx cy] (centre in binned px; default the frame centre)"""
import sys, os, numpy as np
from astropy.io import fits
from scipy.ndimage import median_filter, zoom
raw, out = sys.argv[1], sys.argv[2]; size = int(sys.argv[3]) if len(sys.argv) > 3 else 600
h = fits.open(raw); a = np.asarray(h[1].data, float) - 64.0           # RGGB, black level 64 (measured, note 09-22)
g = 0.5 * (a[0::2, 1::2] + a[1::2, 0::2])                            # 2x2 binned green, 2304 x 1296
cy, cx = (int(sys.argv[5]), int(sys.argv[4])) if len(sys.argv) > 5 else (g.shape[0] // 2, g.shape[1] // 2); y0, x0 = cy - size // 2, cx - size // 2
c = g[y0:y0 + size, x0:x0 + size]
bg = zoom(median_filter(c[::4, ::4], 11), 4, order=1)[:size, :size]   # ~41 px median, on a 4x-decimated copy
os.makedirs(out, exist_ok=True)
fits.PrimaryHDU(c.astype(np.float32)).writeto(f"{out}/green.fits", overwrite=True)
fits.PrimaryHDU((c - bg).astype(np.float32)).writeto(f"{out}/flat.fits", overwrite=True)
print(f"crop x{x0}-{x0 + size} y{y0}-{y0 + size} of the binned green frame {g.shape[::-1]}, sky median {np.median(c):.1f} ADU")
