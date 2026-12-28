"""Aperture photometry of Delta Cephei and its Hipparcos neighbours (V<5.5, 16 deg) in single astrocam frames.
Green channel only (G1+G2 plane, 2x2 superpixels). Positions: a night's own camera model, else the nearest in the
same epoch, then a per-frame offset vote + affine on the neighbours, so a drifted mount or a borrowed model is fine.
Writes OUT/<night>.csv: one row per star per frame. Sun < -12 deg, cover open, one frame every STEP minutes.
usage (muppet, astro venv): cep_phot.py OUT STEP_MIN JOBS NIGHT..."""
import sys, os, glob, csv, warnings, numpy as np, datetime as dt
from concurrent.futures import ProcessPoolExecutor
warnings.filterwarnings("ignore"); sys.path.insert(0, os.path.expanduser("~/astro"))
from astropy.io import fits; from astropy.time import Time; import astropy.units as u
from astropy.coordinates import SkyCoord, AltAz, EarthLocation, get_sun
from scipy.ndimage import median_filter, maximum_filter
from astro.skyglow import CameraModel, _enu; from astro.cover import frame_open
B = "/mnt/bigstore/astro-data/astrocam-frames"; M31 = os.path.expanduser("~/tmp/m31/build")
LOC = EarthLocation(lat=51.3948 * u.deg, lon=-0.2923 * u.deg); RAD = (3, 4, 5, 6, 8)
cat = [l.split("\t") for l in open("hip-cep.tsv") if l[:1] != "#"]; cat = [r for r in cat if len(r) >= 5 and r[0].strip().isdigit()]
HIP = np.array([int(r[0]) for r in cat]); SC = SkyCoord([float(r[1]) for r in cat] * u.deg, [float(r[2]) for r in cat] * u.deg)
def epoch(n): return 2 if n < "2026-08-20" else 3 if n < "2026-10-17" else 4 if n == "2026-10-17" else 5
def models():
    m = {p.split("/")[-2]: p for p in glob.glob(f"{M31}/*/cammodel.json")}
    m.update({p.split("/")[-2]: p for p in glob.glob(f"{B}/2026-*/skyglow-cammodel.json")}); return m
def model_for(n):
    loc = {p[3:-5]: p for p in glob.glob("cm-2026-*.json")}   # solve_night.py: 10-18..22, before the storm remount of 10-23/25
    loc = {k: v for k, v in loc.items() if epoch(k) == epoch(n)}
    if loc and (epoch(n) == 2 or "2026-10-18" <= n <= "2026-10-22"):   # epoch 2 (before the 08-20 remount) has solved pointings only
        k = min(loc, key=lambda k: abs((dt.date.fromisoformat(k) - dt.date.fromisoformat(n)).days)); return k, loc[k]
    c = {k: v for k, v in models().items() if epoch(k) == epoch(n) and k < "2026-11-29"}
    if not c: return None, None
    k = min(c, key=lambda k: abs((dt.date.fromisoformat(k) - dt.date.fromisoformat(n)).days)); return k, c[k]
