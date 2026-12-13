"""Solve the first clear recent HQ16 frame: try nights newest-first, hours 22,00,02,04, frame 30 of each.
Same detection as solve.py, but tolerant of no-source frames. Run with bigstore-run."""
import os, sys, glob, subprocess, numpy as np, warnings
warnings.filterwarnings("ignore")
from astropy.io import fits
from astropy.table import Table
from astropy.stats import sigma_clipped_stats
from photutils.background import Background2D, MedianBackground
from photutils.segmentation import detect_sources, SourceCatalog
from scipy.ndimage import gaussian_filter
root = os.environ.get("BIGSTORE", "/mnt/bigstore/astro-data") + "/eclipticam-frames/night"
nights = [f"{root}/{n}/hq16" for n in sys.argv[1:]] or sorted(glob.glob(root + "/2026-1[12]-*/hq16"))[::-1][:8]
out = os.path.expanduser("~/tmp/hq16-solve-recent")
for nd in nights:
    for hh in ("18", "20", "22", "00", "02", "04", "06"):
        fr = sorted(glob.glob(f"{nd}/{hh}/*.fits.fz"))
        if len(fr) < 31: continue
        f = fr[30]
        d = fits.getdata(f, 1).astype(np.float32) - 256
        b = d[0::2, 0::2] + d[0::2, 1::2] + d[1::2, 0::2] + d[1::2, 1::2]
        H, W = b.shape
        r = b - Background2D(b, (128, 128), filter_size=(3, 3), bkg_estimator=MedianBackground()).background
        sm = gaussian_filter(r, 1.5)
        _, _, sds = sigma_clipped_stats(sm)
        seg = detect_sources(sm, 5 * sds, n_pixels=6)
        n = 0 if seg is None else seg.nlabels
        print(nd.split("/")[-2], hh, os.path.basename(f), "sources", n, flush=True)
        if n < 40: continue
        cat = SourceCatalog(r, seg, convolved_data=sm).to_table(["xcentroid", "ycentroid", "segment_flux"])
        cat.sort("segment_flux", reverse=True)
        os.makedirs(out, exist_ok=True)
        t = Table([np.array(cat["xcentroid"]) + 1, np.array(cat["ycentroid"]) + 1, np.array(cat["segment_flux"])], names=("X", "Y", "FLUX"))
        xy = os.path.join(out, "xy.fits"); t.write(xy, overwrite=True)
        p = subprocess.run(["solve-field", "--overwrite", "--no-plots", "--dir", out, "--width", str(W), "--height", str(H),
            "--scale-units", "arcsecperpix", "--scale-low", "37", "--scale-high", "43",
            "--x-column", "X", "--y-column", "Y", "--sort-column", "FLUX", "--depth", "10-80", "--cpulimit", "120", xy],
            capture_output=True, text=True)
        hits = [l for l in p.stdout.splitlines() if "Field center" in l or "Field size" in l or "rotation" in l]
        if hits:
            print("FRAME", f); print("\n".join(hits)); sys.exit(0)
        print("  no solve")
print("nothing solved")
