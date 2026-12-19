"""Where M31 lands in each fixed camera through nights of 2026-12, from the fitted camera models."""
import sys, json, numpy as np, datetime as dt
sys.path.insert(0, '/home/peter/astro')
from astro.skyglow import CameraModel
LAT, LON = np.radians(51.395), -0.292
RA, DEC = np.radians(10.6847), np.radians(41.2687)   # M31 J2000
cams = {'astrocam': ('astrocam-1115.json', 2304, 1296), 'v3w': ('v3w-1216.json', 2304, 1296),
        'hq16': ('hq16-1211.json', 2028, 1520), 'hqfs': ('hqfs-1112.json', 1014, 760)}
def enu(t):
    jd = t.timestamp() / 86400 + 2440587.5
    gmst = np.radians((280.46061837 + 360.98564736629 * (jd - 2451545)) % 360)
    H = gmst + np.radians(LON) - RA
    x = -np.cos(DEC) * np.sin(H)                                      # east
    y = np.sin(DEC) * np.cos(LAT) - np.cos(DEC) * np.cos(H) * np.sin(LAT)   # north
    z = np.sin(DEC) * np.sin(LAT) + np.cos(DEC) * np.cos(H) * np.cos(LAT)   # up
    return np.array([x, y, z])
day = dt.date.fromisoformat(sys.argv[1] if len(sys.argv) > 1 else '2026-12-19')
models = {k: (CameraModel(f), w, h) for k, (f, w, h) in cams.items()}
print(f'night {day}  (UTC; dark ~17:00-06:30)')
for hh in range(16, 31):
    t = dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc) + dt.timedelta(hours=hh)
    v = enu(t); alt = np.degrees(np.arcsin(v[2])); az = np.degrees(np.arctan2(v[0], v[1])) % 360
    row = []
    for k, (m, w, h) in models.items():
        off = np.degrees(np.arccos(np.clip(v @ m.b, -1, 1)))
        x, y = m.project(v)
        inside = off < 90 and 0 <= x < w and 0 <= y < h
        row.append(f'{k}:{"IN (%d,%d)" % (x, y) if inside else "out %3.0fd" % off}')
    print(f'{t:%H}  alt {alt:4.0f} az {az:3.0f}  ' + '  '.join(row))
