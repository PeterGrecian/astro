"""Crop a derot-sky stack around M31 and render it: asinh stretch, M31/M32/M110/nu And marked,
degree scale bar measured off the camera model at the crop's own position.
usage: m31_crop.py STACKDIR CAMMODEL REF_ISO OUT.png [half-size px]"""
import sys, datetime as dt, numpy as np
from astropy.io import fits
from PIL import Image, ImageDraw
sys.path.insert(0, __import__("os").path.expanduser("~/astro"))
from astro.skyglow import CameraModel
d, cmf, ref, out = sys.argv[1:5]; half = int(sys.argv[5]) if len(sys.argv) > 5 and sys.argv[5].isdigit() else 220
LAT, LON = np.radians(51.395), -0.292
t = dt.datetime.fromisoformat(ref)
def enu(ra, de):
    ra, de = np.radians(ra), np.radians(de)
    jd = t.timestamp() / 86400 + 2440587.5
    H = np.radians((280.46061837 + 360.98564736629 * (jd - 2451545)) % 360) + np.radians(LON) - ra
    return np.array([-np.cos(de) * np.sin(H), np.sin(de) * np.cos(LAT) - np.cos(de) * np.cos(H) * np.sin(LAT),
                     np.sin(de) * np.sin(LAT) + np.cos(de) * np.cos(H) * np.cos(LAT)])
m = CameraModel(cmf)
h = fits.open(f"{d}/derot-sky.fits")
img = np.asarray(h[0].data, float); wt = np.asarray(h[1].data, float) if len(h) > 1 else np.ones_like(img)
if img.ndim == 3: img = img.sum(0)
cx, cy = (float(a) for a in m.project(enu(10.6847, 41.2687)))
# label offset: the camera model is ~0.3 deg off at this edge; centroid nu And's real star near its prediction
from scipy.ndimage import gaussian_filter
nx, ny = (float(a) for a in m.project(enu(12.453, 41.079)))
R = 25; sub = gaussian_filter(np.nan_to_num(img), 1.5)[int(ny) - R:int(ny) + R + 1, int(nx) - R:int(nx) + R + 1]
j, i = np.unravel_index(np.argmax(sub), sub.shape); DX, DY = i - R, j - R
if "--no-shift" in sys.argv: DX = DY = 0
print(f"nu And predicted ({nx:.0f},{ny:.0f}), star at offset ({DX:+d},{DY:+d}) px")
cx, cy = cx + DX, cy + DY
x0, y0 = int(cx) - half, int(cy) - half
x1, y1 = min(x0 + 2 * half, img.shape[1]), min(y0 + 2 * half, img.shape[0]); x0, y0 = max(x0, 0), max(y0, 0)
c = img[y0:y1, x0:x1]; w = wt[y0:y1, x0:x1]; good = w > 0.2 * np.nanmax(w)
c = np.where(good, c, np.nan)
bg = np.nanmedian(c); sd = 1.4826 * np.nanmedian(np.abs(c - bg))
s = np.clip(np.arcsinh((c - bg) / (2 * sd)) / np.arcsinh(60), 0, 1)
s = np.nan_to_num(s, nan=0)
CLEAN = "--clean" in sys.argv          # Field notes: no labels, smooth Gaussian upsampling, scale bar only
NOTE_LABELS = "--note-labels" in sys.argv   # field notes, labelled twin: smooth like --clean, marks drawn, no debug line
CLEAN = CLEAN or NOTE_LABELS
up = int(sys.argv[sys.argv.index("--up") + 1]) if "--up" in sys.argv else 3   # field notes: --up 6 with half 110 is 2x magnification
if CLEAN:
    from scipy.ndimage import zoom, gaussian_filter as gf
    sm = gf(zoom(s, up, order=3), 0.5 * up)     # cubic resample, then a Gaussian of half an input pixel
    im = Image.fromarray((np.clip(sm, 0, 1) * 255).astype(np.uint8)).convert("RGB")
