"""Plot coverage.csv from mw_coverage.py (astro-science, Milky Way through the year). Per camera, one
panel: nights (rows, June at top) against galactic longitude (l increasing leftwards, centred on l 100 so
the summer core and the winter band both stay whole); colour = band-minutes in frame on clear dark nights
(clarity >= 0.75), grey = in frame on nights with no clarity record. Hatched: never above 10 deg from
London. Bottom: clear hours per longitude, summed over the season, per camera. -> coverage.png"""
import csv, numpy as np, datetime as dt, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt; from matplotlib.colors import LinearSegmentedColormap
BG, CARD, TXT, SEC, DIV = "#000000", "#161616", "#E0E0E0", "#8E8E93", "#2C2C2E"
SER = {"astrocam": "#3987e5", "eclipticam-v3w": "#d95926", "eclipticam-hq16": "#199e70"}
NAME = {"astrocam": "astrocam (north-east, high)", "eclipticam-v3w": "eclipticam v3w (south, wide)", "eclipticam-hq16": "eclipticam hq16 (south, 16 mm)"}
seq = LinearSegmentedColormap.from_list("b", ["#0d1f38", "#1c5cab", "#3987e5", "#86b6ef", "#cde2fb"])
gry = LinearSegmentedColormap.from_list("g", ["#1d1d1f", "#5a5a5e"])
rows = list(csv.reader(open("coverage.csv"))); hdr, rows = rows[0], rows[1:]
L = np.array([float(h[1:]) for h in hdr[4:]]); C = 100.0
X = ((C - L + 180) % 360) - 180                    # screen x: +180 left .. -180 right, l increasing leftwards
order = np.argsort(X); L, X = L[order], X[order]
d0 = dt.date(2026, 6, 9); D = (dt.date(2026, 12, 23) - d0).days + 1
ma = np.load("maxalt.npy"); low = ma[order, 1] < 10
fig = plt.figure(figsize=(15, 17), facecolor=BG)
gs = fig.add_gridspec(4, 1, height_ratios=[1, 1, 1, 0.75], hspace=0.16, left=0.07, right=0.93, top=0.915, bottom=0.05)
tot = {}
for i, cam in enumerate(SER):
    ax = fig.add_subplot(gs[i]); ax.set_facecolor(BG)
    clear = np.full((D, len(L)), np.nan); unk = np.full((D, len(L)), np.nan)
    for r in rows:
        if r[1] != cam: continue
        k = (dt.date.fromisoformat(r[0]) - d0).days; v = np.array(r[4:], float)[order]; v[v == 0] = np.nan
        if r[3] == "": unk[k] = v
        elif float(r[3]) >= 0.75: clear[k] = v
    tot[cam] = np.nansum(clear, 0) / 60
    ext = [X[0] - 1, X[-1] + 1, D, 0]
    ax.imshow(unk, aspect="auto", cmap=gry, vmin=0, vmax=600, extent=ext, interpolation="nearest")
    im = ax.imshow(clear, aspect="auto", cmap=seq, vmin=0, vmax=600, extent=ext, interpolation="nearest")
    for x in X[low]: ax.axvspan(x - 1, x + 1, facecolor="none", edgecolor=DIV, hatch="///", lw=0)
    ax.set_xlim(180, -180)
    mt = [dt.date(2026, m, 1) for m in range(7, 13)]
    ax.set_yticks([(m - d0).days for m in mt]); ax.set_yticklabels([m.strftime("%b") for m in mt], color=SEC)
    ax.set_xticks(np.arange(-180, 181, 30)); ax.set_xticklabels([f"{int((C - x) % 360)}" for x in np.arange(-180, 181, 30)], color=SEC)
    ax.tick_params(colors=SEC, length=3); [s.set_color(DIV) for s in ax.spines.values()]
    ax.set_title(NAME[cam], color=TXT, loc="left", fontsize=13, pad=6)
    if i == 0:
        for l, s in [(5, "Sgr core"), (27, "Sct"), (48, "Aql"), (80, "Cyg"), (115, "Cep/Cas"), (143, "Per"), (168, "Aur"),
                     (184, "Tau"), (206, "Ori/Mon"), (235, "CMa"), (255, "Pup")]:
            ax.text(((C - l + 180) % 360) - 180, -4, s, color=TXT, ha="center", va="bottom", fontsize=10)
cax = fig.add_axes([0.945, 0.43, 0.012, 0.45]); cb = fig.colorbar(im, cax=cax)
cb.set_label("band-minutes in frame per clear night", color=SEC); cb.ax.tick_params(colors=SEC); cb.outline.set_edgecolor(DIV)
ax = fig.add_subplot(gs[3]); ax.set_facecolor(BG)
for cam, c in SER.items():
    ax.plot(X, tot[cam], color=c, lw=2); j = np.argmax(tot[cam])
    if tot[cam][j] > 20: ax.text(X[j], tot[cam][j] + 8, NAME[cam].split(" (")[0], color=TXT, ha="center", fontsize=10)
for x in X[low]: ax.axvspan(x - 1, x + 1, facecolor="none", edgecolor=DIV, hatch="///", lw=0)
ax.set_xlim(180, -180); ax.set_xticks(np.arange(-180, 181, 30)); ax.set_xticklabels([f"{int((C - x) % 360)}" for x in np.arange(-180, 181, 30)], color=SEC)
ax.set_ylim(0, 1.18 * max(t.max() for t in tot.values()))
ax.set_xlabel("galactic longitude l (deg), increasing leftwards; band = |b| <= 10 deg", color=SEC)
ax.set_ylabel("clear hours, season", color=SEC); ax.tick_params(colors=SEC); ax.grid(color=DIV, lw=0.5); [s.set_color(DIV) for s in ax.spines.values()]
ax.legend([plt.Line2D([], [], color=c, lw=2) for c in SER.values()], [NAME[k] for k in SER], facecolor=CARD, edgecolor=DIV, labelcolor=TXT, loc="upper left")
fig.text(0.07, 0.965, "The Milky Way through the year: which part of the band each camera saw, 2026-06-09 to 12-23", color=TXT, fontsize=16)
fig.text(0.07, 0.938, "Clear = the night's dark-hour clarity >= 0.75 (one hour per night, a proxy). Grey: in frame, no clarity record (after 11-22). "
         "\nHatched: never above 10 deg from London. Points below 10 deg altitude not counted (rooftops).", color=SEC, fontsize=10)
fig.savefig("coverage.png", dpi=110, facecolor=BG); print("wrote coverage.png")
for cam in SER:
    t = tot[cam]; on = L[t > 0.5]
    print(cam, f"{t.sum() * 2 / 360:.0f} h-equiv; peak l {L[np.argmax(t)]:.0f} ({t.max():.0f} h); covered l: " + (" ".join(f"{int(a)}" for a in sorted(on)[::10]) if len(on) else "none"))
