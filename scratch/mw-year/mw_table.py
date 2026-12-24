"""Clear band-hours per month for key stretches of the Milky Way, per camera, from coverage.csv."""
import csv, numpy as np
rows = list(csv.reader(open("coverage.csv"))); hdr, rows = rows[0], rows[1:]; L = np.array([float(h[1:]) for h in hdr[4:]])
SEG = [("Sgr core 355-15", lambda l: (l >= 355) | (l <= 15)), ("Sct/Aql 20-50", lambda l: (l >= 20) & (l <= 50)),
       ("Cyg 65-90", lambda l: (l >= 65) & (l <= 90)), ("Cas 110-130", lambda l: (l >= 110) & (l <= 130)),
       ("Per/Aur 140-175", lambda l: (l >= 140) & (l <= 175)), ("Ori/Mon 195-215", lambda l: (l >= 195) & (l <= 215)),
       ("CMa 225-240", lambda l: (l >= 225) & (l <= 240))]
for cam in ("astrocam", "eclipticam-v3w", "eclipticam-hq16"):
    print(f"== {cam}  (clear band-hours: mean over the stretch's longitudes; nights clear/known)")
    for m in range(6, 13):
        rs = [r for r in rows if r[1] == cam and int(r[0][5:7]) == m]
        cl = [r for r in rs if r[3] and float(r[3]) >= 0.75]; unk = [r for r in rs if not r[3]]
        if not rs: continue
        A = np.array([np.array(r[4:], float) for r in cl]) if cl else np.zeros((1, len(L)))
        U = np.array([np.array(r[4:], float) for r in unk]) if unk else np.zeros((1, len(L)))
        print(f" {m:02d} clear {len(cl):2d}/{len(rs)-len(unk):2d}" + (f" (+{len(unk)} unknown)" if unk else "") + "  " +
              "  ".join(f"{s.split()[0]} {A[:, f(L)].sum(0).mean() / 60:4.1f}" + (f"/{U[:, f(L)].sum(0).mean() / 60:.0f}?" if unk else "") for s, f in SEG))
