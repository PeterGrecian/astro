"""Plate-solve eclipticam frames and report where each camera points (alt/az of the frame centre, roll).
Made 2026-12-29/30 to calibrate hq16mv (stepper-driven HQ16 elevation, commanded 70 deg on 12-29).
Run on muppet (astrometry.net + tycho2 index 10-19 live there).
Usage: solve_pointing.py <cam: hq16|v3w> <frame.fits.fz> [more frames...]
"""
import sys, os, subprocess, tempfile, warnings, datetime as dt, numpy as np
warnings.filterwarnings("ignore")
from astropy.io import fits
from astropy.table import Table
from astropy.wcs import WCS
from astropy.stats import sigma_clipped_stats
from astropy.time import Time
from astropy.coordinates import EarthLocation, AltAz
import astropy.units as u
from photutils.background import Background2D, MedianBackground
from photutils.segmentation import detect_sources, SourceCatalog
from scipy.ndimage import gaussian_filter
from zoneinfo import ZoneInfo

LOC = EarthLocation(lat=51.394801 * u.deg, lon=-0.292259 * u.deg, height=30 * u.m)  # eclipticam/location.json
CAM = {  # black level, binned plate-scale bounds ("/px), central crop half-size in binned px (None = whole frame)
    "hq16": dict(black=256, lo=36, hi=44, crop=None),
    "v3w": dict(black=64, lo=130, hi=190, crop=int(os.environ.get("CROP", 450)) or None),
}


def solve(cam, f):
    c = CAM[cam]
    with fits.open(f) as h:
        hdu = [x for x in h if x.data is not None][0]
        d = hdu.data.astype(np.float32) - c["black"]
        exp = float(hdu.header.get("EXPTIME", 60))
    b = d[0::2, 0::2] + d[0::2, 1::2] + d[1::2, 0::2] + d[1::2, 1::2]
    H, W = b.shape
    x0 = y0 = 0
    if c["crop"]:
        s = c["crop"]; y0, x0 = H // 2 - s, W // 2 - s
        b = b[y0:y0 + 2 * s, x0:x0 + 2 * s]
    h, w = b.shape
    r = b - Background2D(b, (64, 64), filter_size=(3, 3), bkg_estimator=MedianBackground()).background
    sm = gaussian_filter(r, 1.5)
    _, _, sd = sigma_clipped_stats(sm)
    seg = detect_sources(sm, 5 * sd, n_pixels=6)
    n = 0 if seg is None else seg.nlabels
    t0 = int(os.path.basename(f).split(".")[0]) / 1000
    T = dt.datetime.fromtimestamp(t0 - exp / 2, dt.timezone.utc)  # the stem is the END of the exposure
    tag = f"{cam} {T.astimezone(ZoneInfo("Europe/London")).strftime("%H:%M:%S")} src={n}"
    if n < 15:
        return print(tag, "too few sources", flush=True)
    cat = SourceCatalog(r, seg, convolved_data=sm).to_table(["xcentroid", "ycentroid", "segment_flux"])
    cat.sort("segment_flux", reverse=True)
    out = tempfile.mkdtemp(dir=os.path.expanduser("~/tmp"))
    xy = os.path.join(out, "xy.fits")
    Table([np.array(cat["xcentroid"]) + 1, np.array(cat["ycentroid"]) + 1, np.array(cat["segment_flux"])],
          names=("X", "Y", "FLUX")).write(xy, overwrite=True)
    subprocess.run(["solve-field", "--overwrite", "--no-plots", "--dir", out, "--width", str(w), "--height", str(h),
                    "--scale-units", "arcsecperpix", "--scale-low", str(c["lo"]), "--scale-high", str(c["hi"]),
                    "--x-column", "X", "--y-column", "Y", "--sort-column", "FLUX", "--depth", "10-150",
                    "--tweak-order", "2", "--cpulimit", "120", xy], capture_output=True, timeout=200)
    wf = os.path.join(out, "xy.wcs")
    if not os.path.exists(wf):
        return print(tag, "NO SOLVE", flush=True)
    wcs = WCS(fits.getheader(wf))
    # optical axis = centre of the FULL binned frame (crop offset undone)
    cx, cy = W / 2 - x0, H / 2 - y0
    sky = wcs.pixel_to_world([cx, cx], [cy, cy - 50])  # second point 50 px 'up' the image, for roll
    aa = sky.transform_to(AltAz(obstime=Time(T), location=LOC, pressure=0 * u.hPa))
    alt, az = aa.alt.deg, aa.az.deg
    # roll: image 'up' direction relative to local vertical, degrees (0 = image up points to zenith)
    dalt, daz = alt[1] - alt[0], (az[1] - az[0] + 180) % 360 - 180
    roll = np.degrees(np.arctan2(daz * np.cos(np.radians(alt[0])), dalt))
    scale = np.sqrt(abs(np.linalg.det(wcs.pixel_scale_matrix))) * 3600
    print(f"{tag} SOLVED alt={alt[0]:.2f} az={az[0]:.2f} roll={roll:.1f} scale={scale:.1f}\"/px "
          f"radec=({sky[0].ra.deg:.2f},{sky[0].dec.deg:.2f})", flush=True)


cam = sys.argv[1]
for f in sys.argv[2:]:
    try:
        solve(cam, f)
    except Exception as e:
        print(cam, os.path.basename(f), "ERROR", e, flush=True)
