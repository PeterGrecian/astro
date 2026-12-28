"""Nightly V of Delta Cephei from FLUX averages (cep_phot.py output). Single 15 s subs swing by up to 3x star to star:
a point-like star on a Bayer mosaic loses green light when it lands on red/blue cells. So: per night solve
flux[frame, star] = T[frame] * F[star] by alternating weighted means (no logs, no medians of the target), keep frames with
T within 35% of the night's best, then V + 2.5 log F = z + c(B-V) + linear position over the steady neighbours, giving
Delta's V. Error = bootstrap over frames AND comparison stars. usage: cep_flux.py DIR [aperture=5]"""
import sys, csv, glob, numpy as np, datetime as dt
D = sys.argv[1]; AP = f"f{sys.argv[2] if len(sys.argv) > 2 else 5}"; DEL = 110991; rng = np.random.default_rng(0)
cat = {}
for l in open("hip-cep.tsv"):
    r = l.rstrip("\n").split("\t")
    if len(r) >= 7 and r[0].strip().isdigit() and r[4].strip():
        bad = r[5].strip() in ("2", "3") or r[6].strip() in ("P", "D")
        if int(r[0]) == DEL or (not bad and float(r[4]) < 1.7 and 2.8 < float(r[3]) < 5.1): cat[int(r[0])] = (float(r[3]), float(r[4]))
def solve(M):
    W = np.isfinite(M); X = np.where(W, M, 0.0); F = np.nanmedian(M, 0)
    comp = np.array([h != DEL for h in H])
    for _ in range(30):
        T = (X * F * comp).sum(1) / np.maximum((W * F ** 2 * comp).sum(1), 1e-9); F = (X * T[:, None]).sum(0) / np.maximum((W * T[:, None] ** 2).sum(0), 1e-9)
    return F, T
def tie(F, px, sel):
    j = H.index(DEL); X = np.array([[1, cat[h][1] - .78, (px[i][0] - px[j][0]) / 300, (px[i][1] - px[j][1]) / 300] for i, h in enumerate(H)])
    m = -2.5 * np.log10(np.maximum(F, 1e-6)); y = np.array([cat[h][0] for h in H]) - m; ok = np.isin(np.arange(len(H)), sel) & np.isfinite(y) & (F > 0); ok[j] = False; w = np.ones(len(H))
    for _ in range(8):                                                    # Huber weights against a bad neighbour
        s = np.sqrt(w)[:, None] * X; p = np.linalg.lstsq(s[ok], (np.sqrt(w) * y)[ok], rcond=None)[0]; r = y - X @ p; w = np.minimum(1, .05 / np.maximum(np.abs(r), 1e-6))
    return m[j] + p[0], p, 1.4826 * np.median(np.abs(r[ok]))
out = open(f"{D}-flux.csv", "w"); print("night,utc_mean,V,err,n", file=out); print("night       UTC mid frames stars   V     err   neighbour-rms colour  T best")
for f in sorted(glob.glob(f"{D}/2026-*.csv")):
    n = f[-14:-4]; fr = {}
    for r in csv.DictReader(open(f)):
        if int(r["hip"]) in cat: fr.setdefault(r["utc"], {})[int(r["hip"])] = r
    ts = [t for t in sorted(fr) if DEL in fr[t]]
    if len(ts) < 8: print(n, "only", len(ts), "frames with Delta"); continue
    H = [h for h in cat if sum(h in fr[t] for t in ts) > .6 * len(ts)]
    if DEL not in H or len(H) < 9: print(n, "too few neighbours", len(H)); continue
    M = np.array([[float(fr[t][h][AP]) if h in fr[t] else np.nan for h in H] for t in ts]); F, T = solve(M); g = T > .65 * np.percentile(T, 90)
    zp = 0
    if g.sum() < 8: print(n, "only", g.sum(), "good frames"); continue
    M, tt = M[g], [t for t, k in zip(ts, g) if k]; F, T = solve(M)
    px = [np.nanmean([[float(fr[t][h]["x"]), float(fr[t][h]["y"])] for t in tt if h in fr[t]], 0) for h in H]; al = np.arange(len(H)); j = H.index(DEL)
    V, p, sc = tie(F, px, al); bs = []
    for _ in range(200):
        k = rng.integers(0, len(M), len(M)); c = rng.choice(al[al != j], len(H) - 1); Fb, _t = solve(M[k]); bs.append(tie(Fb, px, np.unique(c))[0])
    tm = np.mean([dt.datetime.fromisoformat(t + "+00:00").timestamp() for t in tt]); iso = dt.datetime.fromtimestamp(tm, dt.timezone.utc).isoformat()[:19]
    lvl = p[0] + 0
    print(n, iso[8:16], f"{len(M):4d}/{len(ts):<4d} {len(H)-1:3d}  {V:.3f}  {np.nanstd(bs):.3f}  {sc:.3f}  {p[1]:+.2f}  zp {lvl:.2f}")
    print(f"{n},{iso},{V:.4f},{np.nanstd(bs):.4f},{len(M)}", file=out)
