"""HQ16 camera model (derot-sky skyglow-cammodel.json) for a night, from a solve_recent.py solve.
Same method as scratch/allcam/fithq16.py + hq16stars.py (#1107), generalised: astrometry.net .corr
least squares, refine against Hipparcos V<7.5 on the frame's detections, then the star list
(V < CUT) in the declination band the fixed field sweeps. astro-science #1163, 2026-12-14.
Usage (bigstore-run): fit_cammodel.py <night> <frame path> <solve dir> <out json> [cut 6.5]"""
import json, os, sys, numpy as np
from astropy.io import fits
from astropy.time import Time
from astropy.coordinates import SkyCoord, AltAz, EarthLocation
import astropy.units as u
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.expanduser("~/astro"))
from astro.skyglow import CameraModel
night, FR, SD, OUTF = sys.argv[1:5]; CUT = float(sys.argv[5]) if len(sys.argv) > 5 else 6.5
SD = os.path.expanduser(SD); OUTF = os.path.expanduser(OUTF)
LOC = EarthLocation(lat=51.3948 * u.deg, lon=-0.2923 * u.deg); W, H = 2028, 1520
h = fits.getheader(FR, 1); t = Time(int(os.path.basename(FR).split(".")[0]) / 1000, format="unix") + float(h["EXPTIME"]) / 2 * u.s
def altaz_vec(ra, dec):
    aa = SkyCoord(ra * u.deg, dec * u.deg).transform_to(AltAz(obstime=t, location=LOC, pressure=0))
    return np.c_[np.cos(aa.alt.rad) * np.sin(aa.az.rad), np.cos(aa.alt.rad) * np.cos(aa.az.rad), np.sin(aa.alt.rad)], aa.alt.deg
c = fits.getdata(f"{SD}/xy.corr"); mx, my = c["field_x"] - 1, c["field_y"] - 1
V, _ = altaz_vec(c["index_ra"], c["index_dec"])
w = fits.getheader(f"{SD}/xy.wcs")
cen = SkyCoord(w["CRVAL1"] * u.deg, w["CRVAL2"] * u.deg).transform_to(AltAz(obstime=t, location=LOC, pressure=0))
print(f"{len(mx)} matched stars, t {t.isot}, centre alt {cen.alt.deg:.2f} az {cen.az.deg:.2f}")
best = None
for mir in (1, -1):
    def model(q): return CameraModel(dict(lat=51.3948, lon=-0.2923, mirror=mir, az0=q[0], alt0=q[1], roll=q[2], f=q[3], k=q[4], cx=W / 2, cy=H / 2))
    def res(q): x, y = model(q).project(V); return np.r_[x - mx, y - my]
    for r0 in np.radians(np.arange(0, 360, 10)):
        r = least_squares(res, [cen.az.rad, cen.alt.rad, r0, 206264.806 / 40.2, 0.0], loss="soft_l1")
        m = np.median(np.hypot(*r.fun.reshape(2, -1)))
        if best is None or m < best[0]: best = (m, mir, r.x)
m, mir, q = best
print(f"corr fit: mirror {mir} median {m:.2f} px; alt0 {np.degrees(q[1]):.2f} az0 {np.degrees(q[0]) % 360:.2f} roll {np.degrees(q[2]):.2f}")
ax = fits.getdata(f"{SD}/xy.axy"); tree = cKDTree(np.c_[ax["X"] - 1, ax["Y"] - 1])
hip = np.load(os.path.expanduser("~/astro/scratch/saturn-walk/hip75-allsky.npy"))
HV, halt = altaz_vec(hip[:, 0], hip[:, 1]); up = halt > 5; HVu = HV[up]
def model(q): return CameraModel(dict(lat=51.3948, lon=-0.2923, mirror=mir, az0=q[0], alt0=q[1], roll=q[2], f=q[3], k=q[4], cx=q[5], cy=q[6]))
q = np.r_[q, W / 2, H / 2]
for it, tol in enumerate((6, 4, 3, 2.5)):
    x, y = model(q).project(HVu); inn = (x > 5) & (x < W - 5) & (y > 5) & (y < H - 5) & ((HVu @ model(q).b) > 0)
    d, j = tree.query(np.c_[x[inn], y[inn]], distance_upper_bound=tol); ok = np.isfinite(d)
    Vm, xm, ym = HVu[inn][ok], ax["X"][j[ok]] - 1, ax["Y"][j[ok]] - 1
    r = least_squares(lambda q: np.r_[model(q).project(Vm)[0] - xm, model(q).project(Vm)[1] - ym], q, loss="soft_l1", f_scale=1.0)
    q = r.x; e = np.hypot(*r.fun.reshape(2, -1))
    print(f"iter {it}: {ok.sum()} of {inn.sum()} matched; median {np.median(e):.2f} px p90 {np.percentile(e, 90):.2f}; f {q[3]:.1f} k {q[4]:.4f} c ({q[5]:.0f},{q[6]:.0f})")
cam = model(q)
ex = np.r_[np.linspace(0, W - 1, 50), np.full(50, W - 1.0), np.linspace(W - 1, 0, 50), np.zeros(50)]
ey = np.r_[np.zeros(50), np.linspace(0, H - 1, 50), np.full(50, H - 1.0), np.linspace(H - 1, 0, 50)]
Ve = cam.unproject(ex, ey).reshape(-1, 3); alt = np.arcsin(np.clip(Ve[:, 2], -1, 1)); az = np.arctan2(Ve[:, 0], Ve[:, 1])
ed = SkyCoord(AltAz(alt=alt * u.rad, az=az * u.rad, obstime=t, location=LOC, pressure=0)).icrs.dec.deg
lo, hi = ed.min() - 1, ed.max() + 1
sel = (hip[:, 1] > lo) & (hip[:, 1] < hi) & (hip[:, 2] < CUT)
out = dict(lat=51.3948, lon=-0.2923, mirror=mir, az0=float(q[0]), alt0=float(q[1]), roll=float(q[2]), f=float(q[3]), k=float(q[4]),
           cx=float(q[5]), cy=float(q[6]), model_note=f"equidistant+cubic about the optical axis, fixed alt-az camera; binned {W}x{H} grid (load_binned)",
           fit_night=night, fit_frame=FR, fit_utc=t.isot, fit_n=int(len(e)), fit_median_px=float(np.median(e)),
           fit_method="astro-science #1163 scratch/hq16/fit_cammodel.py (fithq16.py method): astrometry.net .corr matches, least squares; then iterated against Hipparcos V<7.5 on the frame's detections",
           stars_radec_j2000=[[round(float(a), 8), round(float(b), 8)] for a, b in hip[sel, :2]],
           stars_note=f"Hipparcos V<{CUT} (hip75-allsky.npy), {int(sel.sum())} stars, in the declination band {lo:.1f}..{hi:.1f} that HQ16's fixed field sweeps through a night (all RA); cut as #1107 hq16stars.py.")
os.makedirs(os.path.dirname(OUTF), exist_ok=True); json.dump(out, open(OUTF, "w"), indent=1)
print(f"dec band {lo:.1f}..{hi:.1f}, {sel.sum()} stars; wrote {OUTF}; alt0 {np.degrees(q[1]):.2f} az0 {np.degrees(q[0]) % 360:.2f}")
