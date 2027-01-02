"""Delta Cephei wide figure, step 2: the whole flattened astrocam frame (dc_wide_prep.py, solved by
solve-field) with the bright stars named, Delta Cephei and the 3.5 degree field of the note's first
picture outlined, the celestial pole marked and a 10 degree scale bar measured from named stars 5-15 deg from Delta.
The solution is ~10 px out in the top corners, so each named star is snapped to the brightest pixel
within 20 px of where the solution puts it, and the outline is moved by Delta's snap.
Cassiopeia's W is joined up and named. Labels are 44/52 px so they still read when the page shows the picture at half size
or less (Peter 2027-01-02); LAB places each one clear of its neighbours. Also the zenith, and the tree and roof (the foreground mask dc_wide_stack.py writes), are named.
usage: dc_wide_fig.py DIR OUT.png   (DIR: flat.fits, flat.wcs, src; fgmask.npy if stacked)"""
import sys, os, warnings, numpy as np
from astropy.time import Time; import astropy.units as u
from scipy.ndimage import label, center_of_mass
from astropy.io import fits; from astropy.wcs import WCS
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter
warnings.simplefilter("ignore")
d, out = sys.argv[1], sys.argv[2]
f = np.asarray(fits.getdata(f"{d}/flat.fits"), float); w = WCS(fits.getheader(f"{d}/flat.wcs"))
sd = 1.4826 * np.median(np.abs(f - np.median(f)))
NREF = 0.74                                                                     # one frame's sky noise: a stack shows the same stars on a quieter sky
s = np.clip(np.arcsinh(gaussian_filter(f - np.median(f), 0.6) / (1.5 * max(sd, NREF))) / np.arcsinh(60), 0, 1)
im = Image.fromarray((s * 255).astype(np.uint8)).convert("RGB"); dr = ImageDraw.Draw(im)
T = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"; F = ImageFont.truetype(T, 44); FB = ImageFont.truetype(T.replace("Sans", "Sans-Bold"), 52)
P = lambda ra, de: w.all_world2pix([[ra, de]], 0)[0] + 0.5
def S(ra, de):                                                                  # snap to the star itself
    x, y = P(ra, de); xi, yi = int(x), int(y); y0, x0 = max(0, yi - 20), max(0, xi - 20); b = f[y0:yi + 21, x0:xi + 21]
    if b.size == 0: return np.array([x, y])
    dy, dx = np.unravel_index(np.argmax(b), b.shape); return np.array([x0 + dx + 0.5, y0 + dy + 0.5])
W, H = im.size; GREY, BLUE, ORANGE, GREEN, PALE = (224, 224, 224), (0, 122, 255), (255, 149, 0), (52, 199, 89), (120, 200, 255)
STARS = [("Polaris", 37.954, 89.264), ("Errai", 354.837, 77.632), ("Alfirk", 322.165, 70.561), ("Alderamin", 319.645, 62.586),
         ("iota Cep", 342.420, 66.200), ("Zeta", 332.714, 58.201), ("Epsilon", 333.759, 57.045),
         ("Caph", 2.294, 59.150), ("Schedar", 10.127, 56.537), ("Navi", 14.177, 60.717), ("Ruchbah", 21.454, 60.235), ("Segin", 28.599, 63.670),
         ("Kochab", 222.676, 74.156), ("Pherkad", 230.182, 71.834), ("Thuban", 211.097, 64.376), ("Mirfak", 51.081, 49.861), ("Deneb", 310.358, 45.280)]
from astropy.coordinates import SkyCoord
DRA, DDE = 337.293, 58.415                                                     # Delta Cephei
kept = []
LAB = {"Polaris": (20, -14, "lm"), "iota Cep": (-20, -12, "rm"), "Zeta": (-6, -64, "mb"), "Epsilon": (64, -6, "lm"),   # label offset from the star, PIL anchor
       "Navi": (-14, -20, "rb"), "Ruchbah": (0, 22, "mt"), "Segin": (-20, 0, "rm")}
for n, ra, de in STARS:
    X, Y = P(ra, de)
    if not (30 < X < W - 30 and 30 < Y < H - 30): continue
    q = S(ra, de); m = float(f[int(q[1]), int(q[0])])
    print(f"  {n:10s} solution ({X:6.0f},{Y:5.0f})  snap {q[0]-X:+5.1f},{q[1]-Y:+5.1f}  peak {m:5.0f}")
    if m < 40 * sd: continue                                                    # nothing bright there: leave it unnamed
    kept.append((n, ra, de, q)); X, Y = q
    if True:
        r = 13; dr.ellipse([X - r, Y - r, X + r, Y + r], outline=BLUE, width=2); dx, dy, an = LAB.get(n, (20, 0, "lm")); dr.text((X + dx, Y + dy), n, fill=GREY, font=F, anchor=an)
pos = {n: q for n, _, _, q in kept}; CAS = ["Caph", "Schedar", "Navi", "Ruchbah", "Segin"]   # Cassiopeia's W, stopping short of each star's ring
for a, b in zip(CAS, CAS[1:]):
    if a in pos and b in pos:
        v = (pos[b] - pos[a]) / np.hypot(*(pos[b] - pos[a])); dr.line([tuple(pos[a] + 16 * v), tuple(pos[b] - 16 * v)], fill=PALE, width=4)
