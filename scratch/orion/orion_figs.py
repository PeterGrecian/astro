"""Orion field-note figures (orion.png, sword.png, sword-deep.png) with angular scale bars.

The drawing is the code that made the published figures (astro-science, session #606, 2026-10-10),
unchanged except for the scale. Scale comes from the eclipticam v3w camera model (equidistant + cubic
lens, fitted 10-07, matches the 10-09 star positions to about 10 binned px): this wide lens squeezes the
sky about 15% more up-down than across in Orion, so each figure carries an L of two bars, one each way,
each the same angle. usage (on muppet):
  orion_figs.py FRAME.fits.fz SWORD-STACK.npz RL-NIGHT.npy RL-DEEP.npy CAMMODEL.json OUTDIR"""
import sys, os, json, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy import ndimage as ndi
from astropy.io import fits
sys.path.insert(0, os.path.expanduser("~/astro"))
from astro.skyglow import CameraModel
frame, stack, rl1, rld, model, out = sys.argv[1:7]; os.makedirs(out, exist_ok=True); out += "/"
cm = CameraModel(json.load(open(model)))

def ang(x0, y0, x1, y1):                      # full-res px -> degrees, through the lens model
    a, b = cm.unproject(np.array(x0 / 2), np.array(y0 / 2)), cm.unproject(np.array(x1 / 2), np.array(y1 / 2))
    return float(np.degrees(np.arccos(np.clip(np.dot(a, b), -1, 1))))

def bar_px(x0, y0, deg, dx, dy):              # length in full-res px of `deg` from (x0, y0) along (dx, dy)
    lo, hi = 1.0, 4000.0
    for _ in range(60):
        m = 0.5 * (lo + hi)
        lo, hi = (m, hi) if ang(x0, y0, x0 + dx * m, y0 + dy * m) < deg else (lo, m)
    return 0.5 * (lo + hi)

def scale_L(ax, x0, y0, deg, fs, lw=2.2, col="#E0E0E0"):
    """An L at (x0, y0) (data = full-res px, y down): `deg` to the right and `deg` up, each measured."""
    lx, ly = bar_px(x0, y0, deg, 1, 0), bar_px(x0, y0, deg, 0, -1)
    ax.plot([x0, x0 + lx], [y0, y0], color=col, lw=lw, solid_capstyle="butt")
    ax.plot([x0, x0], [y0, y0 - ly], color=col, lw=lw, solid_capstyle="butt")
    lab = f"{deg:g}°"
    ax.text(x0 + lx / 2, y0 + 0.02 * ly, lab, color=col, fontsize=fs, ha="center", va="top")
    ax.text(x0 + 0.06 * lx, y0 - ly / 2, lab, color=col, fontsize=fs, ha="left", va="center")
    return lx, ly

d = fits.getdata(frame, 1).astype(np.float32) - 64
s = d[0::2, 0::2] + d[0::2, 1::2] + d[1::2, 0::2] + d[1::2, 1::2]
bg = ndi.median_filter(s[::4, ::4], size=15); bg = np.kron(bg, np.ones((4, 4)))[:s.shape[0], :s.shape[1]]; r = s - bg
c = r[150:700, 300:700]   # full x 600-1400, y 300-1400
img = np.arcsinh(np.clip(c, 0, None) / 3); img /= np.percentile(img, 99.95)
fig, ax = plt.subplots(figsize=(8, 11), facecolor="black"); ax.imshow(np.clip(img, 0, 1), cmap="gray", extent=[600, 1400, 1400, 300], interpolation="nearest")
lab = {"Betelgeuse": (810, 473, "#FF9500"), "Bellatrix": (1189, 618, "#E0E0E0"), "Rigel": (1244, 1215, "#E0E0E0"), "Saiph": (836, 1237, "#E0E0E0"),
       "belt": (1020, 900, "#E0E0E0"), "M42": (1014, 1074, "#007AFF")}
for k, (x, y, col) in lab.items():
    ax.add_patch(plt.Circle((x, y), 28 if k != "belt" else 95, fill=False, color=col, lw=1.2))
    ax.text(x + (34 if k != "belt" else 100), y + 6, k, color=col, fontsize=13)
