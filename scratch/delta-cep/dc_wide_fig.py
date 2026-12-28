"""Delta Cephei wide figure, step 2: the whole flattened astrocam frame (dc_wide_prep.py, solved by
solve-field) with the bright stars named, Delta Cephei and the 3.5 degree field of the note's first
picture outlined, the celestial pole marked and a 10 degree scale bar measured from named stars 5-15 deg from Delta.
The solution is ~10 px out in the top corners, so each named star is snapped to the brightest pixel
within 20 px of where the solution puts it, and the outline is moved by Delta's snap.
usage: dc_wide_fig.py DIR OUT.png"""
import sys, warnings, numpy as np
from astropy.io import fits; from astropy.wcs import WCS
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter
warnings.simplefilter("ignore")
d, out = sys.argv[1], sys.argv[2]
f = np.asarray(fits.getdata(f"{d}/flat.fits"), float); w = WCS(fits.getheader(f"{d}/flat.wcs"))
sd = 1.4826 * np.median(np.abs(f - np.median(f)))
s = np.clip(np.arcsinh(gaussian_filter(f - np.median(f), 0.6) / (1.5 * sd)) / np.arcsinh(60), 0, 1)
im = Image.fromarray((s * 255).astype(np.uint8)).convert("RGB"); dr = ImageDraw.Draw(im)
T = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"; F = ImageFont.truetype(T, 22); FB = ImageFont.truetype(T.replace("Sans", "Sans-Bold"), 26)
P = lambda ra, de: w.all_world2pix([[ra, de]], 0)[0] + 0.5
def S(ra, de):                                                                  # snap to the star itself
    x, y = P(ra, de); xi, yi = int(x), int(y); y0, x0 = max(0, yi - 20), max(0, xi - 20); b = f[y0:yi + 21, x0:xi + 21]
    if b.size == 0: return np.array([x, y])
    dy, dx = np.unravel_index(np.argmax(b), b.shape); return np.array([x0 + dx + 0.5, y0 + dy + 0.5])
W, H = im.size; GREY, BLUE, ORANGE = (224, 224, 224), (0, 122, 255), (255, 149, 0)
STARS = [("Polaris", 37.954, 89.264), ("Errai", 354.837, 77.632), ("Alfirk", 322.165, 70.561), ("Alderamin", 319.645, 62.586),
         ("iota Cep", 342.420, 66.200), ("Zeta", 332.714, 58.201), ("Epsilon", 333.759, 57.045),
         ("Caph", 2.294, 59.150), ("Schedar", 10.127, 56.537), ("Navi", 14.177, 60.717), ("Ruchbah", 21.454, 60.235), ("Segin", 28.599, 63.670),
         ("Kochab", 222.676, 74.156), ("Pherkad", 230.182, 71.834), ("Thuban", 211.097, 64.376), ("Mirfak", 51.081, 49.861), ("Deneb", 310.358, 45.280)]
from astropy.coordinates import SkyCoord
DRA, DDE = 337.293, 58.415                                                     # Delta Cephei
kept = []
for n, ra, de in STARS:
    X, Y = P(ra, de)
    if not (30 < X < W - 30 and 30 < Y < H - 30): continue
    q = S(ra, de); m = float(f[int(q[1]), int(q[0])])
    print(f"  {n:10s} solution ({X:6.0f},{Y:5.0f})  snap {q[0]-X:+5.1f},{q[1]-Y:+5.1f}  peak {m:5.0f}")
    if m < 40 * sd: continue                                                    # nothing bright there: leave it unnamed
    kept.append((n, ra, de, q)); X, Y = q
    if True:
        r = 13; dr.ellipse([X - r, Y - r, X + r, Y + r], outline=BLUE, width=2); dy = {"Zeta": -34, "Epsilon": 8}.get(n, -12); dr.text((X + 16, Y + dy), n, fill=GREY, font=F)
X, Y = S(DRA, DDE); off = np.array([X, Y]) - P(DRA, DDE); r = 13; dr.ellipse([X - r, Y - r, X + r, Y + r], outline=ORANGE, width=3)
dr.text((X + 18, Y + 6), "Delta Cephei", fill=ORANGE, font=FB)
h, c = 1.75, np.cos(np.radians(DDE)); t = np.linspace(-h, h, 40)              # the first picture's 3.5 deg field, north up
edge = [(DRA + u / c, DDE + h) for u in t] + [(DRA + h / c, DDE - v) for v in t] + [(DRA - u / c, DDE - h) for u in t] + [(DRA - h / c, DDE + v) for v in t]
dr.line([tuple(P(*q) + off) for q in edge] + [tuple(P(*edge[0]) + off)], fill=ORANGE, width=2)
X, Y = P(0.0, 90.0); k = 12                                                     # the celestial pole
dr.line([X - k, Y, X + k, Y], fill=ORANGE, width=3); dr.line([X, Y - k, X, Y + k], fill=ORANGE, width=3)
dr.text((X - 22, Y + 14), "pole", fill=ORANGE, font=F)
dq = S(DRA, DDE); D0 = SkyCoord(DRA, DDE, unit="deg")                          # 10 degrees, from named stars 5-15 deg from Delta
k10 = [10 * np.hypot(*(q - dq)) / D0.separation(SkyCoord(ra, de, unit="deg")).deg for _, ra, de, q in kept
       if 5 < D0.separation(SkyCoord(ra, de, unit="deg")).deg < 15]
L = float(np.median(k10)); print("  px per 10 deg from", len(k10), "pairs:", np.round(k10))
dr.line([30, H - 34, 30 + L, H - 34], fill=GREY, width=5); dr.text((30, H - 70), "10 degrees (at Delta)", fill=GREY, font=FB)
im.save(out); print("wrote", out, im.size, "10 deg at Delta =", round(L), "px; Delta snapped by", np.round(off, 1))
