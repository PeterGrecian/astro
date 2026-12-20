#!/usr/bin/env python3
"""Star-count gate for build-nights.sh (astro-science #1187): from the m31_clear.py survey lines
(10-min bins of >8 sigma star counts from the window start), write <build>/<night>/windows.json
of the bins at or above MIN stars, merged. Usage: m31_windows.py MIN NIGHT... (reads clear-epoch3*.txt)"""
import sys, json, re, os, datetime as dt
mn, nights = int(sys.argv[1]), sys.argv[2:]
best = {}
for f in ("clear-epoch3.txt", "clear-epoch3-early.txt"):
    for line in open(f):
        m = re.match(r"(\d{4}-\d\d-\d\d) (\d\d):(\d\d)\+190m .*stars/10min:(.*)", line)
        if m:
            c = [int(x) for x in m.group(4).split()]
            if len(c) > len(best.get(m.group(1), (0, []))[1]): best[m.group(1)] = ((int(m.group(2)), int(m.group(3))), c)
for n in nights:
    (h, mi), c = best[n]
    t0 = dt.datetime.fromisoformat(n + "T00:00:00+00:00") + dt.timedelta(hours=h, minutes=mi)
    if h < 12: t0 += dt.timedelta(days=1)
    w = []
    for k, v in enumerate(c):
        if v < mn: continue
        a, b = t0 + dt.timedelta(minutes=10 * k), t0 + dt.timedelta(minutes=10 * k + 10)
        if w and w[-1][1] == a: w[-1][1] = b
        else: w.append([a, b])
    out = [[a.isoformat(), b.isoformat()] for a, b in w]
    print(n, sum((b - a).seconds for a, b in w) // 60, "min in", len(w), "windows")
    json.dump(out, open(os.path.expanduser(f"~/tmp/m31/wins/{n}.json"), "w"))