lx, ly = scale_L(ax, 640, 1370, 5, 13)
print(f"orion.png: 5 deg = {lx:.0f} px across, {ly:.0f} px up; field {ang(600, 850, 1400, 850):.1f} x {ang(1000, 300, 1000, 1400):.1f} deg")
ax.set_xlim(600, 1400); ax.set_ylim(1400, 300)
ax.set_axis_off(); plt.tight_layout(); plt.savefig(out + "orion.png", dpi=110, facecolor="black", bbox_inches="tight"); plt.close(fig)

z = np.load(stack, allow_pickle=True)
L = z["R"] + 2 * z["G"] + z["B"]; h = L.shape[0] // 2; cx, cy = 508, 526; yy, xx = np.mgrid[-h:h, -h:h]
m = np.hypot(xx, yy) > 50
for _ in range(4):
    A = np.column_stack([np.ones(m.sum()), xx[m], yy[m]]); cc, *_ = np.linalg.lstsq(A, L[m], rcond=None)
    Lb = L - (cc[0] + cc[1] * xx + cc[2] * yy); sL = 1.4826 * np.median(np.abs(Lb[m])); m &= np.abs(Lb) < 2.5 * sL
r1, g1, b1 = d[0::2, 0::2], 0.5 * (d[0::2, 1::2] + d[1::2, 0::2]), d[1::2, 1::2]
sl = np.s_[cy - h:cy + h, cx - h:cx + h]; L1 = r1[sl] + 2 * g1[sl] + b1[sl]; L1 = L1 - np.median(L1)
c = np.s_[h - 45:h + 45, h - 35:h + 35]; ext = [2 * (cx - 35), 2 * (cx + 35), 2 * (cy + 45), 2 * (cy - 45)]
def st(x): n = 1.4826 * np.median(np.abs(x - np.median(x))); return np.arcsinh(np.clip(x, 0, None) / (2 * n))
x0, y0 = ext[0] + 8, ext[2] - 8
fig, ax = plt.subplots(1, 3, figsize=(15, 7.5), facecolor="black")
for a, im, t in [(ax[0], st(L1[c]), "one 60 s frame"), (ax[1], st(L[c] - np.median(L)), "114 frames stacked (1.9 h)"), (ax[2], np.arcsinh(np.clip(Lb[c], 0, None) / (2 * sL)), "stacked, sky gradient removed")]:
    a.imshow(im, cmap="turbo", extent=ext, interpolation="nearest"); a.set_title(t, color="#E0E0E0", fontsize=14); a.set_axis_off()
ax[2].annotate("M42", (1030, 1074), (1062, 1060), color="w", fontsize=13, arrowprops=dict(color="w", arrowstyle="->"))
lx, ly = scale_L(ax[0], x0, y0, 1, 13)
print(f"sword panels: 1 deg = {lx:.0f} px across, {ly:.0f} px up; panel {ang(ext[0], 2 * cy, ext[1], 2 * cy):.2f} x {ang(2 * cx, ext[3], 2 * cx, ext[2]):.2f} deg")
plt.tight_layout(); plt.savefig(out + "sword.png", dpi=90, facecolor="black"); plt.close(fig)

a = np.load(rl1); dd = np.load(rld); h = 120
def sig(x): return 1.4826 * np.median(np.abs(x[20:-20, 20:-20] - np.median(x[20:-20, 20:-20])))
c = np.s_[h - 45:h + 45, h - 35:h + 35]
P = [(a[1], sig(a[0]), "one night, deconvolved"), (dd[0], sig(dd[0]), "9 nights, stacked"), (dd[1], sig(dd[0]), "9 nights, deconvolved")]
fig, ax = plt.subplots(1, 3, figsize=(15, 7.5), facecolor="black")
for x, (im, s_, t) in zip(ax, P):
    x.imshow(np.arcsinh(np.clip(im[c], 0, None) / (2 * s_)), cmap="turbo", extent=ext, interpolation="nearest"); x.set_title(t, color="#E0E0E0", fontsize=14); x.set_axis_off()
scale_L(ax[0], x0, y0, 1, 13)
plt.tight_layout(); plt.savefig(out + "sword-deep.png", dpi=90, facecolor="black"); plt.close(fig)
print("wrote", out)
