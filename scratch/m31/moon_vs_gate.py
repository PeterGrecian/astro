"""Moon vs the glow-fit gate in M31's window (astro-science #1187): per night, the median glow-fit ratio
(clean_frames' statistic, from ratio_probe), the Moon's altitude, illumination and separation from the
camera axis (epoch 3: alt 59 az 25) at the window middle."""
import os, re, numpy as np, datetime as dt, warnings; warnings.filterwarnings("ignore")
from astropy.time import Time; from astropy.coordinates import get_body, get_sun, EarthLocation, AltAz, SkyCoord
import astropy.units as u
loc = EarthLocation(lat=51.39 * u.deg, lon=-0.30 * u.deg)
log = open(os.path.expanduser("~/tmp/m31/build.log")).read() + open(os.path.expanduser("~/tmp/m31/build2.log")).read()
for line in open("probe.txt"):
    n, med = line.split()[0], float(line.split()[1])
    m = re.search(rf"=== {n} .*\nref (\S+) window (\S+)-(\S+)", log); h, mi = map(int, m.group(1).split(":")[:2])
    t = Time(dt.datetime.fromisoformat(n) + dt.timedelta(hours=h + (24 if h < 12 else 0), minutes=mi + 65))
    fr = AltAz(obstime=t, location=loc); mo = get_body("moon", t, loc).transform_to(fr); su = get_sun(t)
    el = get_body("moon", t, loc).separation(su).deg; illum = (1 - np.cos(np.radians(el))) / 2
    axis = SkyCoord(az=25 * u.deg, alt=59 * u.deg, frame=fr)
    print(f"{n} ratio {med:5.2f}  moon alt {mo.alt.deg:+5.1f} illum {illum:4.2f} sep-from-axis {mo.separation(axis).deg:5.1f}")
