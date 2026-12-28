# plate-solve the central crop of clear frames of a night, refit only the pointing of a base model (default 10-27) -> cm-NIGHT.json
# usage: solve_night.py NIGHT [BASE_CAMMODEL.json]
import sys, os, glob, json, subprocess, tempfile, warnings, numpy as np, datetime as dt; warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser("~/astro")); from astropy.io import fits; from astropy.wcs import WCS
from astropy.time import Time; import astropy.units as u; from astropy.coordinates import SkyCoord, AltAz, EarthLocation
from scipy.optimize import least_squares; from astro.skyglow import CameraModel, _enu; from astro.cover import frame_open
B = "/mnt/bigstore/astro-data/astrocam-frames"; n = sys.argv[1]; base = json.load(open(os.path.expanduser(sys.argv[2]) if len(sys.argv) > 2 else f"{B}/2026-10-27/skyglow-cammodel.json"))
LOC = EarthLocation(lat=51.3948 * u.deg, lon=-0.2923 * u.deg)
for hh in ("20", "22", "00", "02", "19", "21", "23", "01", "03"):
    fs = sorted(glob.glob(f"{B}/{n}/{hh}/*.fits.fz")); fs = [f for f in fs[10::60] if frame_open(f)][:1]
    for f in fs:
        with fits.open(f) as h: d = h[1].data.astype(np.float32); ex = float(h[1].header["EXPTIME"])
        im = d[::2, ::2] + d[1::2, ::2] + d[::2, 1::2] + d[1::2, 1::2]; x0, y0, S = 852, 348, 600
        t = tempfile.mkdtemp(dir="."); fits.writeto(f"{t}/c.fits", im[y0:y0 + S, x0:x0 + S])
        subprocess.run(["solve-field", "--no-plots", "--scale-units", "arcsecperpix", "--scale-low", "95", "--scale-high", "150", "--cpulimit", "12", f"{t}/c.fits"], capture_output=True, timeout=40)
        if not os.path.exists(f"{t}/c.wcs"): print(n, hh, "no solve"); continue
        gx, gy = np.meshgrid(np.linspace(100, 500, 6), np.linspace(100, 500, 6)); s = WCS(f"{t}/c.wcs").pixel_to_world(gx.ravel(), gy.ravel())
        T = dt.datetime.fromtimestamp(int(os.path.basename(f).split(".")[0]) / 1000 + ex / 2, dt.timezone.utc)
        aa = s.transform_to(AltAz(obstime=Time(T), location=LOC, pressure=0)); v = _enu(aa.az.rad, aa.alt.rad); tgt = np.c_[gx.ravel() + x0, gy.ravel() + y0]
        def res(p): return (np.c_[CameraModel({**base, "az0": p[0], "alt0": p[1], "roll": p[2]}).project(v)] - tgt).ravel()
        best = min((least_squares(res, [a, base["alt0"], base["roll"] + r]) for a in base["az0"] + np.radians([0, 60, -60, 180]) for r in np.radians([0, 90, 180, 270])), key=lambda b: b.cost)
        print(n, hh, "solved; pointing", np.degrees(best.x).round(2), "rms px", np.sqrt(np.mean(best.fun ** 2)).round(2)); json.dump({**base, "az0": best.x[0], "alt0": best.x[1], "roll": best.x[2]}, open(f"cm-{n}.json", "w")); sys.exit()
