"""10-07 breathing: LENSPOS and star count (sharpness proxy) for every frame in M31's window."""
import sys, os, glob, json, numpy as np
from astropy.io import fits
from concurrent.futures import ProcessPoolExecutor
sys.argv = [sys.argv[0]]; ns = {}; exec(open("m31_clear.py").read().split('if __name__')[0], ns)
def one(f):
    lp = next((x.header.get("LENSPOS") for x in fits.open(f) if "LENSPOS" in x.header), None)
    return os.path.basename(f).split(".")[0], lp, ns["stars"](f)
t0, t1 = ns["window"]("2026-10-07"); ms0, ms1 = t0.timestamp() * 1e3, t1.timestamp() * 1e3
fs = [f for f in glob.glob(f"{ns['BASE']}/2026-10-07/[0-2][0-9]/*.fits*") if ms0 <= int(os.path.basename(f).split(".")[0]) <= ms1]
with ProcessPoolExecutor(4) as ex: rows = sorted(ex.map(one, fs))
json.dump(rows, open("focus-1007.json", "w"))
lps = np.array([r[1] for r in rows], float); st = np.array([r[2] for r in rows], float)
for lo in np.arange(0.5, 1.55, 0.1):
    k = (lps >= lo - 1e-6) & (lps < lo + 0.1 - 1e-6)
    if k.any(): print(f"LENSPOS {lo:.1f}-{lo + .1:.1f}: n {k.sum():3d}  stars median {np.median(st[k]):5.0f}")
