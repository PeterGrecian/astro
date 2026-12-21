"""Is the glow model hijacked by moonlit frames? (astro-science #1187) For a night: the glow-fit ratio
(clean_frames' statistic) of dark-sun frames split by Moon up/down, with the night's model, then with
the model refitted (same skyglow-model fit) on moon-down frames only. usage: moon_split.py NIGHT..."""
import sys, os, subprocess, numpy as np, warnings, importlib.util, importlib.machinery; warnings.filterwarnings("ignore")
from astropy.time import Time; from astropy.coordinates import get_body, get_sun, EarthLocation, AltAz; import astropy.units as u
spec = importlib.util.spec_from_loader("ds", importlib.machinery.SourceFileLoader("ds", os.path.expanduser("~/astro/bin/derot-sky")))
ds = importlib.util.module_from_spec(spec); sys.argv, nights = ["x"], sys.argv[1:]; spec.loader.exec_module(ds)
loc = EarthLocation(lat=51.39 * u.deg, lon=-0.30 * u.deg)
def ratio(cube, model):
    z, g = np.load(cube), np.load(model)
    gm, gs = (g["modes"][1] if g["modes"].ndim == 4 else g["modes"]), g["sky"].ravel(); M = gm.reshape(len(gm), -1)[:, gs].T
    X = z["cube"][:, 1, 0].reshape(len(z["t"]), -1)[:, gs] - (float(g["black"]) if "black" in g.files else 64.0)
    a = np.linalg.lstsq(M, X.T, rcond=None)[0].T; s0, l0 = ds.CLEAN_NOISE_REF[ds.CAMERA][59.9]
    return z["t"], np.sqrt(np.mean((X - a @ M.T) ** 2, 1)) / (s0 * np.sqrt(np.clip(X.mean(1), 1, None) / l0)), gs.sum()
for n in nights:
    d = os.path.expanduser(f"~/tmp/m31/build/{n}"); t, r, ns = ratio(d + "/skyglow-cube.npz", d + "/skyglow-model.npz")
    T = Time(t / 1000, format="unix"); fr = AltAz(obstime=T, location=loc)
    ma = get_body("moon", T, loc).transform_to(fr).alt.deg; sa = get_sun(T).transform_to(fr).alt.deg
    dark = sa < -18; up, dn = dark & (ma > 0), dark & (ma < -3)
    q = lambda v: f"n={v.sum():3d} med {np.median(r[v]) if v.any() else np.nan:5.2f}"
    print(f"{n} night model ({ns} sky blocks): moon down {q(dn)}  moon up {q(up)}")
    REF = os.path.expanduser("~/astro/astrocam/skyglow-ref.npz")
    if os.path.exists(REF):
        _, rr, nr = ratio(d + "/skyglow-cube.npz", REF)
        print(f"   camera ref model ({nr} sky blocks): moon down med {np.median(rr[dn]):5.2f} clean {(rr[dn] < 1.5).sum()}/{dn.sum()}, "
              f"moon up med {np.median(rr[up]) if up.any() else np.nan:5.2f} clean {(rr[up] < 1.5).sum()}/{up.sum()}")
    z = dict(np.load(d + "/skyglow-cube.npz")); k = np.isin(z["t"], t[dn])
    if k.sum() < 30: continue
    sub = d + "/cube-moondown.npz"; np.savez(sub, **{a: (v[k] if hasattr(v, "shape") and v.shape[:1] == z["t"].shape else v) for a, v in z.items()})
    subprocess.run([os.path.expanduser("~/astro/.venv/bin/python"), os.path.expanduser("~/astro/bin/skyglow-model"), "fit", sub, "-o", d + "/glow-moondown.npz"], capture_output=True)
    if not os.path.exists(d + "/glow-moondown.npz"): print("   moon-down refit FAILED"); continue
    # score the full cube with the moon-down model: copy it beside the full cube's name expected by ratio()
    t2, r2, ns2 = ratio(d + "/skyglow-cube.npz", d + "/glow-moondown.npz")
    print(f"   moon-down model ({ns2} sky blocks): moon down n={dn.sum()} med {np.median(r2[dn]):5.2f}, "
          f"clean<1.5 {(r2[dn] < 1.5).sum()} (was {(r[dn] < 1.5).sum()})")
