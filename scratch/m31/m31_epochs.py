"""M31 track through astrocam per night, epoch 3 (10-13 model) and epoch 5 (11-15 model), with dark-hours clarity."""
import datetime as dt, numpy as np, csv
ns = {}; exec(open("m31_cover.py").read().split("day = ")[0], ns)
CM, enu = ns["CameraModel"], ns["enu"]
dh = {r["night"]: r for r in csv.DictReader(open("dark-hours.csv"))}
for f in ["astrocam-1007.json", "astrocam-1013.json", "astrocam-1115.json"]:
    m = CM(f); print(f, "axis alt/az", round(np.degrees(np.arcsin(m.b[2]))), round(np.degrees(np.arctan2(m.b[0], m.b[1])) % 360))
def track(m, day):
    out = []
    for s in range(0, 18 * 60, 10):
        t = dt.datetime(day.year, day.month, day.day, 16, tzinfo=dt.timezone.utc) + dt.timedelta(minutes=s); v = enu(t)
        x, y = m.project(v); off = np.degrees(np.arccos(np.clip(v @ m.b, -1, 1)))
        if off < 90 and 0 <= x < 2304 and 0 <= y < 1296 and v[2] > 0.17: out.append((t, x, y, off))
    return out
for f, a, b in [("astrocam-1013.json", "2026-08-20", "2026-10-16"), ("astrocam-1115.json", "2026-10-18", "2026-11-20")]:
    m = CM(f); d = dt.date.fromisoformat(a); print("--", f)
    while d <= dt.date.fromisoformat(b):
        tr = track(m, d); r = dh.get(str(d), {})
        if tr:
            print(d, f"{tr[0][0]:%H%M}-{tr[-1][0]:%H%M}", f"x{tr[0][1]:.0f}>{tr[-1][1]:.0f} y{tr[0][2]:.0f}>{tr[-1][2]:.0f}",
                  f"off{min(t[3] for t in tr):.0f}-{max(t[3] for t in tr):.0f}", "clar", r.get("clarity", "-"), "moon", r.get("moon_alt_max", "-"), r.get("flags", ""))
        else: print(d, "not in field")
        d += dt.timedelta(days=1)
