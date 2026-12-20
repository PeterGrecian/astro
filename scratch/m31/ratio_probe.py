import sys, os, re, numpy as np, importlib.machinery, importlib.util, datetime as dt
spec = importlib.util.spec_from_loader("ds", importlib.machinery.SourceFileLoader("ds", os.path.expanduser("~/astro/bin/derot-sky")))
ds = importlib.util.module_from_spec(spec); sys.argv=["x"]; spec.loader.exec_module(ds)
log = open(os.path.expanduser("~/tmp/m31/build.log")).read()
for n in sys.argv[1:] if False else os.environ["NIGHTS"].split():
    d = os.path.expanduser(f"~/tmp/m31/build/{n}")
    if not os.path.exists(d+"/skyglow-model.npz"): print(n, "no glow model"); continue
    m = re.search(rf"=== {n} .*\nref (\S+) window (\S+)-(\S+)", log)
    z = np.load(d+"/skyglow-cube.npz"); g = np.load(d+"/skyglow-model.npz")
    gmodes, gsky = (g["modes"][1] if g["modes"].ndim == 4 else g["modes"]), g["sky"].ravel()
    M = gmodes.reshape(len(gmodes), -1)[:, gsky].T
    black = float(g["black"]) if "black" in g.files else 64.0
    Xc = z["cube"][:, 1, 0].reshape(len(z["t"]), -1)[:, gsky] - black
    amp = np.linalg.lstsq(M, Xc.T, rcond=None)[0].T
    ref = ds.CLEAN_NOISE_REF[ds.CAMERA]; s0, l0 = ref[min(ref, key=lambda k: abs(k - ds.EXPTIME_S))]
    r = np.sqrt(np.mean((Xc - amp @ M.T) ** 2, 1)) / (s0 * np.sqrt(np.clip(Xc.mean(1), 1, None) / l0))
    t = np.array([dt.datetime.utcfromtimestamp(x/1000) for x in z["t"]])
    hm = np.array([x.hour*60+x.minute for x in t])
    a, b = [int(s[:2])*60+int(s[3:5]) for s in m.group(2,3)]
    w = (hm >= a) | (hm < b) if b < a else (hm >= a) & (hm < b)
    q = lambda v: " ".join(f"{x:5.2f}" for x in np.percentile(v, [5, 25, 50, 75]))
    print(f"{n} sky blocks {gsky.sum():4d} level {Xc.mean():6.1f}  all {q(r)}  win(n={w.sum()}) {q(r[w])}")
print("EXPTIME", ds.EXPTIME_S, ds.CLEAN_NOISE_REF[ds.CAMERA])