else:
    im = Image.fromarray((s * 255).astype(np.uint8)).resize((s.shape[1] * up, s.shape[0] * up), Image.NEAREST).convert("RGB")
from PIL import ImageFont
try:
    FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", max(11, im.size[1] // 45)) if CLEAN else None
except OSError:
    FONT = None
dr = ImageDraw.Draw(im)
if CLEAN and not NOTE_LABELS: dr = ImageDraw.Draw(Image.new("RGB", im.size))   # draw the marks onto a throwaway canvas
# M31 catalogue ellipse, 190 x 60 arcmin at PA 35 deg, traced on the sky through the camera model
pa, A, B = np.radians(35), 95 / 60, 30 / 60
pts = []
for th in np.linspace(0, 2 * np.pi, 120):
    al, ac = A * np.cos(th), B * np.sin(th)
    dn = al * np.cos(pa) - ac * np.sin(pa); de_ = al * np.sin(pa) + ac * np.cos(pa)
    x, y = (float(a) for a in m.project(enu(10.6847 + de_ / np.cos(np.radians(41.2687)), 41.2687 + dn)))
    pts.append(((x + DX - x0) * up, (y + DY - y0) * up))
dr.line(pts + [pts[0]], fill=(0, 122, 255), width=2)
X, Y = (cx - x0) * up, (cy - y0) * up
if FONT:   # field notes: put the name just outside the ellipse at the end of its short axis, off the glow
    ex, ey = pts[30]; vx, vy = ex - X, ey - Y; n_ = max(np.hypot(vx, vy), 1)
    dr.text((ex + 25 * vx / n_ - FONT.size, ey + 25 * vy / n_ - FONT.size / 2), "M31", fill=(0, 122, 255), font=FONT)
else:
    dr.text((X + 10, Y - 40), "M31", fill=(0, 122, 255))
for name, ra, de in [("M32", 10.674, 40.865), ("M110", 10.092, 41.685), ("nu And", 12.453, 41.079)]:
    x, y = (float(a) for a in m.project(enu(ra, de))); x, y = x + DX, y + DY; X, Y = (x - x0) * up, (y - y0) * up
    r = 14 * (2 if FONT else 1)
    dr.ellipse([X - r, Y - r, X + r, Y + r], outline=(0, 122, 255), width=2 if FONT else 1)
    dr.text((X + r + 4, Y - (14 if FONT else 6)), name, fill=(0, 122, 255), font=FONT)
dr = ImageDraw.Draw(im)
# 1 degree scale bar: pixel distance between M31 and a point 1 deg north of it in Dec
a = np.array(m.project(enu(10.6847, 41.2687))); b = np.array(m.project(enu(10.6847, 42.2687)))
L = float(np.hypot(*(b - a))) * up
H_, W_ = im.size[1], im.size[0]
fs = FONT.size if FONT else 10
dr.line([20, H_ - 25, 20 + L, H_ - 25], fill=(224, 224, 224), width=3 if not FONT else 5)
dr.text((20, H_ - 35 - fs), "1 degree" if CLEAN else f"1 deg ({L / up:.0f} px, {60 / (L / up):.2f} arcmin/px here)",
        fill=(224, 224, 224), font=FONT)   # field notes: just "1 degree" (Peter 12-20)
if not CLEAN: dr.text((10, 8), f"astrocam M31, {d.rstrip('/').split('/')[-1]}, ref {ref[:16]}Z, crop x{x0}-{x1} y{y0}-{y1}, x{up} nearest, labels shifted ({DX:+d},{DY:+d}) px to nu And",
        fill=(142, 142, 147))
im.save(out); print("wrote", out, "M31 at", round(cx), round(cy), "bg", bg, "sd", sd, "deg px", L / up,
                    "M31 peak sigma", float((img[int(cy) - 2:int(cy) + 3, int(cx) - 2:int(cx) + 3].max() - bg) / sd))
