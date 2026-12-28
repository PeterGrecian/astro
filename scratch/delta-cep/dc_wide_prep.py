"""Delta Cephei wide figure, step 1: the full astrocam frame, green channel (2x2 binned: mean of the two
greens, black level 64 off), sky glow flattened (minus a ~61 px median), written as FITS for solve-field.
usage: dc_wide_prep.py RAW.fits.fz OUTDIR"""
import sys, os, numpy as np
from astropy.io import fits
from scipy.ndimage import median_filter, zoom
raw, out = sys.argv[1], sys.argv[2]
a = np.asarray(fits.open(raw)[1].data, float) - 64.0                 # RGGB, black level 64 (note 09-22)
g = 0.5 * (a[0::2, 1::2] + a[1::2, 0::2])                            # binned green
H, W = g.shape
bg = zoom(median_filter(g[::4, ::4], 15), 4, order=1)
bg = np.pad(bg, ((0, max(0, H - bg.shape[0])), (0, max(0, W - bg.shape[1]))), mode="edge")[:H, :W]
os.makedirs(out, exist_ok=True)
fits.PrimaryHDU((g - bg).astype(np.float32)).writeto(f"{out}/flat.fits", overwrite=True)
print("binned green", (W, H), "sky median", round(float(np.median(g)), 1))
