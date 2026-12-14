#!/usr/bin/env python3
"""hqfs HDR "night held still" (astro-science #1163, 2026-12-13), first for the night of 2026-12-11.

The night alternates 99 x 3 s with 1 x 0.1 s (a ~5 min cycle). The 3 s frames saturate Polaris;
the 0.1 s frames (30x less light) do not. Both sets are derotated about the pole onto the same
canvas, the 3 s still ignores saturated pixels, and saturated cores are filled from the 0.1 s
still scaled by the exposure ratio (checked on Polaris's unsaturated wings).

Derived from night_still.py (10-30), with three changes:
  * the pole is FITTED from Polaris's own circle in the 0.1 s frames (pointing moves between
    nights), which also gives the sense of rotation;
  * rotation uses each frame's timestamp, not its index (the 0.1 s frames break the 3 s cadence);
  * background blocks ignore a disc round Polaris's predicted position, so its halo does not
    dig a dark ring.

Stages (STAGE env): pole -> print the fit and stop; run -> build everything.
Run on muppet (nohup), not through an ssh that might die.
"""
import csv, glob, os, sys, time, json
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[v] = "1"
os.nice(15)
import numpy as np
from astropy.io import fits
from scipy import ndimage as ndi
from scipy.optimize import least_squares
from PIL import Image

NIGHT = sys.argv[1] if len(sys.argv) > 1 else "2026-12-11"
ROOT = os.environ.get("BIGSTORE", "/mnt/bigstore/astro-data") + "/xoverpi-frames/night/" + NIGHT
OUT = os.path.expanduser(f"~/tmp/hqfs-hdr-{NIGHT}"); os.makedirs(OUT, exist_ok=True)
STAGE = os.environ.get("STAGE", "run")
STEP = int(os.environ.get("STEP", "2"))          # long frames: use 1 in STEP
# clear spells at the pole (brightness.csv: Polaris saturating / faint stars showing), UTC hh:mm
SPELLS = json.loads(os.environ.get("SPELLS", '[["17:10","21:00"],["22:45","05:00"]]'))
BLACK, SAT = 256.0, 4000.0
OMEGA = 2 * np.pi / 86164.0905                    # sidereal rad/s
OUT_W, BORDER = 2000, 100
start = time.time()

def in_spell(iso):
    hm = iso[11:16]
    for a, b in SPELLS:
        if (a <= b and a <= hm < b) or (a > b and (hm >= a or hm < b)):
            return True
    return False

rows = list(csv.DictReader(open(f"{ROOT}/brightness.csv")))
ALL = {os.path.basename(f): f for f in glob.glob(f"{ROOT}/[0-2][0-9]/*.fits.fz")}
fn = lambda r: ALL[os.path.basename(r["filename"])]
rows = [r for r in rows if os.path.basename(r.get("filename") or "") in ALL]
longs = [(int(r["epoch_ms"]) / 1000 + float(r["exptime"]) / 2, fn(r)) for r in rows
         if float(r["exptime"]) > 1 and in_spell(r["iso_utc"])]
shorts = [(int(r["epoch_ms"]) / 1000 + float(r["exptime"]) / 2, fn(r)) for r in rows if float(r["exptime"]) < 1]
RATIO_NOM = np.median([float(r["exptime"]) for r in rows if float(r["exptime"]) > 1]) / \
            np.median([float(r["exptime"]) for r in rows if float(r["exptime"]) < 1])
print(f"{NIGHT}: {len(longs)} clear long frames, {len(shorts)} short; nominal ratio {RATIO_NOM:.2f}", flush=True)

def raw(f):
    with fits.open(f) as h:
        return [x for x in h if x.data is not None][0].data.astype(np.float32)

def channels(a):
    return a[0::2, 0::2], (a[0::2, 1::2] + a[1::2, 0::2]) / 2, a[1::2, 1::2]

def satmask(a):
    s = a >= SAT
    return s[0::2, 0::2] | s[0::2, 1::2] | s[1::2, 0::2] | s[1::2, 1::2]

