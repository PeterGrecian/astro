"""Blind period of Delta Cephei from the nightly table(s) of cep_curve.py. Scans 1.5-15 d with a 2-harmonic Fourier
fit (6 free numbers incl. the period), no prior on 5.37 d; error by refitting with residuals resampled. Then folds and
compares with the GCVS ephemeris (VizieR B/gcvs, read 2026-12-27: max JD 2455479.905 + 5.366208 E, V 3.48-4.37, rise 25%).
usage: cep_period.py COLUMN OUT.png NIGHTLY.csv..."""
import sys, csv, numpy as np, datetime as dt
col, png = sys.argv[1:3]; R = sorted((r for f in sys.argv[3:] for r in csv.DictReader(open(f))), key=lambda r: r["utc_mean"])
R = [r for r in R if np.isfinite(float(r[col]))]
jd = np.array([dt.datetime.fromisoformat(r["utc_mean"] + "+00:00").timestamp() / 86400 + 2440587.5 for r in R]); m = np.array([float(r[col]) for r in R])
t0 = jd[0]; H = 2
def fit(P, y):
    w = 2 * np.pi * (jd - t0) / P; A = np.column_stack([np.ones_like(w)] + [f(k * w) for k in range(1, H + 1) for f in (np.cos, np.sin)])
    c = np.linalg.lstsq(A, y, rcond=None)[0]; return c, y - A @ c
F = np.arange(1 / 15, 1 / 1.5, 0.0004)
def best(y, lo=1.5, hi=15):
    g = [f for f in F if 1 / hi <= f <= 1 / lo]; c = [(fit(1 / f, y)[1] ** 2).sum() for f in g]; f0 = g[int(np.argmin(c))]
    fine = np.linspace(f0 - .0006, f0 + .0006, 121); return 1 / fine[int(np.argmin([(fit(1 / f, y)[1] ** 2).sum() for f in fine]))], np.array(g), np.array(c)
P, g, c = best(m); co, res = fit(P, m); dof = max(len(m) - 2 * H - 2, 1); sd = np.sqrt((res ** 2).sum() / dof)
print(f"{col}: {len(m)} nights over {jd[-1]-jd[0]:.1f} d; best period {P:.3f} d, rms about the curve {sd:.3f} mag")
loc = [i for i in range(1, len(c) - 1) if c[i] < c[i-1] and c[i] < c[i+1]]; loc.sort(key=lambda i: c[i])
print("next-best periods (d: rms):", ", ".join(f"{1/g[i]:.2f}: {np.sqrt(c[i]/dof):.3f}" for i in loc[:5]))
rng = np.random.default_rng(1); bs = []
for _ in range(300): bs.append(best(m - res + rng.choice(res, len(res)) * np.sqrt(len(m) / dof), P * .85, P * 1.15)[0])
print(f"error (residual bootstrap, near this minimum): +-{np.std(bs):.3f} d")
x = np.linspace(0, 1, 2001); w = 2 * np.pi * x; cv = co[0] + sum(co[2*k-1] * np.cos(k * w) + co[2*k] * np.sin(k * w) for k in range(1, H + 1))
E0, PL = 2455479.905, 5.366208; tm = t0 + x[np.argmin(cv)] * P; E = (tm - E0) / PL
print(f"fit: brightest {cv.min():.2f}, faintest {cv.max():.2f}; rise {((x[np.argmin(cv)] - x[np.argmax(cv)]) % 1):.2f} of the cycle; our maximum JD {tm:.2f}, catalogue phase {E % 1:.3f} (0 = agrees)")
for r, j, v, q in zip(R, jd, m, res): print(r["night"], f"phase {((j - tm) / P) % 1:.2f} V {v:.3f} resid {q:+.3f}")
