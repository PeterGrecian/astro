"""Plate-solve one HQ16 frame (defocused, trailed): detect blobs on a smoothed 2x2-binned frame,
write an xylist sorted by flux, and run astrometry.net solve-field on it. Run on muppet.
Usage: solve.py <frame.fits.fz> <outdir>
"""
import sys, os, subprocess, numpy as np, warnings
warnings.filterwarnings("ignore")
from astropy.io import fits
from astropy.table import Table
from astropy.stats import sigma_clipped_stats
from photutils.background import Background2D, MedianBackground
from photutils.segmentation import detect_sources, deblend_sources, SourceCatalog
from scipy.ndimage import gaussian_filter
f, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
d = fits.getdata(f, 1).astype(np.float32) - 256
b = d[0::2, 0::2] + d[0::2, 1::2] + d[1::2, 0::2] + d[1::2, 1::2]
H, W = b.shape
r = b - Background2D(b, (128, 128), filter_size=(3, 3), bkg_estimator=MedianBackground()).background
sm = gaussian_filter(r, 4)
_, _, sds = sigma_clipped_stats(sm)
seg = detect_sources(sm, 3 * sds, n_pixels=60)
cat = SourceCatalog(r, seg, convolved_data=sm).to_table(["xcentroid", "ycentroid", "segment_flux", "semiminor_sigma"])
cat = cat[(cat["ycentroid"] < 1350) & (np.asarray(cat["semiminor_sigma"].value) > 2)]  # bottom band; edge fragments
cat.sort("segment_flux", reverse=True)
t = Table([np.array(cat["xcentroid"]) + 1, np.array(cat["ycentroid"]) + 1, np.array(cat["segment_flux"])], names=("X", "Y", "FLUX"))
xy = os.path.join(out, "xy.fits"); t.write(xy, overwrite=True)
print(len(t), "sources")
subprocess.run(["solve-field", "--overwrite", "--no-plots", "--dir", out, "--width", str(W), "--height", str(H),
                "--scale-units", "arcsecperpix", "--scale-low", "37", "--scale-high", "43",
                "--x-column", "X", "--y-column", "Y", "--sort-column", "FLUX", "--depth", "10-80",
                "--cpulimit", "300", xy], check=False)
