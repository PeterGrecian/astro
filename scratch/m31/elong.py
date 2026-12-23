"""Star elongation near M31: raw frame (trailing only) vs stacks (trailing + registration), with the
trail predicted by the camera model (astro-science #1187). Second moments of isolated stars within
150 px of M31 (outside 40 px of its centre) on a 31-px-median-subtracted image.
usage: elong.py  (paths below; run in ~/tmp/m31 on muppet with DEROT_CAMERA=astrocam)"""
import os, sys, glob, numpy as np, datetime as dt, importlib.util, importlib.machinery, warnings; warnings.filterwarnings("ignore")
from astropy.io import fits; from scipy.ndimage import median_filter, maximum_filter
spec = importlib.util.spec_from_loader("ds", importlib.machinery.SourceFileLoader("ds", os.path.expanduser("~/astro/bin/derot-sky")))
ARGS = sys.argv[1:]; ds = importlib.util.module_from_spec(spec); sys.argv = ["x"]; spec.loader.exec_module(ds)
sys.path.insert(0, os.path.expanduser("~/astro")); from astro.skyglow import CameraModel
ns = {}; exec(open("m31_cover.py").read().split("day = ")[0], ns); enu = ns["enu"]
CX, CY = 2151, 1098
def shape(im, cx=CX, cy=CY, raw=False):
    CXl, CYl = int(cx), int(cy)
    sub = im[CYl - 170:CYl + 170, CXl - 170:min(CXl + 170, im.shape[1])].astype(float); sub = np.nan_to_num(sub - median_filter(np.nan_to_num(sub), 31))
    s = 1.4826 * np.median(np.abs(sub)); s = s if s > 0 else np.std(sub); pk = (sub == maximum_filter(sub, 13)) & (sub > 12 * s)
    ys, xs = np.where(pk); out = []
    if len(ys) > 3000: return f'{len(ys)} peaks: noise estimate broken'
    for y, x in zip(ys, xs):
        if not (12 <= y < sub.shape[0] - 12 and 12 <= x < sub.shape[1] - 12) or np.hypot(y - 170, x - 170) < 40: continue
        if ((np.abs(ys - y) < 14) & (np.abs(xs - x) < 14)).sum() > 1: continue
        p = np.clip(sub[y - 7:y + 8, x - 7:x + 8], 0, None); g = np.arange(-7, 8); t = p.sum()
        my, mx = (p.sum(1) * g).sum() / t, (p.sum(0) * g).sum() / t; Y, X = np.meshgrid(g - my, g - mx, indexing="ij")
        a, b, c = (p * X * X).sum() / t, (p * Y * Y).sum() / t, (p * X * Y).sum() / t
        l1, l2 = np.linalg.eigvalsh([[a, c], [c, b]])[::-1]
        out.append((np.sqrt(l1), np.sqrt(max(l2, 1e-3)), 0.5 * np.degrees(np.arctan2(2 * c, a - b))))
    o = np.array(out)
    if raw: return o
    pa = 0.5 * np.degrees(np.angle(np.mean(np.exp(2j * np.radians(o[:, 2])) * (o[:, 0] - o[:, 1]))))
    return f"n={len(o):3d} major {np.median(o[:,0]):.2f} minor {np.median(o[:,1]):.2f} ratio {np.median(o[:,0]/o[:,1]):.2f} PA {pa:+5.0f}"
cam = CameraModel("astrocam-1013.json")
for night, ref in ([] if ARGS else [("2026-10-13", "19:40:00"), ("2026-09-21", None)]):
    fr = ds.night_frames(night); exp = ds.EXPTIME_S
    if ref is None:   # sidereal-matched ref used by build-nights.sh
        d = (dt.date(2026, 10, 13) - dt.date.fromisoformat(night)).days
        t0 = dt.datetime.fromisoformat(night + "T19:40:00+00:00") + dt.timedelta(seconds=d * 86400 * (1 - 86164.0905 / 86400))
    else: t0 = ds.utc_on_night(night, ref)
    t, p = min(fr, key=lambda f: abs(f[0] - t0))
    a = np.array(cam.project(enu(t))); b = np.array(cam.project(enu(t + dt.timedelta(seconds=exp))))
    v = b - a; print(f"{night} {exp:g} s frame: predicted trail {np.hypot(*v):.2f} px at PA {np.degrees(np.arctan2(v[1], v[0])):+5.0f}")
    pool = []
    for k in range(20):
        tk = t0 + dt.timedelta(minutes=-30 + 9 * k); tk_, pk = min(fr, key=lambda f: abs(f[0] - tk))
        x, y = cam.project(enu(tk_))
        if 180 < x < 2304 - 10 and 180 < y < 1296 - 180: pool.append(shape(ds.load_binned(pk), x, y, raw=True))
    o = np.concatenate([q for q in pool if len(q)])
    pa = 0.5 * np.degrees(np.angle(np.mean(np.exp(2j * np.radians(o[:, 2])) * (o[:, 0] - o[:, 1]))))
    print(f"   raw x{len(pool)}  n={len(o):3d} major {np.median(o[:,0]):.2f} minor {np.median(o[:,1]):.2f} ratio {np.median(o[:,0]/o[:,1]):.2f} PA {pa:+5.0f}")
for s in ARGS or ["stack-1013", "build/2026-09-21/stack", "stack-4n", "stack-17nf"]:
    im = fits.getdata(f"{s}/derot-sky.fits"); im = im.sum(0) if im.ndim == 3 else im
    print(f"{s:24s} {shape(im)}")