if "Schedar" in pos: dr.text(tuple(pos["Schedar"] + [-30, 62]), "Cassiopeia", fill=PALE, font=FB, anchor="lt")
X, Y = S(DRA, DDE); off = np.array([X, Y]) - P(DRA, DDE); r = 13; dr.ellipse([X - r, Y - r, X + r, Y + r], outline=ORANGE, width=3)
dr.text((X + 6, Y + 44), "Delta Cephei", fill=ORANGE, font=FB, anchor="lt"); print("  Delta at", np.round([X, Y]))
# the first picture's true frame, carried over by the three stars themselves: where cep_crops.py found them in its 840 px panel (6 August), and here.
# (Its nominal centre is RA 335.0 Dec 57.9, but the stars sit ~30 px off their nominal places there, so the sky coordinates alone are not exact.)
A = np.array([[135.3, 264.9, 1], [711.3, 308.6, 1], [583.1, 587.6, 1]]); Bx = np.array([[X, Y], S(332.714, 58.201), S(333.759, 57.045)])
frame = np.array([[0, 0, 1], [840, 0, 1], [840, 840, 1], [0, 840, 1]]) @ np.linalg.solve(A, Bx)
print("  box corners", np.round(frame).astype(int).tolist(), "sides", np.round(np.hypot(*(np.roll(frame, -1, 0) - frame).T)))
dr.line([tuple(q) for q in frame] + [tuple(frame[0]), tuple(frame[1])], fill=ORANGE, width=2)
X, Y = P(0.0, 90.0); k = 12                                                     # the celestial pole
dr.line([X - k, Y, X + k, Y], fill=ORANGE, width=3); dr.line([X, Y - k, X, Y + k], fill=ORANGE, width=3)
dr.text((X - 22, Y + 30), "pole", fill=ORANGE, font=F)
dq = S(DRA, DDE); D0 = SkyCoord(DRA, DDE, unit="deg")                          # 10 degrees, from named stars 5-15 deg from Delta
k10 = [10 * np.hypot(*(q - dq)) / D0.separation(SkyCoord(ra, de, unit="deg")).deg for _, ra, de, q in kept
       if 5 < D0.separation(SkyCoord(ra, de, unit="deg")).deg < 15]
L = float(np.median(k10)); print("  px per 10 deg from", len(k10), "pairs:", np.round(k10))
dr.line([30, H - 34, 30 + L, H - 34], fill=GREY, width=5); dr.text((30, H - 104), "approx 10°", fill=GREY, font=FB)
t = Time(int(os.path.basename(open(f"{d}/src").read().strip()).split(".")[0]) / 1000, format="unix")
LAT, LON = 51.395, -0.303                                                       # Surbiton
X, Y = P(t.sidereal_time("apparent", longitude=LON * u.deg).deg, LAT); k = 12   # the zenith
if 0 < X < W and 0 < Y < H:
    dr.line([X - k, Y - k, X + k, Y + k], fill=GREEN, width=3); dr.line([X - k, Y + k, X + k, Y - k], fill=GREEN, width=3)
    dr.text((X + 16, Y - 12), "zenith", fill=GREEN, font=F); print("  zenith at", np.round([X, Y]))
else:                                                                           # off the picture: an arrow at the edge, pointing at it
    c = np.array([W / 2, H / 2]); v = np.array([X, Y]) - c; tt = min((W / 2 - 60) / max(abs(v[0]), 1e-9), (H / 2 - 60) / max(abs(v[1]), 1e-9))
    e = c + v * tt; u_ = v / np.hypot(*v); tail = e - 90 * u_; dr.line([tuple(tail), tuple(e)], fill=GREEN, width=4)
    nrm = np.array([-u_[1], u_[0]]); dr.polygon([tuple(e + 18 * u_), tuple(e - 4 * u_ + 12 * nrm), tuple(e - 4 * u_ - 12 * nrm)], fill=GREEN)
    sep = np.degrees(np.arccos(np.clip(np.dot(*[np.array([np.cos(np.radians(b)) * np.cos(np.radians(a)), np.cos(np.radians(b)) * np.sin(np.radians(a)), np.sin(np.radians(b))]) for a, b in (w.all_pix2world([[W / 2, H / 2]], 0)[0], (t.sidereal_time("apparent", longitude=LON * u.deg).deg, LAT))]), -1, 1)))
    dr.text(tuple(e + [30, 24]), "to the zenith", fill=GREEN, font=F, anchor="lm")
    print("  zenith off the picture at", np.round([X, Y]), "arrow at", np.round(e), "zenith", round(float(sep), 1), "deg from centre")
if os.path.exists(f"{d}/fgmask.npy"):                                           # the foreground: tree on the left, roof at the top right
    lab, nl = label(np.load(f"{d}/fgmask.npy") > 0.5)
    for i in range(1, nl + 1):
        if (lab == i).sum() < 2000: continue
        cy, cx = center_of_mass(lab == i); name = "tree" if cx < W / 2 else "roof"
        tx = min(max(cx - 40, 10), W - 20 - dr.textlength(name, font=FB)); ty = 10 if name == "tree" else min(max(cy - 12, 10), H - 40)   # tree: at the top, above it (Peter)
        dr.text((tx, ty), name, fill=GREEN, font=FB); print("  ", name, "at", round(cx), round(cy))
im.save(out); print("wrote", out, im.size, "10 deg at Delta =", round(L), "px; Delta snapped by", np.round(off, 1))
