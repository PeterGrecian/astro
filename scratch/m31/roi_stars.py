"""Local star catalogue around M31 for `derot-sky align --roi-stars` (astro-science #1187): detect stars
in a first-pass stack within R px of M31, unproject them through the stack's camera model at its
reference time, and write their RA/Dec. usage: roi_stars.py STACKDIR CAMMODEL REF_ISO OUT.json [R]"""
import sys, os, json, numpy as np, datetime as dt, warnings; warnings.filterwarnings("ignore")
from astropy.io import fits; from scipy.ndimage import median_filter, maximum_filter
from astropy.coordinates import AltAz, EarthLocation, SkyCoord; from astropy.time import Time; import astropy.units as u
sys.path.insert(0, os.path.expanduser("~/astro")); from astro.skyglow import CameraModel
d, cmf, ref, out = sys.argv[1:5]; R = int(sys.argv[5]) if len(sys.argv) > 5 else 300
CX, CY = 2151, 1098
im = fits.getdata(f"{d}/derot-sky.fits"); im = np.asarray(im.sum(0) if im.ndim == 3 else im, float)
sub = np.nan_to_num(im - median_filter(np.nan_to_num(im), 15)); s = 1.4826 * np.median(np.abs(sub[np.isfinite(im)]))
pk = (sub == maximum_filter(sub, 7)) & (sub > 10 * s); ys, xs = np.where(pk)
H, W = im.shape; ok = (np.hypot(xs - CX, ys - CY) < R) & (xs > 8) & (xs < W - 8) & (ys > 8) & (ys < H - 8) & np.isfinite(im[ys, xs])
ys, xs = ys[ok], xs[ok]; g = np.arange(-3, 4); P = []
for y, x in zip(ys, xs):
    if ((np.abs(ys - y) < 7) & (np.abs(xs - x) < 7)).sum() > 1: continue      # isolated: no neighbour in the 7x7 box
    p = sub[y - 3:y + 4, x - 3:x + 4].clip(0); t = p.sum(); P.append((x + (p.sum(0) * g).sum() / t, y + (p.sum(1) * g).sum() / t))
P = np.array(P); cm = CameraModel(cmf); v = cm.unproject(P[:, 0], P[:, 1])
lat, lon = cm.p["lat"], -0.2923   # derot-sky LON
aa = SkyCoord(az=np.degrees(np.arctan2(v[:, 0], v[:, 1])) * u.deg, alt=np.degrees(np.arcsin(v[:, 2])) * u.deg,
              frame=AltAz(obstime=Time(dt.datetime.fromisoformat(ref)), location=EarthLocation(lat=lat * u.deg, lon=lon * u.deg), pressure=0)).icrs
json.dump([[float(a), float(b)] for a, b in zip(aa.ra.deg, aa.dec.deg)], open(out, "w"))
print(f"{len(P)} stars within {R} px of M31 -> {out} (noise {s:.3f}, lat {lat}, lon {lon})")