# ---------------------------------------------------------------- pole from Polaris
pts = []
for t, f in shorts:
    g = channels(raw(f))[1] - BLACK
    g = g - np.median(g)
    sm = ndi.gaussian_filter(g, 2)
    y, x = np.unravel_index(np.argmax(sm), sm.shape)
    if sm[y, x] < 60:                      # Polaris not in the field (or cloud)
        continue
    y0, x0 = max(y - 12, 0), max(x - 12, 0)
    box = np.clip(g[y0:y + 13, x0:x + 13], 0, None)
    cy, cx = ndi.center_of_mass(box)
    pts.append((t, x0 + cx, y0 + cy, float(sm[y, x])))
pts = np.array(pts)
print(f"Polaris centroids in {len(pts)} short frames, peak (smoothed) median {np.median(pts[:, 3]):.0f}", flush=True)
T0 = float(np.median(pts[:, 0]))

def model(p, t, s):
    px, py, r, ph = p
    a = ph + s * OMEGA * (t - T0)
    return px + r * np.cos(a), py + r * np.sin(a)

best = None
for s in (1, -1):
    x0 = [pts[:, 1].mean(), pts[:, 2].mean() - 1000, 1000, 0]
    for ph0 in np.linspace(-np.pi, np.pi, 8, endpoint=False):
        x0[3] = ph0
        x0[0] = pts[:, 1].mean() - 1000 * np.cos(ph0); x0[1] = pts[:, 2].mean() - 1000 * np.sin(ph0)
        res = least_squares(lambda p: np.concatenate([a - b for a, b in zip(model(p, pts[:, 0], s), (pts[:, 1], pts[:, 2]))]), x0)
        rms = np.sqrt(np.mean(res.fun ** 2))
        if best is None or rms < best[0]:
            best = (rms, s, res.x)
rms, SIGN, (PX, PY, R, PH) = best
arc = np.degrees(OMEGA * (pts[:, 0].max() - pts[:, 0].min()))
print(f"pole at superpixel ({PX:.1f}, {PY:.1f}), Polaris radius {R:.1f} superpx "
      f"({R * 4.26 / 3600:.3f} deg at 4.26\"/superpx), sense {SIGN:+d}, rms {rms:.2f} superpx, arc {arc:.0f} deg", flush=True)
json.dump(dict(night=NIGHT, PX=PX, PY=PY, R=R, PH=PH, SIGN=SIGN, T0=T0, rms=rms, n=len(pts)), open(f"{OUT}/pole.json", "w"), indent=1)
if STAGE == "pole":
    sys.exit(0)

# ---------------------------------------------------------------- fixed pattern, background
def level(cube):
    med = np.median(cube, axis=(1, 2), keepdims=True)
    keep = np.abs(cube - med) < 6
    return ((cube * keep).sum(axis=(1, 2)) / keep.sum(axis=(1, 2)))[:, None, None]

def fixed(frames, every):
    ref = []
    for c in range(3):
        cube = np.array([channels(raw(f))[c] for _, f in frames[::every]])
        cube -= level(cube)
        ref.append(np.median(cube, axis=0)); del cube
    return ref

