"""Plate-solve note figure, step 2: the flattened green crop (ps_crop.py) with every star solve-field
matched to the catalogue circled, the bright ones named, the celestial pole marked and a 5 degree scale
bar measured off the solution itself. usage: ps_figure.py DIR OUT.png [up=2]"""
import sys, warnings, numpy as np
from astropy.io import fits; from astropy.wcs import WCS
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import zoom, gaussian_filter
warnings.simplefilter("ignore")
d, out = sys.argv[1], sys.argv[2]; up = int(sys.argv[3]) if len(sys.argv) > 3 else 2
f = np.asarray(fits.getdata(f"{d}/flat.fits"), float); w = WCS(fits.getheader(f"{d}/flat.wcs")); corr = fits.getdata(f"{d}/flat.corr")
sd = 1.4826 * np.median(np.abs(f - np.median(f)))
s = np.clip(np.arcsinh((f - np.median(f)) / (1.5 * sd)) / np.arcsinh(80), 0, 1)
s = np.clip(gaussian_filter(zoom(s, up, order=3), 0.35 * up), 0, 1)
im = Image.fromarray((s * 255).astype(np.uint8)).convert("RGB"); dr = ImageDraw.Draw(im)
F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13 * up); FB = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15 * up)
P = lambda ra, de: (w.all_world2pix([[ra, de]], 0)[0] + 0.5) * up          # pixel centre convention for drawing
for x, y in zip(corr["field_x"] - 1, corr["field_y"] - 1):                    # .corr is 1-based (FITS)
    X, Y = (x + 0.5) * up, (y + 0.5) * up; r = 7 * up
    dr.ellipse([X - r, Y - r, X + r, Y + r], outline=(0, 122, 255), width=max(1, up))
NAMES = [("Polaris", 37.954, 89.264), ("Yildun", 263.054, 86.586), ("epsilon UMi", 251.493, 82.037), ("zeta UMi", 236.015, 77.795),
         ("eta UMi", 244.376, 75.755), ("Kochab", 222.676, 74.156), ("Pherkad", 230.182, 71.834), ("Errai", 354.837, 77.632)]
H, W = im.size[1], im.size[0]
for n, ra, de in NAMES:
    X, Y = P(ra, de)
    if 20 < X < W - 20 and 20 < Y < H - 20:
        dr.text((X + 11 * up, Y - 9 * up), n, fill=(224, 224, 224), font=F)
X, Y = P(0.0, 90.0); k = 6 * up                                                 # the celestial pole
dr.line([X - k, Y, X + k, Y], fill=(255, 149, 0), width=up); dr.line([X, Y - k, X, Y + k], fill=(255, 149, 0), width=up)
dr.text((X - 30 * up, Y + 8 * up), "pole", fill=(255, 149, 0), font=F)
c = w.all_pix2world([[f.shape[1] / 2, f.shape[0] / 2]], 0)[0]                   # 5 degrees, measured at the crop centre
a, b = np.array(w.all_world2pix([[c[0], c[1] - 2.5]], 0)[0]), np.array(w.all_world2pix([[c[0], c[1] + 2.5]], 0)[0])
L = float(np.hypot(*(b - a))) * up
dr.line([20 * up, H - 22 * up, 20 * up + L, H - 22 * up], fill=(224, 224, 224), width=3 * up)
dr.text((20 * up, H - 44 * up), "5 degrees", fill=(224, 224, 224), font=FB)
im.save(out); print("wrote", out, im.size, len(corr), "matched; 5 deg =", round(L / up), "px")
