"""Per night (Sep 2026-Jan 2027): minutes M31 sits inside each camera's field during dark (sun < -12),
assuming today's pointing held all season. Uses m31_cover's geometry."""
import sys, numpy as np, datetime as dt
sys.argv = [sys.argv[0]]
import importlib.util
spec = importlib.util.spec_from_file_location('c', 'm31_cover.py'); src = open('m31_cover.py').read().split('day = ')[0]
ns = {}; exec(src, ns)
enu, cams, CM = ns['enu'], ns['cams'], ns['CameraModel']
models = {k: (CM(f), w, h) for k, (f, w, h) in cams.items()}
LAT, LON = ns['LAT'], ns['LON']
def sun_alt(t):
    d = t.timestamp() / 86400 + 2440587.5 - 2451545
    L = np.radians((280.46 + 0.9856474 * d) % 360); g = np.radians((357.528 + 0.9856003 * d) % 360)
    lam = L + np.radians(1.915) * np.sin(g) + np.radians(0.02) * np.sin(2 * g); eps = np.radians(23.439)
    ra = np.arctan2(np.cos(eps) * np.sin(lam), np.cos(lam)); de = np.arcsin(np.sin(eps) * np.sin(lam))
    gmst = np.radians((280.46061837 + 360.98564736629 * d) % 360); H = gmst + np.radians(LON) - ra
    return np.degrees(np.arcsin(np.sin(de) * np.sin(LAT) + np.cos(de) * np.cos(H) * np.cos(LAT)))
d0 = dt.date(2026, 8, 1)
for i in range(0, 184, 7):
    day = d0 + dt.timedelta(days=i); out = []
    for k, (m, w, h) in models.items():
        mins, best, tin = 0, 999, []
        for s in range(0, 24 * 60, 10):
            t = dt.datetime(day.year, day.month, day.day, 12, tzinfo=dt.timezone.utc) + dt.timedelta(minutes=s)
            if sun_alt(t) > -12: continue
            v = enu(t)
            if v[2] < np.sin(np.radians(10)): continue
            off = np.degrees(np.arccos(np.clip(v @ m.b, -1, 1))); x, y = m.project(v)
            best = min(best, off)
            if off < 90 and 0 <= x < w and 0 <= y < h: mins += 10; tin.append(t)
        out.append(f'{k}:{mins:4d}m' + (f' {tin[0]:%H%M}-{tin[-1]:%H%M}' if tin else f' (min {best:.0f}d)'))
    print(day, '  '.join(out))
