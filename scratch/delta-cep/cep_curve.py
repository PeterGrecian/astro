"""Delta Cephei's nightly V from cep_phot.py output. Two answers per frame, green instrumental magnitudes:
  zeta/eps: mean zero point of zeta Cep (3.39) and eps Cep (4.18) with a colour term;
  ensemble: robust fit  V - m = z + c(B-V) + linear position terms  over the non-variable neighbours.
Delta's own colour (0.78) sits between zeta 1.56 and eps 0.28. usage: cep_curve.py DIR [aperture=5]"""
import sys, csv, glob, numpy as np, datetime as dt
D = sys.argv[1]; AP = f"f{sys.argv[2] if len(sys.argv) > 2 else 5}"; DEL, ZET, EPS = 110991, 109492, 109857
cat = {}
for l in open("hip-cep.tsv"):
    r = l.rstrip("\n").split("\t")
    if len(r) >= 7 and r[0].strip().isdigit() and r[4].strip(): cat[int(r[0])] = (float(r[3]), float(r[4]), r[5].strip() in ("2", "3") and int(r[0]) != DEL or r[6].strip() in ("P", "D"))
rows = []
for f in sorted(glob.glob(f"{D}/2026-*.csv")):
    fr = {}
    for r in csv.DictReader(open(f)): fr.setdefault(r["utc"], []).append(r)
    for t, rs in fr.items():
        s = {int(r["hip"]): r for r in rs if float(r[AP]) > 0}
        if DEL not in s: continue
        m = {h: -2.5 * np.log10(float(r[AP])) for h, r in s.items()}
        use = [h for h in s if h in cat and h != DEL and not cat[h][2] and cat[h][1] < 1.7 and cat[h][0] < 5.1]
        if len(use) < 10: continue
        d = s[DEL]; X = lambda h: [1, cat[h][1] - .78, (float(s[h]["x"]) - float(d["x"])) / 200, (float(s[h]["y"]) - float(d["y"])) / 200] if h != DEL else [1, 0, 0, 0]
        A = np.array([X(h) for h in use]); y = np.array([cat[h][0] - m[h] for h in use]); ok = np.ones(len(use), bool)
        for _ in range(5):
            p = np.linalg.lstsq(A[ok], y[ok], rcond=None)[0]; r = y - A @ p; sg = max(1.4826 * np.median(np.abs(r[ok])), .02); ok = np.abs(r) < 2.5 * sg
        ze = np.mean([cat[h][0] - p[1] * (cat[h][1] - .78) - m[h] for h in (ZET, EPS)]) if ZET in s and EPS in s else np.nan
        rows.append((f[-14:-4], t, m[DEL] + p[0], m[DEL] + ze, sg / np.sqrt(ok.sum()), sg, p[0], p[1], ok.sum(), float(d["alt"]), int(d["raw"]), float(d["y"])))
N = sorted({r[0] for r in rows}); out = open(f"{D}-nightly.csv", "w"); print("night,utc_mean,V_ens,V_ze,scatter,n", file=out)
print("night       UTC mid  n   V(ens) V(z,e) frame-sd  zp   zp-sd  colour  raw")
for n in N:
    a = [r for r in rows if r[0] == n]; z = np.array([r[6] for r in a]); sg = np.array([r[5] for r in a])
    good = (z > np.percentile(z, 90) - .35) & (sg < .15)       # cloud/haze: zero point well below the night's best, or a patchy field
    a = [r for r, g in zip(a, good) if g]
    if len(a) < 5: print(n, f"only {len(a)} clean of {len(z)}"); continue
    V, E = np.array([r[2] for r in a]), np.array([r[3] for r in a]); k = np.abs(V - np.median(V)) < 3 * 1.4826 * np.median(np.abs(V - np.median(V))) + .01
    tm = np.mean([dt.datetime.fromisoformat(r[1]).timestamp() for r in a]); T = dt.datetime.utcfromtimestamp(tm)
    print(n, f"{T:%d %H:%M} {len(a):3d} {np.median(V[k]):7.3f} {np.nanmedian(E):6.3f}  {V[k].std():.3f}  {np.median(z):6.2f} {np.std([r[6] for r in a]):.3f} {np.median([r[7] for r in a]):+.2f}  {max(r[10] for r in a)}")
    print(f"{n},{T.isoformat()[:19]},{np.median(V[k]):.4f},{np.nanmedian(E):.4f},{V[k].std():.4f},{k.sum()}", file=out)
