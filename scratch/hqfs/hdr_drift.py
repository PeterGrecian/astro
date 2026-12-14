"""Does the fitted rotation hold all night? Map bright canvas stars back into single 3 s frames
spread over both clear spells and measure where they really are (superpixels)."""
import os, sys, json, csv, glob, numpy as np
from astropy.io import fits
from scipy import ndimage as ndi
sys.argv = ["x", "2026-12-11"]
D = os.path.expanduser("~/tmp/hqfs-hdr-2026-12-11")
P = json.load(open(f"{D}/pole.json")); PX, PY, R, PH, SIGN, T0 = (P[k] for k in ("PX", "PY", "R", "PH", "SIGN", "T0"))
OMEGA = 2 * np.pi / 86164.0905; H, Wd, OUT_W = 760, 1014, 2000
ROOT = "/mnt/bigstore/astro-data/xoverpi-frames/night/2026-12-11"
ALL = {os.path.basename(f): f for f in glob.glob(f"{ROOT}/[0-2][0-9]/*.fits.fz")}
rows = [r for r in csv.DictReader(open(f"{ROOT}/brightness.csv")) if os.path.basename(r["filename"]) in ALL]
def ins(hm): return ("17:10" <= hm < "21:00") or hm >= "22:45" or hm < "05:00"
longs = [(int(r["epoch_ms"]) / 1000 + float(r["exptime"]) / 2, ALL[os.path.basename(r["filename"])], r["iso_utc"][11:16])
         for r in rows if float(r["exptime"]) > 1 and ins(r["iso_utc"][11:16])]
shorts = [int(r["epoch_ms"]) / 1000 + float(r["exptime"]) / 2 for r in rows if float(r["exptime"]) < 1]
yy, xx = np.mgrid[:H, :Wd].astype(np.float32)
fc = np.array([(Wd - 1) / 2 - PX, (H - 1) / 2 - PY])
rot0 = lambda t: -SIGN * OMEGA * (t - T0)
th = rot0(T0); v = (np.cos(th) * fc[0] - np.sin(th) * fc[1], np.sin(th) * fc[0] + np.cos(th) * fc[1])
SPIN = -np.pi / 2 - np.arctan2(v[1], v[0])
def sky(t):
    th = rot0(t) + SPIN; c, s = np.cos(th), np.sin(th); dx, dy = xx - PX, yy - PY
    return c * dx - s * dy, s * dx + c * dy
cs = []
for t in [x[0] for x in longs[::50]] + shorts:
    sx, sy = sky(t); cs += [(sx[i, j], sy[i, j]) for i in (0, -1) for j in (0, -1)]
cs = np.array(cs); cx0, cy0 = cs.min(0); cx1, cy1 = cs.max(0); scale = (cx1 - cx0 + 1) / OUT_W
L = np.load(f"{D}/long.npz"); lum = L["img"].mean(0); good = L["cover"] >= np.percentile(L["cover"][L["cover"] > 0], 50)
sm = ndi.gaussian_filter(lum, 1.5); noise = 1.4826 * np.median(np.abs(lum[good]))
lab, n = ndi.label((sm > 8 * noise) & good)
cm = np.array(ndi.center_of_mass(np.clip(lum, 0, None), lab, range(1, n + 1)))
fl = np.array(ndi.sum(np.clip(lum, 0, None), lab, range(1, n + 1)))
stars = cm[np.argsort(-fl)][1:40]          # skip Polaris
def to_frame(oy, ox, t):
    sx = cx0 + (ox + 0.5) * scale; sy = cy0 + (oy + 0.5) * scale
    th = -(rot0(t) + SPIN); c, s = np.cos(th), np.sin(th)
    return PY + s * sx + c * sy, PX + c * sx - s * sy
print("time  n  median dx  median dy  (superpx, measured - predicted)")
SAMPLE = int(os.environ.get("SAMPLE", "25"))
out = []
for t, f, hm in longs[::SAMPLE]:
    with fits.open(f) as h: a = [x for x in h if x.data is not None][0].data.astype(np.float32)
    g = (a[0::2, 1::2] + a[1::2, 0::2]) / 2; g -= np.median(g)
    gs = ndi.gaussian_filter(g, 1.5); res = []
    for oy, ox in stars:
        y, x = to_frame(oy, ox, t)
        if not (20 < y < H - 20 and 20 < x < Wd - 20): continue
        yi, xi = int(round(y)), int(round(x)); box = gs[yi - 12:yi + 13, xi - 12:xi + 13]
        my, mx = np.unravel_index(np.argmax(box), box.shape)
        if box[my, mx] < 5 * 1.4826 * np.median(np.abs(gs)): continue
        sub = np.clip(g[yi - 12 + my - 4:yi - 12 + my + 5, xi - 12 + mx - 4:xi - 12 + mx + 5], 0, None)
        cy, cx = ndi.center_of_mass(sub)
        res.append((yi - 12 + my - 4 + cy - y, xi - 12 + mx - 4 + cx - x))
    r = np.array(res)
    if len(r) >= 3:
        out.append((t, np.median(r[:, 1]), np.median(r[:, 0]), len(r)))
        if len(out) % 20 == 0: print(f"{hm}  {len(r):2d}  {out[-1][1]:+6.2f}  {out[-1][2]:+6.2f}", flush=True)
o = np.array(out)
# reject single-sample outliers against a running median of 5
from scipy.signal import medfilt
for c in (1, 2):
    m = medfilt(o[:, c], 5); bad = np.abs(o[:, c] - m) > 1.5; o[bad, c] = m[bad]
prev = os.path.join(D, "offsets.npz")
if os.path.exists(prev) and os.environ.get("ACCUM") == "1":     # second pass measures what is left: add it on
    q = np.load(prev); o[:, 1] += np.interp(o[:, 0], q["t"], q["dx"]); o[:, 2] += np.interp(o[:, 0], q["t"], q["dy"])
np.savez(prev, t=o[:, 0], dx=o[:, 1], dy=o[:, 2], n=o[:, 3])
print("saved", len(o), "offsets; dx range %.1f..%.1f, dy %.1f..%.1f" % (o[:, 1].min(), o[:, 1].max(), o[:, 2].min(), o[:, 2].max()))