if STAGE != "merge":
    ref_long = fixed(longs, max(1, len(longs) // 40))
    ref_short = fixed(shorts, max(1, len(shorts) // 40))
    H, Wd = ref_long[0].shape
else:
    H, Wd = [n // 2 for n in raw(longs[0][1]).shape]
print(f"fixed patterns done {time.time() - start:.0f}s", flush=True)
yy, xx = np.mgrid[:H, :Wd].astype(np.float32)

def bg(a, mask):
    h, w = a.shape
    bh, bw = h // 64, w // 64
    blk = lambda z: z[:bh * 64, :bw * 64].reshape(bh, 64, bw, 64).transpose(0, 2, 1, 3).reshape(bh, bw, -1)
    b = blk(a)
    med = np.median(b, axis=2, keepdims=True)
    keep = (np.abs(b - med) < 6) & ~blk(mask)
    n = keep.sum(axis=2)
    m = (b * keep).sum(axis=2) / np.maximum(n, 1)
    thin = n < 400
    if thin.any() and not thin.all():
        iy, ix = ndi.distance_transform_edt(thin, return_distances=False, return_indices=True)
        m = m[iy, ix]
    return ndi.zoom(m, (h / bh, w / bw), order=1)

def polaris_mask(t, rad=90):
    x, y = model((PX, PY, R, PH), t, SIGN)
    return (xx - x) ** 2 + (yy - y) ** 2 < rad ** 2

def rot(t):
    return -SIGN * OMEGA * (t - T0) + SPIN

OFF = os.path.join(OUT, "offsets.npz")
OFFS = np.load(OFF) if os.path.exists(OFF) and os.environ.get("NO_OFFSETS") != "1" else None
print("per-frame offsets:", "none" if OFFS is None else f"{len(OFFS['t'])} samples from {OFF}", flush=True)

def offset(t):
    """where the frame's stars really are relative to the rigid rotation (superpx): the tube moves"""
    if OFFS is None: return 0.0, 0.0
    return float(np.interp(t, OFFS["t"], OFFS["dx"])), float(np.interp(t, OFFS["t"], OFFS["dy"]))

def sky(t):
    th = rot(t); c, s = np.cos(th), np.sin(th)
    ox, oy = offset(t)
    dx, dy = xx - ox - PX, yy - oy - PY
    return c * dx - s * dy, s * dx + c * dy

# canvas: middle of the field straight above the pole, as an arch
fc = np.array([(Wd - 1) / 2 - PX, (H - 1) / 2 - PY])
SPIN = 0.0
SPIN = -np.pi / 2 - np.arctan2(*(lambda v: (v[1], v[0]))(
    (lambda th: (np.cos(th) * fc[0] - np.sin(th) * fc[1], np.sin(th) * fc[0] + np.cos(th) * fc[1]))(rot(T0))))
corners = []
for t, _ in longs[::50] + shorts:
    sx, sy = sky(t)
    corners += [(sx[i, j], sy[i, j]) for i in (0, -1) for j in (0, -1)]
corners = np.array(corners)
cx0, cy0 = corners.min(axis=0); cx1, cy1 = corners.max(axis=0)
scale = (cx1 - cx0 + 1) / OUT_W
OUT_H = int((cy1 - cy0 + 1) / scale) + 1
print(f"canvas {OUT_W} x {OUT_H}, {scale:.2f} superpx per output px = {scale * 4.26:.1f} arcsec/px", flush=True)

def accumulate(frames, ref, label, use_sat):
    npx = OUT_H * OUT_W
    sums = np.zeros((3, npx)); wts = np.zeros((3, npx)); cover = np.zeros(npx)
    for k, (t, f) in enumerate(frames):
        a = raw(f)
        sat = satmask(a) if use_sat else None
        ch = channels(a)
        pm = polaris_mask(t)
        sx, sy = sky(t)
        i = (((sy - cy0) / scale).astype(np.int64) * OUT_W + ((sx - cx0) / scale).astype(np.int64)).ravel()
        cover += np.bincount(i, minlength=npx)
        w = np.ones(H * Wd) if sat is None else (~sat).ravel().astype(np.float64)
        for c in range(3):
            r = ch[c] - ref[c]
            r = r - bg(r, pm | (sat if sat is not None else False))
            sums[c] += np.bincount(i, r.ravel() * w, minlength=npx)
            wts[c] += np.bincount(i, w, minlength=npx)
        if k % 500 == 0:
            print(f"  {label} {k + 1}/{len(frames)} {time.time() - start:.0f}s", flush=True)
    img = np.array([sums[c] / np.maximum(wts[c], 1) for c in range(3)]).reshape(3, OUT_H, OUT_W)
    return img, wts.reshape(3, OUT_H, OUT_W), cover.reshape(OUT_H, OUT_W)

if STAGE == "merge":            # re-merge and re-render from the saved stills, no frames read
    z = np.load(f"{OUT}/short.npz"); S, Sw, Sc = z["img"], z["w"], z["cover"]
    z = np.load(f"{OUT}/long.npz"); L, Lw, Lc = z["img"], z["w"], z["cover"]
else:
    S, Sw, Sc = accumulate(shorts, ref_short, "short", False)
    np.savez(f"{OUT}/short.npz", img=S.astype(np.float32), w=Sw.astype(np.float32), cover=Sc.astype(np.float32))
    L, Lw, Lc = accumulate(longs[::STEP], ref_long, "long", True)
    np.savez(f"{OUT}/long.npz", img=L.astype(np.float32), w=Lw.astype(np.float32), cover=Lc.astype(np.float32))

# ---------------------------------------------------------------- scale and merge
frac = Lw / np.maximum(Lc, 1)                         # unsaturated share of the long frames
good = Lc >= np.percentile(Lc[Lc > 0], 50)
# exposure ratio checked on Polaris's wings: unsaturated in every long frame, well up in the short
pol_x, pol_y = None, None
Sl = S.mean(axis=0); Ll = L.mean(axis=0)
yp, xp = np.unravel_index(np.argmax(ndi.gaussian_filter(Sl, 2)), Sl.shape)
rr = np.hypot(*np.mgrid[:OUT_H, :OUT_W] - np.array([yp, xp])[:, None, None])
wing = (rr > 3) & (rr < 25) & (frac.min(axis=0) > 0.999) & (Sl > 5 * 1.4826 * np.median(np.abs(Sl[good])))
k = float(np.sum(Ll[wing] * Sl[wing]) / np.sum(Sl[wing] ** 2)) if wing.sum() > 20 else RATIO_NOM
print(f"Polaris at output ({xp}, {yp}); wing pixels {int(wing.sum())}; ratio long/short {k:.2f} (nominal {RATIO_NOM:.2f})", flush=True)
# Use the short still only in real saturated cores: where at least 10% of the long samples
# saturated. A pixel that lost one or two samples (a hot photosite sweeping an arc, a cosmic
# ray) keeps the long mean, which ignores those samples and so is not biased; swapping in the
# short still there would paint arcs of noise 100x the long still's. Feathered at the edge.
core = (frac.min(axis=0) < 0.9) & (Lc > 0)
core = ndi.binary_dilation(core, iterations=2)
b = 1 - ndi.gaussian_filter(core.astype(np.float32), 1.5)
b = np.where(core, 0, b)[None].repeat(3, axis=0)
print(f"short still used in {int(core.sum())} output px (feathered)", flush=True)
have_s = Sc > 0
HDR = np.where(have_s[None], b * L + (1 - b) * k * S, L)
np.save(f"{OUT}/hdr.npy", HDR.astype(np.float32))

# ---------------------------------------------------------------- stretch: one asinh on luminance, colour kept
def render(img, name, top):
    rgb = np.zeros_like(img)
    for c in range(3):
        v = img[c][good]
        rgb[c] = img[c] - v[np.abs(v - np.median(v)) < 1.5].mean()
    noise = 1.4826 * np.median(np.abs(rgb.mean(axis=0)[good]))
    lum = np.clip(rgb.mean(axis=0), 1e-6, None)
    a = 2 * noise
    gain = np.arcsinh(lum / a) / np.arcsinh(top / a) / lum
    out = np.clip(rgb * gain[None], 0, 1)
    out *= (np.clip(Lc / np.percentile(Lc[Lc > 0], 50), 0, 1) ** 0.7)[None]
    img8 = np.pad((255 * out.transpose(1, 2, 0)).astype(np.uint8), ((BORDER, BORDER), (BORDER, BORDER), (0, 0)))
    Image.fromarray(img8).save(f"{OUT}/{name}.png")
    print(f"saved {name}.png  noise {noise:.4f}  top {top:.1f}  dynamic range {top / noise:.0f}:1", flush=True)

top_hdr = float(ndi.gaussian_filter(HDR.mean(axis=0), 1).max())
render(HDR, "hdr_still", top_hdr)
render(L, "long_only_same_stretch", top_hdr)       # same stretch: shows what the cores lose
render(L, "long_only_own_stretch", float(np.percentile(L.mean(axis=0)[good], 99.97)))
print(f"done {time.time() - start:.0f}s", flush=True)