def one(job):
    path, mp = job
    try:
        if not frame_open(path): return None
        with fits.open(path) as h: d = h[1].data; ex = float(h[1].header["EXPTIME"])
        t = dt.datetime.fromtimestamp(int(os.path.basename(path).split(".")[0]) / 1000 + ex / 2, dt.timezone.utc)
        g1, g2 = d[0::2, 1::2], d[1::2, 0::2]; im = g1.astype(np.float32) + g2; H, W = im.shape
        aa = SC.transform_to(AltAz(obstime=Time(t), location=LOC, pressure=0)); v = _enu(aa.az.rad, aa.alt.rad)
        cm = CameraModel(mp); px, py = cm.project(v); inn = (px > -100) & (px < W + 100) & (py > -100) & (py < H + 100) & (v @ cm.b > 0.2)
        if inn.sum() < 8: return t, ex, "off", []
        x0, x1 = int(max(px[inn].min() - 130, 0)), int(min(px[inn].max() + 130, W)); y0, y1 = int(max(py[inn].min() - 130, 0)), int(min(py[inn].max() + 130, H))
        if x1 - x0 < 60 or y1 - y0 < 60: return t, ex, "off", []
        c = im[y0:y1, x0:x1]; s = c[:-1:, :-1] + c[1:, :-1] + c[:-1, 1:] + c[1:, 1:]
        bgm = median_filter(s[::3, ::3], 9); r = s - np.kron(bgm, np.ones((3, 3), np.float32))[:s.shape[0], :s.shape[1]]
        sg = 1.4826 * np.median(np.abs(r - np.median(r))); pk = (r == maximum_filter(r, 9)) & (r > 6 * sg)
        yy, xx = np.where(pk); o = np.argsort(-r[yy, xx])[:250]; P = np.c_[xx[o] + x0 + 0.5, yy[o] + y0 + 0.5]
        Q = np.c_[px, py]; D = (P[:, None] - Q[None, inn]).reshape(-1, 2); D = D[np.abs(D).max(1) < 125]
        if len(D) < 20: return t, ex, "cloud", []
        hst = np.histogram2d(D[:, 0], D[:, 1], bins=[np.arange(-126, 127, 4)] * 2)[0]; hs = hst[:-1, :-1] + hst[1:, :-1] + hst[:-1, 1:] + hst[1:, 1:]
        i, j = np.unravel_index(np.argmax(hs), hs.shape); off = np.array([-122 + 4 * i, -122 + 4 * j], float); nv = int(hs[i, j])
        if nv < 8: return t, ex, "cloud", []
        A = np.c_[np.ones(len(Q)), (Q - Q[inn].mean(0)) / 200]; cur = Q + off
        for rad in (7, 4, 3):
            dd = np.hypot(*(P[:, None] - cur[None]).transpose(2, 0, 1)); k = dd.argmin(0); ok = (dd.min(0) < rad) & inn
            if ok.sum() < 6: return t, ex, "cloud", []
            cur = Q + A @ np.linalg.lstsq(A[ok], (P[k] - Q)[ok], rcond=None)[0]
        rows = []; nm = int(ok.sum()); g = np.arange(-15, 16); Y, X = np.meshgrid(g, g, indexing="ij")
        for n in np.where(inn)[0]:
            x, y = cur[n]; xi, yi = int(round(x)), int(round(y))
            if not (16 <= xi < W - 16 and 16 <= yi < H - 16): continue
            cut = im[yi - 15:yi + 16, xi - 15:xi + 16]; rr = np.hypot(X, Y); ann = cut[(rr > 10) & (rr <= 15)]
            bg = np.median(ann); ann = ann[np.abs(ann - bg) < 3 * 1.4826 * np.median(np.abs(ann - bg)) + 1e-3]; bg = ann.mean() if len(ann) else bg
            q = (cut - bg) * (np.hypot(X - (x - xi), Y - (y - yi)) < 4); q = q.clip(0); tot = q.sum()
            if tot <= 0: continue
            dx, dy = (q * X).sum() / tot, (q * Y).sum() / tot; R = np.hypot(X - dx, Y - dy)
            fl = [((cut - bg) * np.clip(a + 0.5 - R, 0, 1)).sum() / ex for a in RAD]      # soft-edged apertures, ADU/s
            raw = max(int(g1[yi - 3:yi + 4, xi - 3:xi + 4].max()), int(g2[yi - 3:yi + 4, xi - 3:xi + 4].max()))
            rows.append([int(HIP[n]), round(xi + dx, 2), round(yi + dy, 2), round(float(aa.alt.deg[n]), 2), round(float(bg), 2), raw] + [round(float(f), 3) for f in fl])
        return t, ex, f"ok {nm} {off[0]:.0f} {off[1]:.0f}", rows
    except Exception as e:
        return None if not isinstance(e, ValueError) else ("err", str(e))
def pick(n, step):
    fs = sorted(glob.glob(f"{B}/{n}/[0-2][0-9]/*.fits.fz"), key=lambda p: int(os.path.basename(p).split(".")[0])); out, last = [], -1e18
    for p in fs:
        ms = int(os.path.basename(p).split(".")[0])
        if ms - last >= step * 60000: out.append(p); last = ms
    if not out: return []
    T = Time([int(os.path.basename(p).split(".")[0]) / 1000 for p in out], format="unix")
    sa = get_sun(T).transform_to(AltAz(obstime=T, location=LOC)).alt.deg
    # only while Delta itself is in the frame (it leaves over the top edge ~2-3 h after dusk in October)
    aa = SkyCoord(337.29278 * u.deg, 58.41520 * u.deg).transform_to(AltAz(obstime=T, location=LOC, pressure=0)); v = _enu(aa.az.rad, aa.alt.rad)
    cm = CameraModel(model_for(n)[1]); x, y = cm.project(v); inn = (v @ cm.b > 0.2) & (x > 0) & (x < 2304) & (y > 0) & (y < 1296)
    return [p for p, s, i in zip(out, sa, inn) if s < -12 and i]
if __name__ == "__main__":
    out, step, J, nights = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]; os.makedirs(out, exist_ok=True)
    with ProcessPoolExecutor(J) as ex:
        for n in nights:
            k, mp = model_for(n)
            if mp is None: print(n, "no model in epoch", epoch(n)); continue
            res = list(ex.map(one, [(p, mp) for p in pick(n, step)], chunksize=4)); st = {}
            with open(f"{out}/{n}.csv", "w", newline="") as fh:
                w = csv.writer(fh); w.writerow(["utc", "exp", "hip", "x", "y", "alt", "bg", "raw"] + [f"f{a}" for a in RAD])
                for r in res:
                    key = "closed/err" if r is None else r[1][:40] if r[0] == "err" else r[2].split()[0]; st[key] = st.get(key, 0) + 1
                    if key == "ok": [w.writerow([r[0].isoformat()[:19], r[1]] + q) for q in r[3]]
            inf = [r[2].split() for r in res if r and r[0] != "err" and r[2][:2] == "ok"]
            print(n, f"model {k}", st, "median matched", np.median([int(i[1]) for i in inf]) if inf else 0, "offset", inf[len(inf) // 2][2:] if inf else "", flush=True)
