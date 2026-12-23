"""Whole-plate vs local (M31 window) per-frame alignment on 10-13 (astro-science #1187): the displacement the
global similarity implies at M31's position in each frame vs the local translation-only fit, in 20-min bins.
A drift in the difference = along-track smear in the global stack; noise only = global was fine."""
import os, sys, numpy as np, datetime as dt, importlib.util, importlib.machinery, warnings; warnings.filterwarnings("ignore")
spec = importlib.util.spec_from_loader("ds", importlib.machinery.SourceFileLoader("ds", os.path.expanduser("~/astro/bin/derot-sky")))
ds = importlib.util.module_from_spec(spec); sys.argv = ["x"]; spec.loader.exec_module(ds)
ns = {}; exec(open("m31_cover.py").read().split("day = ")[0], ns); enu = ns["enu"]
N = "/mnt/bigstore/astro-data/astrocam-frames/2026-10-13"; cm = ds.CameraModel(f"{N}/skyglow-cammodel.json")
G = ds.load_align(f"{N}/derot-sky-align.npy"); L = ds.load_align("roi/align-1013.npy")
rows = []
for ms in sorted(set(G) & set(L)):
    t = dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc)
    if not (dt.datetime(2026, 10, 13, 19, 10, tzinfo=dt.timezone.utc) <= t < dt.datetime(2026, 10, 13, 22, 20, tzinfo=dt.timezone.utc)): continue
    x, y = cm.project(enu(ds.mid(t))); gx, gy = ds._apply_align(x, y, cm, G[ms])
    rows.append((ms, x, y, gx - x, gy - y, L[ms][0], L[ms][1]))
r = np.array(rows); t0 = r[0, 0]
print(f"{len(r)} frames in both; M31 moves from ({r[0,1]:.0f},{r[0,2]:.0f}) to ({r[-1,1]:.0f},{r[-1,2]:.0f})")
for b in range(0, 200, 20):
    k = ((r[:, 0] - t0) / 6e4 >= b) & ((r[:, 0] - t0) / 6e4 < b + 20)
    if k.sum() < 5: continue
    g, l = r[k, 3:5], r[k, 5:7]; d = l - g
    print(f"+{b:3d} min n={k.sum():3d} global ({np.median(g[:,0]):+.2f},{np.median(g[:,1]):+.2f}) local ({np.median(l[:,0]):+.2f},{np.median(l[:,1]):+.2f}) "
          f"diff ({np.median(d[:,0]):+.2f},{np.median(d[:,1]):+.2f}) scatter local {1.48*np.median(np.abs(l-np.median(l,0)),0).round(2)}")
