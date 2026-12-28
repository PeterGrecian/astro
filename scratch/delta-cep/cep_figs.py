"""Field-note charts. fold.png: every night folded on our own period, two cycles. nights.png: the same nights in date order.
Filled = used in the fit, hollow grey = cut on its own noise (cep_robust.py rule), curve = 3-harmonic fit.
usage: cep_figs.py OUTDIR FLUX.csv... -- LISTING.txt..."""
import sys, csv, numpy as np, datetime as dt, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.dates as md
out = sys.argv[1]; i = sys.argv.index("--"); R = {r["night"]: r for f in sys.argv[2:i] for r in csv.DictReader(open(f))}; sc = {}
for f in sys.argv[i + 1:]:
    for l in open(f):
        w = l.split()
        if len(w) > 7 and w[0] in R and "/" in w[2]: sc[w[0]] = float(w[6])
n = sorted(R); m = np.array([float(R[k]["V"]) for k in n]); e = np.array([float(R[k]["err"]) for k in n]); Q = (e < .08) & (np.array([sc.get(k, 9) for k in n]) < .15)
jd = np.array([dt.datetime.fromisoformat(R[k]["utc_mean"] + "+00:00").timestamp() / 86400 + 2440587.5 for k in n]); t0 = jd[Q].mean()
D = lambda t, P: np.column_stack([np.ones_like(t)] + [g(2 * np.pi * j * (t - t0) / P) for j in (1, 2, 3) for g in (np.cos, np.sin)])
Ps = np.arange(5.3, 5.43, .0001); P = Ps[np.argmin([((m[Q] - D(jd[Q], p) @ np.linalg.lstsq(D(jd[Q], p), m[Q], rcond=None)[0]) ** 2).sum() for p in Ps])]
c = np.linalg.lstsq(D(jd[Q], P), m[Q], rcond=None)[0]; x = np.linspace(t0, t0 + P, 5001); tm = x[(D(x, P) @ c).argmin()]; print("P", round(P, 4), "nights", Q.sum(), "of", len(Q))
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 15, "text.color": "#E0E0E0", "axes.labelcolor": "#8E8E93", "xtick.color": "#8E8E93", "ytick.color": "#8E8E93"})
def ax_(w, h):
    f, a = plt.subplots(figsize=(w, h), dpi=130, facecolor="#000000"); a.set_facecolor("#000000"); a.grid(axis="y", color="#2C2C2E", lw=1); a.set_axisbelow(True); a.tick_params(length=0)
    [s.set_visible(False) for s in a.spines.values()]; a.set_ylim(4.25, 3.15); a.set_yticks([3.2, 3.4, 3.6, 3.8, 4.0, 4.2]); a.set_ylabel("Magnitude (brighter is up)"); return f, a
def pts(a, X, k):
    a.errorbar(X[k & Q], m[k & Q], e[k & Q], fmt="o", ms=8.5, color="#3987e5", mec="#000000", mew=1.2, ecolor="#3987e5", elinewidth=1.3, zorder=3)
    a.plot(X[k & ~Q], m[k & ~Q], "o", ms=8, mfc="none", mec="#8E8E93", mew=1.5, zorder=2)
f, a = ax_(11, 6.6); ph = (jd - tm) % P
for s in (-P, 0, P): X = ph + s; pts(a, X, (X > -.8) & (X < 2 * P - .4))
g = np.linspace(-.8, 2 * P - .4, 1500); a.plot(g, D(g + tm, P) @ c, color="#C3C2B7", lw=2, zorder=1); a.set_xlim(-.8, 2 * P - .4); a.set_xticks(range(0, 11)); a.set_xlabel("Days since brightest, every cycle laid over the last; the pattern is drawn twice")
a.annotate("", (P, 3.22), (0, 3.22), arrowprops=dict(arrowstyle="<->", color="#E0E0E0", lw=1.5)); a.text(P / 2, 3.205, "5.365 days", ha="center", va="bottom", fontsize=18)
a.plot([], [], "o", ms=8.5, color="#3987e5", label=f"One night, used ({Q.sum()})"); a.plot([], [], "o", ms=8, mfc="none", mec="#8E8E93", mew=1.5, label=f"Too noisy, left out ({(~Q).sum()})")
a.legend(loc="upper center", bbox_to_anchor=(.5, 1.12), ncol=2, frameon=False); f.tight_layout(); f.savefig(f"{out}/fold.png", facecolor="#000000"); a.legend_.remove()
f, a = ax_(13, 5.2); T = np.array([md.date2num(dt.datetime.fromisoformat(R[k]["utc_mean"])) for k in n]); g = np.linspace(jd.min() - .7, jd.max() + .7, 6000)
a.plot(g - jd[0] + T[0], D(g, P) @ c, color="#C3C2B7", lw=1.3, alpha=.7, zorder=1); pts(a, T, np.ones(len(T), bool)); a.xaxis.set_major_locator(md.DayLocator(bymonthday=(1, 11, 21))); a.xaxis.set_major_formatter(md.DateFormatter("%-d %b")); a.set_xlim(T.min() - 1, T.max() + 1)
f.tight_layout(); f.savefig(f"{out}/nights.png", facecolor="#000000")
