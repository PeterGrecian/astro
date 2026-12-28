"""How firm is the blind period? Refit with (a) all nights, (b) a quality cut that never looks at the fit (bootstrap error
< 0.08 mag and neighbour scatter < 0.15 mag, read from the cep_flux.py listings), (c) sub-spans, (d) leave-one-night-out, (e) 3 harmonics.
usage: cep_robust.py FLUX.csv... -- LISTING.txt..."""
import sys, csv, numpy as np, datetime as dt
i = sys.argv.index("--"); R = {r["night"]: r for f in sys.argv[1:i] for r in csv.DictReader(open(f))}; sc = {}
for f in sys.argv[i + 1:]:
    for l in open(f):
        w = l.split()
        if len(w) > 7 and w[0][:4] == "2026" and w[0] in R and "/" in w[2]: sc[w[0]] = float(w[6])
R = [R[k] for k in sorted(R)]; n = [r["night"] for r in R]; m = np.array([float(r["V"]) for r in R]); e = np.array([float(r["err"]) for r in R])
jd = np.array([dt.datetime.fromisoformat(r["utc_mean"] + "+00:00").timestamp() / 86400 + 2440587.5 for r in R]); s = np.array([sc.get(k, 9) for k in n])
def scan(k, H=2, lo=1.5, hi=15, step=.0004):
    t, y = jd[k] - jd[k].min(), m[k]; f = np.arange(1 / hi, 1 / lo, step); c = []
    def ss(q):
        w = 2 * np.pi * t * q; A = np.column_stack([np.ones_like(w)] + [g(j * w) for j in range(1, H + 1) for g in (np.cos, np.sin)]); return ((y - A @ np.linalg.lstsq(A, y, rcond=None)[0]) ** 2).sum()
    c = np.array([ss(q) for q in f]); b = f[c.argmin()]; g = np.linspace(b - step, b + step, 81); c2 = np.array([ss(q) for q in g]); dof = max(k.sum() - 2 * H - 2, 1)
    far = np.abs(1 / f - 1 / b) > .3; return 1 / g[c2.argmin()], np.sqrt(c2.min() / dof), 1 / f[far][c[far].argmin()], np.sqrt(c[far].min() / dof)
def show(name, k, **kw): p = scan(k, **kw); print(f"{name:34s} {k.sum():3d} nights  P {p[0]:.4f}  rms {p[1]:.3f}  next other period {p[2]:.2f} rms {p[3]:.3f}"); return p[0]
A = np.ones(len(m), bool); Q = (e < .08) & (s < .15); N = np.array(n)
show("all", A); P = show("quality cut", Q); show("quality cut, 3 harmonics", Q, H=3)
for nm, a, b in (("August", "2026-08-01", "2026-08-31"), ("September", "2026-09-01", "2026-09-30"), ("October", "2026-10-01", "2026-10-31")): show(nm + ", quality cut", Q & (N >= a) & (N <= b))
for H in (4, 5): show(f"quality cut, {H} harmonics", Q, H=H)
E0, PL = 2455479.905, 5.366208                                     # GCVS (VizieR B/gcvs)
def maxi(k, H, P):                                                  # time of the fitted maximum nearest mid-span
    t0 = jd[k].mean(); w = 2 * np.pi * (jd[k] - t0) / P; D = lambda w: np.column_stack([np.ones_like(w)] + [g(j * w) for j in range(1, H + 1) for g in (np.cos, np.sin)])
    c = np.linalg.lstsq(D(w), m[k], rcond=None)[0]; x = np.linspace(-.5, .5, 4001); v = D(2 * np.pi * x) @ c; return t0 + x[v.argmin()] * P, v.min(), v.max(), (x[v.argmin()] - x[v.argmax()]) % 1
for H in (2, 3):
    L, M = [], []
    for j in np.where(Q)[0]: k = Q.copy(); k[j] = False; p = scan(k, H=H, lo=5, hi=5.8, step=.0002)[0]; L.append(p); M.append(maxi(k, H, p)[0])
    p = scan(Q, H=H, lo=5, hi=5.8, step=.0002)[0]; tm, lo, hi, rise = maxi(Q, H, p); M = (np.array(M) - tm + p / 2) % p - p / 2; jk = lambda L: np.sqrt((len(L) - 1) / len(L) * ((np.array(L) - np.mean(L)) ** 2).sum())
    ph = ((tm - E0) / PL + .5) % 1 - .5
    print(f"H={H}: P {p:.4f} +- {jk(L):.4f} (leave-one-out {min(L):.4f}..{max(L):.4f}); V {lo:.2f}..{hi:.2f}; rise {rise:.2f} of cycle; max JD {tm:.3f} +- {jk(M):.3f}, {ph * PL * 24:+.1f} h from GCVS")
print("cut nights:", *[k for k, q in zip(n, Q) if not q])
