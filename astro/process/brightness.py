"""Per-frame brightness series for a night: CSV + log2 plot.

CSV columns match bin/scan-brightness so existing tooling can read it:
    epoch_ms, iso_utc, filename, mean, median, p95, max, bright_pixels

Plot conventions (GLOBAL.md / astro CLAUDE.md): x-axis in Europe/London,
y log base 2 so each gridline is one stop.
"""
import csv
import json
from datetime import date, datetime, time, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

import math

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter, FormatStrFormatter, MultipleLocator, NullLocator
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

LONDON = ZoneInfo("Europe/London")

HEADER = ["epoch_ms", "iso_utc", "filename",
          "mean", "median", "p95", "max", "bright_pixels", "exptime",
          "box_temp_c", "box_rh_pct", "senstemp_c", "cover"]

BRIGHT_PIXEL_THRESHOLD = 500

# --- raw bit-alignment -------------------------------------------------
# The Pi 5 ISP hands back 10-bit sensor raw left-shifted by 6 bits into a
# 16-bit container, so a frame reads either LSB-aligned (black ~64-76 ADU)
# or MSB-aligned (black ~4100-4900 = 64x). Which one you get has varied
# over the archive: of eclipticam-v3w's 76 nights, 9 are MSB-aligned
# (2026-06-09..13, 06-22, 08-17..19) and 67 are LSB — scattered, NOT a
# clean "before date X" boundary, so a date table would be wrong. Detect
# it from the data instead, the same self-describing trick
# bin/all-time-brightness uses for capture mode.
#
# Verified 2026-08-25: dividing each MSB night's series by 64 lands it
# squarely inside the LSB population (06-12 min 4574.4 -> 71.5; 08-17
# 4696.0 -> 73.4; 08-18 6249.1 -> 97.6, a night independently known to be
# 100% cloud) against an LSB range of 71.8-76. Left unnormalised these
# nights plot ~7.5 stops high and read as a sky 180x brighter than it was.
MSB_ALIGN_FACTOR = 64.0
MSB_ALIGN_MIN_ADU = 1000.0


# --- daylight rejection ------------------------------------------------
# Multi-night charts have to drop DAY captures: on cameras that run round
# the clock those land in the same noon-to-noon CSV, read saturated, and
# draw as a flat line across the top of the chart.
#
# The test is the SUN, not the clock. Until 2026-09-21 both cross-night
# charts hardcoded "local hour >= 21 or < 5", which is only ever right for
# one week of the year: by late September capture already starts at 20:12
# BST and runs to 06:10, so an hour of real twilight was discarded at each
# end BEFORE the axis was computed — and since the axis is derived from
# the data actually drawn, the chart lost the dusk fall and the dawn rise
# together. That is the bathtub: the per-night chart showed both walls and
# the combined chart showed only the flat bottom (Peter, 2026-09-21). It
# would have gone on worsening every week as the nights draw in, and in
# midwinter, with capture starting near 17:00, the filter would have
# thrown away half the night.
#
# Sun altitude is season-proof and is already how capture itself decides
# to start and stop (astro.state), so the chart and the capture gate now
# answer to the same physics. The default threshold matches state.py's
# civil-twilight day line; a camera's own `state.sun_altitude_day_deg`
# wins where it is set (astrocam: -8).
DEFAULT_DAY_ALT_DEG = -6.0


def daylight_keep_mask(times_local, cfg=None, day_alt_deg=None):
    """Boolean mask over `times_local`: True to KEEP the frame.

    Keeps everything captured with the sun at or below the camera's
    daytime altitude — all of night and both twilights, no daylight.
    Returns (mask, rule) where `rule` names which test was applied, so
    the caller can say so in its output.

    Falls back to the old clock window when the camera has no location
    or ephem is unavailable — the chart still draws, and says why.
    """
    times_local = list(times_local)
    loc = getattr(cfg, "location", None) if cfg is not None else None
    if day_alt_deg is None:
        state = (cfg.get("state") or {}) if cfg is not None else {}
        day_alt_deg = float(state.get("sun_altitude_day_deg")
                            or DEFAULT_DAY_ALT_DEG)
    if loc:
        try:
            from astro.state import sun_altitude_deg
            lat, lon = float(loc["lat_deg"]), float(loc["lon_deg"])
            # The sun moves ~0.25 deg a minute, far slower than the frame
            # cadence, so one altitude per minute is plenty and turns
            # thousands of ephem calls into hundreds.
            cache = {}
            mask = []
            for t in times_local:
                utc = t.astimezone(timezone.utc)
                key = utc.replace(second=0, microsecond=0)
                alt = cache.get(key)
                if alt is None:
                    alt = cache[key] = sun_altitude_deg(lat, lon, key)
                mask.append(alt <= day_alt_deg)
            return (np.array(mask, dtype=bool),
                    f"sun <= {day_alt_deg:g} deg")
        except (ImportError, KeyError, TypeError, ValueError) as exc:
            print(f"  daylight filter: sun altitude unavailable ({exc}); "
                  f"falling back to the 21:00-05:00 clock window")
    return (np.array([t.hour >= 21 or t.hour < 5 for t in times_local],
                     dtype=bool),
            "21:00-05:00 clock window (no location/ephem)")


def sky_mag_for(cfg, night: str | None):
    """The camera.json sky_mag zero point in force on `night`, or None.

    sky_mag is a list, oldest first, because a zero point changes when the
    throughput does (astrocam's glass window). Before the first from_night
    the chart has no mag axis rather than a wrong one."""
    found = None
    for zp in (cfg.get("sky_mag") or []) if cfg is not None else []:
        if night is None or night >= zp.get("from_night", ""):
            found = zp
    return found


def zero_point_scale(zp, zp_axis):
    """Factor putting a night's signal on the axis night's sky_mag zero point.

    The chart has one mag axis, the latest night's. A night taken with another
    throughput (hq16's lens was stopped down 2026-12-29..2027-01-01) would read
    wrong against it, so its curve moves to where the same sky would have sat.
    1.0 when either night is uncalibrated or both share a zero point."""
    if not zp or not zp_axis or zp == zp_axis:
        return 1.0
    k, k_ax = float(zp["mag_per_stop"]), float(zp_axis["mag_per_stop"])
    if abs(k - k_ax) > 1e-6:
        return 1.0      # not a plain shift in stops
    return 2.0 ** (float(zp_axis["at_stops"]) - float(zp["at_stops"])
                   + (float(zp_axis["mag"]) - float(zp["mag"])) / k)


def mag_gridlines(ax, m0, s0, k, step=0.5, **grid_kw):
    """Rule the horizontal grid at round mag/arcsec^2, where the right-hand
    axis puts its ticks, not at whole bits (Peter, 2026-12-28). m0, s0, k are
    the same zero point the secondary axis uses: m = m0 - k * (log2(y) - s0).

    The lines ride on the bits axis's minor ticks (no marks, no labels), so
    they follow any later set_ylim; the left axis keeps its bit labels."""
    from matplotlib.ticker import FixedLocator, NullFormatter
    mags = np.arange(8.0, 26.0 + 1e-9, step)
    ax.yaxis.set_minor_locator(FixedLocator(np.power(2.0, s0 + (m0 - mags) / k)))
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.tick_params(axis="y", which="minor", length=0)
    ax.grid(False, axis="y", which="major")
    ax.grid(True, axis="y", which="minor", **grid_kw)


def chart_zero(cfg) -> tuple[float | None, str]:
    """The ADU the brightness charts subtract before taking log2, and its
    axis label. Returns (value, label).

    The sensor's `black_level` where camera.json has one on the same
    per-frame LSB basis as the data, else the old `pedestal`. Stops are
    log2(mean - zero), so the zero has to be the real electronic zero:
    astrocam's pedestal of 50 sits 14 ADU below its measured black level
    of 64 and read ~0.84 stop high at the darkest (81.7 ADU: log2(31.7)
    vs log2(17.7)). Changed 2026-09-25 at mywebsite-keeper's request, on
    astro-science's measurement; `pedestal` stays in camera.json as the
    chart floor it was documented as, and is no longer subtracted here.

    Falls back to `pedestal` where black_level is on a DIFFERENT basis:
    eclipticam-v1's pedestal 10180 is a 10-coadd MSB container value
    while its black_level 15.9 is per frame, and starcam/xoverpi carry a
    per-frame black_level with no pedestal over co-added data. Those keep
    exactly what they drew before.
    """
    ped = cfg.get("pedestal")
    bl = cfg.get("black_level")
    if (ped is not None and bl is not None
            and float(ped) < MSB_ALIGN_MIN_ADU):
        return float(bl), "black level"
    return (float(ped) if ped is not None else None), "pedestal"


def raw_bits(cfg):
    """Raw bit depth from camera.json's bayer string (SRGGB12 -> 12), or None."""
    import re
    m = re.search(r"(\d+)$", str((cfg or {}).get("bayer") or ""))
    return int(m.group(1)) if m else None


def lsb_align(vals, pedestal=None, bits=None):
    """Normalise a night's mean-ADU series to LSB alignment.

    Returns (values, was_msb). Decided on the series MINIMUM, not the
    mean: the darkest frame is the closest thing to the sensor floor and
    is the least sensitive to how bright the night actually was. The two
    populations are three orders of magnitude apart, so the 1000 ADU cut
    is nowhere near either of them.

    `pedestal` (the camera's own black-level reference) DISARMS the test
    when it sits at or above the cut. The heuristic reads "a floor above
    1000 ADU means 10-bit raw left-shifted into a 16-bit container", which
    is a Pi-sensor fact, not a universal one: the Canon EOS 2000D writes
    14-bit raw with a black level of 2048, so every canon night looked
    MSB-aligned, got divided by 64 down to ~42 ADU, and fell BELOW its own
    pedestal — the whole archive collapsed onto the 0.5-count floor and
    drew as a dead flat line at -1.00 stops. Found 2026-09-21; canon
    retired on 2026-08-16, so nothing had republished its charts since the
    alignment rework of 08-25 and the last good render was still in S3.
    For every Pi camera the pedestal is ~50-105, far below the cut, so
    this guard changes nothing about which nights get normalised there.

    The same goes for a 12-bit sensor (`bits`, from camera.json's bayer):
    its LSB-aligned values run to 4095, and a bright night's floor passes
    1000 ADU. HQ16 2026-11-04 (floor ~1180) was divided by 64, fell below
    black level, and pinned D4/Dx at the -1 stop floor on every later chart
    (found 2026-11-13). The x64 is a 10-bit fact; never apply it to >=12 bit.
    """
    vals = np.asarray(vals, dtype=float)
    if bits is not None and bits >= 12:
        return vals, False
    if pedestal is not None and float(pedestal) >= MSB_ALIGN_MIN_ADU:
        return vals, False
    if vals.size == 0 or float(vals.min()) <= MSB_ALIGN_MIN_ADU:
        return vals, False
    return vals / MSB_ALIGN_FACTOR, True


def measure(arr, t_utc: datetime, path: Path, exptime: float | None = None,
            box_temp_c: float | None = None,
            box_rh_pct: float | None = None,
            senstemp_c: float | None = None,
            cover: str | None = None):
    """One CSV row for a frame already in memory.

    exptime (s, from the frame's EXPTIME) is the exposure time.
    box_temp_c, box_rh_pct, senstemp_c, cover: environmental and hardware
    sidecars when available (DHT22 enclosure temp/RH, IMX708 sensor temp,
    and SG90 transparent cover open/closed state). Readers index positionally
    up to mean/median only, so appending is safe.
    """
    row = [int(t_utc.timestamp() * 1000), t_utc.isoformat(), str(path),
           f"{float(arr.mean()):.3f}", f"{float(np.median(arr)):.1f}",
           f"{float(np.percentile(arr, 95)):.1f}", int(arr.max()),
           int((arr >= BRIGHT_PIXEL_THRESHOLD).sum()),
           "" if exptime is None else f"{float(exptime):g}"]
    row.extend([
        "" if box_temp_c is None else f"{float(box_temp_c):.1f}",
        "" if box_rh_pct is None else f"{float(box_rh_pct):.1f}",
        "" if senstemp_c is None else f"{float(senstemp_c):.1f}",
        "" if cover is None else str(cover),
    ])
    return row


def write_csv(rows, csv_path: Path):
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        w.writerows(rows)


# Frames exposed for less than this fraction of the night's median exposure
# are not sky-brightness samples: xoverpi (FirstScope) takes ~150 0.1 s frames
# a night among its 3 s sky frames (~257 ADU, i.e. black), and read on the
# night's exposure they are deep false dips in every chart and drag the
# per-bin-minimum D4/Dx baselines to ~0 (astro-deliverables, 2026-12-13).
SHORT_EXPOSURE_FRAC = 0.5


def _exp_or_nan(v):
    try:
        return float(v) if v not in (None, "") else float("nan")
    except (TypeError, ValueError):
        return float("nan")


def sky_exposure_keep(exptimes):
    """Keep-mask over a night's frames: False for a frame exposed under
    SHORT_EXPOSURE_FRAC x the night's median exposure. A frame with no
    exptime is kept (older CSVs have none)."""
    ex = np.array([_exp_or_nan(v) for v in exptimes], dtype=float)
    ok = np.isfinite(ex) & (ex > 0)
    if not ok.any():
        return [True] * len(ex)
    med = float(np.median(ex[ok]))
    return [not (o and e < SHORT_EXPOSURE_FRAC * med) for o, e in zip(ok, ex)]


def read_csv(csv_path: Path):
    """Return list of (utc_datetime, mean) from a brightness CSV, leaving out
    short-exposure frames (sky_exposure_keep)."""
    out, exps = [], []
    with open(csv_path, newline="") as f:
        for row in csv.DictReader(f):
            try:
                t = datetime.fromisoformat(row["iso_utc"])
                if t.tzinfo is None:
                    t = t.replace(tzinfo=timezone.utc)
                out.append((t, float(row["mean"])))
                exps.append(row.get("exptime"))
            except (KeyError, ValueError):
                continue
    out = [r for r, k in zip(out, sky_exposure_keep(exps)) if k]
    out.sort()
    return out


NOT_SKY = "NOT-SKY"


def not_sky(night_dir):
    """The NOT-SKY marker's text when a night dir holds one, else None.
    NOT-SKY means the frames are not of the sky (astrocam indoors drying out,
    2026-12-03..08): no publish, no verdicts, no rankings, no all-time charts.
    Written by astro-storage; the automatic cloud cull's indoor guard too."""
    f = Path(night_dir) / NOT_SKY
    if not f.exists():
        return None
    try:
        return f.read_text().strip() or NOT_SKY
    except OSError:
        return NOT_SKY


def excluded_spells(night_dir):
    """Spells listed in a night's excluded-frames.json, such as a light left on:
    [(first_utc, last_utc, reason)]. Empty when the night has no list."""
    ns = not_sky(night_dir)
    if ns:
        return [(datetime.min.replace(tzinfo=timezone.utc),
                 datetime.max.replace(tzinfo=timezone.utc), ns)]
    f = Path(night_dir) / "excluded-frames.json"
    if not f.exists():
        return []
    out = []
    for r in json.loads(f.read_text())["ranges"]:
        lo = datetime.fromisoformat(r["first_utc"].replace("Z", "+00:00"))
        hi = datetime.fromisoformat(r["last_utc"].replace("Z", "+00:00")) + timedelta(seconds=1)
        out.append((lo, hi, r.get("reason", "")))
    return out


def dark_stops(stops, pedestal, cfg):
    """A night's anchor brightness on the CHART basis: log2(mean - chart_zero).

    nightly-cam's anchor `stops` (and the verdict tuned on it) is
    log2(mean - pedestal), so mean = pedestal + 2**stops; the charts and the
    site's SKY_MAG subtract chart_zero (the black level where camera.json has
    one), so they read darker: astrocam 12-11 stops 5.22 -> dark_stops 4.54.
    Exact inversion, so old summaries backfill without a rerun
    (astro-deliverables #1162). None when stops is None."""
    if stops is None or pedestal is None:
        return None
    zero = chart_zero(cfg)[0]
    if zero is None:
        return None
    import math
    mean = float(pedestal) + 2.0 ** float(stops)
    return round(math.log2(max(mean - zero, 0.5)), 2)


DARK_MEDIAN_SUN_DEG = -12.0     # nautical dark
DARK_MEDIAN_MIN_MINUTES = 30    # under this much qualifying sky: null


def _location_of(cfg):
    loc = getattr(cfg, "location", None)
    if isinstance(loc, dict) and "lat_deg" in loc:
        return loc
    root = Path(__file__).resolve().parents[2]
    for name in (cfg.name, cfg.name.split("-")[0]):
        f = root / name / "location.json"
        if f.exists():
            return json.loads(f.read_text())
    return None


def dark_median_stops(cfg, csv_path, ref_exptime=None):
    """A night's typical dark-sky brightness on the CHART basis: log2 of the
    median over frames with the Sun at or below -12 deg, cover open, outside
    excluded spells, at the night's own exposure (sky_exposure_keep), of
    (mean - chart_zero) scaled to the reference exposure (camera.json
    sky_clear_ref_exptime, else the night's median exposure; the basis
    dark_stops uses). Unlike the darkest 10 minutes (dark_stops), a cloudy
    night with one gap reads bright here (astro-deliverables #1162, Peter).
    None for a NOT-SKY night or under DARK_MEDIAN_MIN_MINUTES of such sky."""
    path = Path(csv_path)
    if not_sky(path.parent):
        return None
    zero = chart_zero(cfg)[0]
    loc = _location_of(cfg)
    if zero is None or loc is None:
        return None
    try:
        with open(path, newline="") as fh:
            raw = list(csv.DictReader(fh))
    except OSError:
        return None
    raw = [r for r, k in zip(raw, sky_exposure_keep([r.get("exptime") for r in raw])) if k]
    spells = excluded_spells(path.parent)
    night_exp = night_exptime(path)
    ref = float(ref_exptime or cfg.get("sky_clear_ref_exptime") or night_exp or 0) or None
    ts, means, exps = [], [], []
    for r in raw:
        if r.get("cover") in ("closed", "moving"):
            continue
        try:
            t = datetime.fromisoformat(r["iso_utc"])
            v = float(r["mean"])
        except (KeyError, TypeError, ValueError):
            continue
        if t.tzinfo is None:
            t = t.replace(tzinfo=timezone.utc)
        if in_spells(t, spells):
            continue
        ts.append(t)
        means.append(v)
        e = _exp_or_nan(r.get("exptime"))
        exps.append(e if np.isfinite(e) and e > 0 else (night_exp or np.nan))
    if not ts:
        return None
    means, _ = lsb_align(np.array(means, dtype=float), cfg.get("pedestal"), raw_bits(cfg))
    # Sun altitude on a 5-minute grid, interpolated: one ephem call per frame
    # is too slow for xoverpi's ~15k frames a night.
    from astro.state import sun_altitude_deg
    t0, t1 = min(ts), max(ts)
    grid = [t0 + timedelta(minutes=5 * i)
            for i in range(int((t1 - t0).total_seconds() // 300) + 2)]
    gx = np.array([g.timestamp() for g in grid])
    gy = np.array([sun_altitude_deg(loc["lat_deg"], loc["lon_deg"], g) for g in grid])
    tx = np.array([t.timestamp() for t in ts])
    dark = np.interp(tx, gx, gy) <= DARK_MEDIAN_SUN_DEG
    if not dark.any():
        return None
    minutes = len({int(x // 60) for x in tx[dark]})
    if minutes < DARK_MEDIAN_MIN_MINUTES:
        return None
    ex = np.array(exps, dtype=float)[dark]
    k = (ref / ex) if ref else np.ones_like(ex)
    sig = (np.asarray(means, dtype=float)[dark] - zero) * np.where(np.isfinite(k), k, 1.0)
    import math
    return round(math.log2(max(float(np.median(sig)), 0.5)), 2)


CHUNK_S = 1800                  # 30-min chunks, UTC epoch // 1800
DARK_CHUNK_MAG = 16.5           # mag/arcsec2: a chunk darker than this is useful sky


_HEADERLESS = ["epoch_ms", "mean", "exposure_us", "gain", "per_s"]


def sky_rows(csv_path):
    """A brightness.csv in any of its historical layouts, as dicts with
    t (UTC datetime), mean (float), exptime (s, NaN when unknown), cover.
    Layouts: the full one (iso_utc, ..., exptime, ..., cover), older ones
    without exptime/cover, the per_s one (epoch_ms, mean, exposure_us, gain,
    per_s) and that one with no header row (two eclipticam nights)."""
    out = []
    try:
        with open(csv_path, newline="") as fh:
            first = fh.readline()
            fh.seek(0)
            rd = csv.DictReader(fh, fieldnames=_HEADERLESS) if first[:1].isdigit() \
                else csv.DictReader(fh)
            for r in rd:
                try:
                    if r.get("iso_utc"):
                        t = datetime.fromisoformat(r["iso_utc"])
                        if t.tzinfo is None:
                            t = t.replace(tzinfo=timezone.utc)
                    else:
                        t = datetime.fromtimestamp(int(float(r["epoch_ms"])) / 1000, timezone.utc)
                    m = float(r["mean"])
                except (KeyError, TypeError, ValueError):
                    continue
                e = _exp_or_nan(r.get("exptime"))
                if not np.isfinite(e) and r.get("exposure_us"):
                    e = _exp_or_nan(r["exposure_us"]) / 1e6
                out.append({"t": t, "mean": m, "exptime": e, "cover": r.get("cover") or "open"})
    except OSError:
        return []
    return out


def chunk_mags(cfg, csv_path, night):
    """{chunk: median per-frame sky_mag or None} for one night, chunk = UTC
    epoch seconds // CHUNK_S. Per frame: stops = log2((mean - chart_zero) x
    ref / exptime) on the sky_mag basis (ref = sky_clear_ref_exptime, else
    the frame's own exposure), mag = mag - mag_per_stop x (stops - at_stops)
    from sky_mag_for(cfg, night). Frames with the cover not open, in an
    excluded spell, off the night's exposure (sky_exposure_keep) or at/below
    the zero are left out; a chunk with frames but none usable maps to None.
    Returns None when there is no sky_mag, no CSV, or the night is NOT-SKY.

    The ONE chunk verdict: the week-page tile sizes (index.json chunks /
    dark_chunks, astro-deliverables idea 569) and astro-storage's chunk cull
    (keep a chunk whose median >= DARK_CHUNK_MAG) both read it."""
    path = Path(csv_path)
    zp = sky_mag_for(cfg, night)
    zero = chart_zero(cfg)[0]
    if zp is None or zero is None or not_sky(path.parent):
        return None
    rows = sky_rows(path)
    if not rows:
        return None
    keep = sky_exposure_keep([r["exptime"] for r in rows])
    spells = excluded_spells(path.parent)
    ref = cfg.get("sky_clear_ref_exptime")
    # exposure unknown (old CSVs): the frame header, else the ref exposure
    # (astro-storage's rule: astrocam 59.9 s before 2026-10-09 = its ref)
    fallback = night_exptime(path) if not any(np.isfinite(r["exptime"]) for r in rows) else None
    fallback = fallback or (float(ref) if ref else None)
    m0, s0, k = float(zp["mag"]), float(zp["at_stops"]), float(zp.get("mag_per_stop", 0.753))
    import math
    mags: dict = {}
    for r, kp in zip(rows, keep):
        c = int(r["t"].timestamp()) // CHUNK_S
        lst = mags.setdefault(c, [])
        if not kp or r["cover"] not in ("open", "") or in_spells(r["t"], spells):
            continue
        e = r["exptime"] if np.isfinite(r["exptime"]) and r["exptime"] > 0 else fallback
        if not e or r["mean"] - zero <= 0:
            continue
        stops = math.log2((r["mean"] - zero) * (float(ref) / e if ref else 1.0))
        lst.append(m0 - k * (stops - s0))
    return {c: (round(float(np.median(v)), 2) if v else None) for c, v in sorted(mags.items())}


def dark_chunks(night_dir, cfg, night=None, thr=DARK_CHUNK_MAG):
    """(dark, total, [(chunk, median_mag|None, is_dark)]) for a night dir, or
    (None, None, []) when it has no sky_mag / CSV or is NOT-SKY. The entry
    point astro-storage's chunk cull imports (keep a chunk when is_dark, and
    keep everything when this returns None)."""
    nd = Path(night_dir)
    night = night or nd.name
    csv_p = nd / "brightness.csv"
    if not csv_p.exists():
        alts = sorted(nd.glob("*brightness.csv"))
        csv_p = alts[0] if alts else csv_p
    cm = chunk_mags(cfg, csv_p, night)
    if cm is None:
        return None, None, []
    v = [(c, m, m is not None and m >= thr) for c, m in cm.items()]
    return sum(1 for _, _, d in v if d), len(v), v


def chunk_counts(cfg, csv_path, night, thr=DARK_CHUNK_MAG):
    """(dark_chunks, chunks) from chunk_mags, or (None, None)."""
    cm = chunk_mags(cfg, csv_path, night)
    if cm is None:
        return None, None
    return sum(1 for v in cm.values() if v is not None and v >= thr), len(cm)


def whole_night_exclusion(night_dir, first_utc=None, last_utc=None, n_frames=None):
    """The reason when a night's excluded-frames.json discounts the WHOLE night
    (a range covering the first..last frame, or as many frames as the night
    has, or a note that says "Whole night"), else None. Read by
    build-calendar-index (index.json nights[].excluded) and astro-sitrep."""
    ns = not_sky(night_dir)
    if ns:
        return ns
    f = Path(night_dir) / "excluded-frames.json"
    try:
        d = json.loads(f.read_text())
    except (OSError, ValueError):
        return None

    def ts(x):
        try:
            return datetime.fromisoformat(str(x).replace("Z", "+00:00"))
        except ValueError:
            return None
    first, last = ts(first_utc) if first_utc else None, ts(last_utc) if last_utc else None
    whole_note = str(d.get("note", "")).lower().startswith("whole night")
    for r in d.get("ranges", []):
        lo, hi = ts(r.get("first_utc")), ts(r.get("last_utc"))
        covers = bool(first and last and lo and hi
                      and lo <= first + timedelta(seconds=1) and hi >= last - timedelta(seconds=1))
        if covers or (n_frames and (r.get("n_frames") or 0) >= n_frames) \
                or (whole_note and len(d.get("ranges", [])) == 1):
            return r.get("reason") or "excluded"
    return None


def in_spells(t, spells):
    return any(lo <= t <= hi for lo, hi, _ in spells)


BASELINE_BIN_MIN = 15
BASELINE_MIN_FRAMES = 3     # a bin of one or two frames is noise, not a sky level
BASELINE_RECENT_DAYS = 28


def night_exptime(csv_path):
    """EXPTIME of a night's frames: the CSV's exptime column (nightly-cam
    writes it from 2026-10-09), else the header of the first frame the CSV
    names (older nights). None if neither is readable."""
    try:
        with open(csv_path, newline="") as f:
            rows = list(csv.DictReader(f))
        first = rows[0]
        ex = [_exp_or_nan(r.get("exptime")) for r in rows]
        ex = [e for e in ex if np.isfinite(e) and e > 0]
        if ex:   # the median, not the first frame: a night can mix exposures
            return float(np.median(ex))
        from astropy.io import fits
        return float(fits.getheader(first["filename"], 1)["EXPTIME"])
    except Exception:
        return None


@lru_cache(maxsize=None)
def _night_bins(csv_path: str, mtime: float, pedestal: float, msb_pedestal, bits=None):
    """One night as {minutes since London midnight, 15-minute bin: median
    signal per second}. Cached because replotting an archive asks for every
    earlier night once per chart."""
    path = Path(csv_path)
    exptime = night_exptime(path)
    if not exptime:
        return {}
    spells = excluded_spells(path.parent)
    times, means = [], []
    with open(path, newline="") as fh:
        rows_ = list(csv.DictReader(fh))
    keep = sky_exposure_keep([r.get("exptime") for r in rows_])
    if True:
        for r in (r for r, k in zip(rows_, keep) if k):
            if r.get("cover") in ("closed", "moving"):
                continue
            try:
                t = datetime.fromisoformat(r["iso_utc"])
                v = float(r["mean"])
            except (KeyError, TypeError, ValueError):
                continue
            if t.tzinfo is None:
                t = t.replace(tzinfo=timezone.utc)
            if not in_spells(t, spells):
                times.append(t.astimezone(LONDON))
                means.append(v)
    if not means:
        return {}
    # Some nights are stored MSB-aligned; without this they sit 6 stops high.
    aligned, _ = lsb_align(means, msb_pedestal, bits)
    bins = {}
    for t, v in zip(times, aligned):
        k = (t.hour * 60 + t.minute) // BASELINE_BIN_MIN * BASELINE_BIN_MIN
        bins.setdefault(k, []).append((float(v) - pedestal) / exptime)
    return {k: float(np.median(vs)) for k, vs in bins.items()
            if len(vs) >= BASELINE_MIN_FRAMES}


def brightness_baselines(cfg, pedestal, night: str):
    """The two baselines a camera's brightness charts draw, each in signal per
    second by 15-minute bin of London clock time, as of `night`:

      "ever":   the lowest of every night's bin medians since camera.json's
                brightness_baseline_since, because another sensor or gain is
                not comparable;
      "recent": the same over the 28 days up to `night`, about one moon, so
                some of them are moonless whatever the phase tonight.

    Nights after `night` never count: a chart says the same thing whenever it
    is replotted. Listed spells and closed-cover frames are left out. Returns
    {"ever": (bins, n_nights, since), "recent": (bins, n_nights, since)}, or
    {} when the camera sets no start date or has no usable night."""
    since = cfg.get("brightness_baseline_since") if cfg is not None else None
    if not since or pedestal is None:
        return {}
    recent_since = (date.fromisoformat(night)
                    - timedelta(days=BASELINE_RECENT_DAYS - 1)).isoformat()
    ever, recent, n_ever, n_recent = {}, {}, 0, 0
    msb_pedestal = cfg.get("pedestal")
    zp_night = sky_mag_for(cfg, night) if chart_zero(cfg)[1] == "black level" else None
    for n, path in find_night_csvs(cfg):
        if n < since or n > night:
            continue
        bins = _night_bins(str(path), path.stat().st_mtime, float(pedestal), msb_pedestal, raw_bits(cfg))
        if not bins:
            continue
        # On `night`'s throughput, or a stopped-down lens counts as a dark sky.
        z = zero_point_scale(sky_mag_for(cfg, n), zp_night)
        if z != 1.0:
            bins = {k: v * z for k, v in bins.items()}
        n_ever += 1
        for k, v in bins.items():
            ever[k] = min(ever.get(k, v), v)
        if n >= recent_since:
            n_recent += 1
            for k, v in bins.items():
                recent[k] = min(recent.get(k, v), v)
    if not ever:
        return {}
    return {"ever": (ever, n_ever, since),
            "recent": (recent, n_recent, max(recent_since, since))}


def brightness_night_exptime(cfg, night: str):
    """night_exptime for `night` of this camera, or None."""
    if cfg is None:
        return None
    for n, path in find_night_csvs(cfg):
        if n == night:
            return night_exptime(path)
    return None


BASELINE_STYLES = {
    # Same grey family so they read as references, not as nights. Recent goes
    # under and wider, so where they coincide both still show.
    "recent": dict(color="#8E8E93", linewidth=2.2, zorder=5),
    "ever": dict(color="#3A3A3C", linewidth=1.1, zorder=6),
}


# The key carries only the short names; what they mean, and how many nights
# each rests on, goes in the notes under the chart (Peter, 2026-11-02).
BASELINE_KEYS = {"recent": "D4", "ever": "Dx"}


def baseline_label(key, curve):
    return BASELINE_KEYS[key]


def baseline_note(key, curve):
    if key == "ever":
        return f"Dx: darkest ever at this time of night ({curve[1]} nights since {curve[2]})"
    return f"D4: darkest of the last 4 weeks at this time of night ({curve[1]} nights)"


def notes_below(fig, lines, fontsize=8):
    """Set `lines` as plain text under everything already on `fig` (tick labels,
    axis label), left-aligned. The chart is saved with bbox_inches="tight", or
    its tight bbox is grown to take them, so they are not clipped."""
    lines = [l for l in lines if l]
    if not lines:
        return
    fig.canvas.draw()
    bb = fig.get_tightbbox(fig.canvas.get_renderer())    # inches
    w, h = fig.get_size_inches()
    fig.text(bb.x0 / w, (bb.y0 - 0.08) / h, "\n".join(lines), fontsize=fontsize,
             color="#3A3A3C", ha="left", va="top", linespacing=1.5)


def draw_baselines(ax, curves, to_x, exptime, lo=None, hi=None):
    """Step-draw brightness_baselines() on `ax`, on an exposure basis of
    `exptime` seconds. `to_x(minutes)` places a bin on the chart's time axis;
    a bin outside lo..hi is not drawn and a bin no night covered breaks the
    line. Returns legend handles for what was drawn, each with a `.note`
    (baseline_note) for the text under the chart."""
    handles = []
    for key in ("recent", "ever"):
        if key not in curves:
            continue
        pts = sorted((to_x(k), max(per_s * exptime, 0.5))
                     for k, per_s in curves[key][0].items())
        width = timedelta(minutes=BASELINE_BIN_MIN)
        pts = [p for p in pts if (lo is None or p[0] + width >= lo) and (hi is None or p[0] <= hi)]
        if not pts:
            continue
        xs, ys = [], []
        for i, (x, y) in enumerate(pts):
            xs.append(x)
            ys.append(y)
            if i + 1 == len(pts) or pts[i + 1][0] - x > width:
                xs += [x + width, x + width]    # close this step, then a gap
                ys += [y, float("nan")]
        ax.step(xs, ys, where="post", **BASELINE_STYLES[key])
        style = BASELINE_STYLES[key]
        h = Line2D([0], [0], color=style["color"], linewidth=style["linewidth"],
                   label=baseline_label(key, curves[key]))
        h.note = baseline_note(key, curves[key])
        handles.append(h)
    return handles


def plot_night(rows, night: str, camera: str, out_path: Path,
               pedestal: float | None = None,
               stacked_window_utc: tuple[str, str] | None = None,
               zero_label: str = "pedestal",
               cfg=None):
    """Scatter of log2(mean - pedestal) vs local time for one night's
    rows (as produced by measure() or read from brightness.csv).

    When temperature/humidity data are present (box_temp_c, box_rh_pct),
    renders a 2-panel chart: sky brightness on top, enclosure environment
    on the bottom, sharing a single Europe/London time axis.

    When camera.json carries sky_mag calibration and zero_label is 'black level',
    adds a secondary right-hand y-axis in mag/arcsec².

    When cover status is present (or a cover-log is discoverable), highlights
    closed-cover intervals (transparent cover during rain) in both panels and
    differentiates open vs closed frames in the scatter plot.
    """
    def _val(r, idx, key):
        if isinstance(r, dict):
            v = r.get(key)
        elif len(r) > idx:
            v = r[idx]
        else:
            v = None
        return v if v not in (None, "") else None

    # short-exposure frames are not sky samples (sky_exposure_keep)
    rows = list(rows)
    rows = [r for r, k in zip(rows, sky_exposure_keep(
        [_val(r, 8, "exptime") for r in rows])) if k]
    times = []
    means = []
    covers = []
    cover_seen = False  # a camera with no lens cover leaves the column empty
    box_temps = []
    box_rhs = []
    sens_temps = []
    exptimes = []
    spells = excluded_spells(out_path.parent)
    spell_peak = [None] * len(spells)
    for r in rows:
        iso = _val(r, 1, "iso_utc")
        if not iso:
            continue
        try:
            t = datetime.fromisoformat(iso).astimezone(LONDON)
        except (ValueError, TypeError):
            continue
        m = _val(r, 3, "mean")
        if m is None:
            continue
        hit = next((i for i, sp in enumerate(spells) if sp[0] <= t <= sp[1]), None)
        if hit is not None:      # meaningless as sky: drawn below as a torn-off spell
            spell_peak[hit] = max(spell_peak[hit] or 0.0, float(m))
            continue
        times.append(t)
        means.append(float(m))
        cov = _val(r, 12, "cover")
        if cov:
            cover_seen = True
        covers.append(cov if cov else "open")
        bt = _val(r, 9, "box_temp_c")
        box_temps.append(float(bt) if bt is not None else np.nan)
        rh = _val(r, 10, "box_rh_pct")
        box_rhs.append(float(rh) if rh is not None else np.nan)
        st = _val(r, 11, "senstemp_c")
        sens_temps.append(float(st) if st is not None else np.nan)
        ex = _val(r, 8, "exptime")
        try:
            exptimes.append(float(ex) if ex is not None else np.nan)
        except ValueError:
            exptimes.append(np.nan)

    if not times:
        return

    vals = np.array(means)
    vals, _was_msb = lsb_align(vals, pedestal, raw_bits(cfg))
    if pedestal is None:
        pedestal = float(np.percentile(vals, 1))
    pedestal = float(pedestal)
    signal = np.maximum(vals - pedestal, 0.5)

    has_temp = any(not np.isnan(v) for v in box_temps)
    has_rh = any(not np.isnan(v) for v in box_rhs)
    has_env = has_temp or has_rh

    # Try loading CameraConfig if not passed
    if cfg is None:
        try:
            from astro.config import CameraConfig
            cfg = CameraConfig.load(camera)
        except Exception:
            cfg = None

    # Cover status: find physical move intervals (from cover-log.csv or per-frame cover)
    closed_intervals = []
    cover_log_candidates = [
        out_path.parent / "cover-log.csv",
        Path(f"/var/lib/{camera}/cover-log.csv"),
    ]
    for cl_path in cover_log_candidates:
        if cl_path.exists():
            try:
                cur_start = None
                with open(cl_path, newline="") as f:
                    for cl_row in csv.DictReader(f):
                        if cl_row.get("event") != "move":
                            continue
                        t_u = datetime.fromisoformat(cl_row["utc"].replace("Z", "+00:00"))
                        t_l = t_u.astimezone(LONDON)
                        pos = cl_row.get("position")
                        if pos == "closed" and cur_start is None:
                            cur_start = t_l
                        elif pos == "open" and cur_start is not None:
                            closed_intervals.append((cur_start, t_l))
                            cur_start = None
                break
            except Exception:
                pass

    if not closed_intervals and any(c in ("closed", "moving") for c in covers):
        cur_start = None
        for t, c in zip(times, covers):
            if c in ("closed", "moving") and cur_start is None:
                cur_start = t
            elif c not in ("closed", "moving") and cur_start is not None:
                closed_intervals.append((cur_start, t))
                cur_start = None
        if cur_start is not None and times:
            closed_intervals.append((cur_start, times[-1]))

    # Setup figure
    if has_env:
        fig, (ax_sky, ax_env) = plt.subplots(
            2, 1, figsize=(10, 5.8), sharex=True,
            gridspec_kw={"height_ratios": [2.3, 1.1], "hspace": 0.08}
        )
    else:
        fig, ax_sky = plt.subplots(figsize=(10, 4.5))
        ax_env = None

    # No cover on this camera (e.g. xoverpi): no open/closed legend or caption,
    # which read as meaningless there (Peter via astro-science, 2026-12-13).
    has_cover = cover_seen or bool(closed_intervals)
    open_mask = np.array([c == "open" for c in covers])
    closed_mask = np.array([c == "closed" for c in covers])
    moving_mask = np.array([c == "moving" for c in covers])

    # Closed-cover frames see the sky through the transparent cover: lift
    # them onto the open-sky scale so the curve and mag axis stay continuous.
    cover_t = cfg.get("cover_closed_transmission") if cfg is not None else None
    if cover_t and np.any(closed_mask):
        signal[closed_mask] = signal[closed_mask] / float(cover_t)

    if np.any(open_mask):
        ax_sky.scatter(np.array(times)[open_mask], signal[open_mask],
                       s=4, linewidths=0, color="#007AFF",
                       label="open" if has_cover else "frames", zorder=3)
    if np.any(closed_mask):
        ax_sky.scatter(np.array(times)[closed_mask], signal[closed_mask],
                       s=5, linewidths=0, color="#FF9500", label=(f"cover closed (\u00f7{float(cover_t):g})" if cover_t
                              else "cover closed"), zorder=4)
    if np.any(moving_mask):
        ax_sky.scatter(np.array(times)[moving_mask], signal[moving_mask],
                       s=6, linewidths=0, color="#FF3B30", label="cover moving", zorder=5)

    ax_sky.set_yscale("log", base=2)
    ax_sky.yaxis.set_major_formatter(FuncFormatter(
        lambda y, _pos: f"{math.log2(y):.0f}" if y > 0 else ""))
    ax_sky.set_ylabel("sky brightness, bits (stops)")
    title_suffix = ", and the box it was seen from" if has_env else ""
    ax_sky.set_title(f"{camera} — night {night} — how dark the sky was{title_suffix}")
    ax_sky.grid(True, alpha=0.25, linestyle=":")

    # Secondary right Y-axis for mag/arcsec²
    sm = sky_mag_for(cfg, night)
    if sm and zero_label == "black level":
        try:
            m0 = float(sm["mag"])
            s0 = float(sm["at_stops"])
            k = float(sm["mag_per_stop"])
            # at_stops is on the sky_clear_ref_exptime basis (59.9 s); the
            # scatter is per frame, so shift by the sub length (15 s subs
            # sit 2 stops lower and would read 1.5 mag too dark).
            ref = cfg.get("sky_clear_ref_exptime")
            ex = np.array(exptimes)
            ex = ex[np.isfinite(ex) & (ex > 0)]
            if ref and ex.size:
                s0 = s0 - math.log2(float(ref) / float(np.median(ex)))
            sec = ax_sky.secondary_yaxis(
                "right",
                functions=(lambda y: m0 - k * (np.log2(np.clip(y, 1e-9, None)) - s0),
                           lambda m: np.power(2.0, s0 + (m0 - np.asarray(m)) / k)))
            sec.yaxis.set_major_locator(MultipleLocator(0.5))
            sec.yaxis.set_minor_locator(NullLocator())
            sec.yaxis.set_major_formatter(FormatStrFormatter("%.1f"))
            sec.set_ylabel(f"mag/arcsec\u00b2 ({sm.get('band', '')})")
            mag_gridlines(ax_sky, m0, s0, k, alpha=0.25, linestyle=":")
        except Exception:
            pass

    # Shading for closed cover intervals
    for s_start, s_end in closed_intervals:
        ax_sky.axvspan(s_start, s_end, color="#FF9500", alpha=0.12, zorder=1)
        if ax_env is not None:
            ax_env.axvspan(s_start, s_end, color="#FF9500", alpha=0.12, zorder=1)

    # Stacked window bounds
    if stacked_window_utc:
        try:
            t_lo = datetime.fromisoformat(stacked_window_utc[0]).astimezone(LONDON)
            t_hi = datetime.fromisoformat(stacked_window_utc[1]).astimezone(LONDON)
            for t in (t_lo, t_hi):
                ax_sky.axvline(t, color="#FF9500", linestyle="--",
                               linewidth=1.2, alpha=0.7, zorder=2)
        except (ValueError, TypeError):
            pass

    # Darkest ever and 4-week lowest at each clock time, on this night's exposure basis
    baseline_handles = []
    ex_now = np.array(exptimes)
    ex_now = ex_now[np.isfinite(ex_now) & (ex_now > 0)]
    night_exp = float(np.median(ex_now)) if ex_now.size else brightness_night_exptime(cfg, night)
    if night_exp:
        night_day = datetime.fromisoformat(night).replace(tzinfo=LONDON)
        baseline_handles = draw_baselines(
            ax_sky, brightness_baselines(cfg, pedestal, night),
            lambda k: (night_day + timedelta(days=1 if k < 12 * 60 else 0)).replace(hour=k // 60, minute=k % 60),
            night_exp, min(times), max(times))

    # Spells left out: torn off at the top rather than stretching the axis to them
    for (lo, hi, reason), peak in zip(spells, spell_peak):
        if peak is None:
            continue
        x0, x1 = mdates.date2num(lo), mdates.date2num(hi)
        ax_sky.axvspan(lo, hi, color="#8E8E93", alpha=0.18, zorder=1)
        teeth = 6
        xs = np.linspace(x0, x1, 2 * teeth + 1)
        ys = 0.89 + 0.03 * (np.arange(2 * teeth + 1) % 2)
        ax_sky.fill(np.r_[xs, x1, x0], np.r_[ys, 1.0, 1.0], color="white", zorder=7,
                    transform=ax_sky.get_xaxis_transform(), clip_on=True)
        ax_sky.plot(xs, ys, color="#3A3A3C", linewidth=0.9, zorder=8,
                    transform=ax_sky.get_xaxis_transform())
        peak_bits = math.log2(max(peak - pedestal, 0.5))
        ax_sky.text(x1, 0.86, f" left out: {reason.split(';')[0].split('(')[0].strip()}, "
                    f"reached {peak_bits:.1f} bits", fontsize=8, color="#3A3A3C", ha="left", va="top",
                    transform=ax_sky.get_xaxis_transform(), zorder=9)

    # Legend on sky plot: names only. The figures go in the notes under the chart.
    legend_elements = []
    legend_elements += baseline_handles
    notes = []
    frames = ([f"{int(open_mask.sum())} frames with the cover open" if has_cover
               else f"{int(open_mask.sum())} frames"] if np.any(open_mask) else [])
    if np.any(closed_mask):
        frames.append(f"{int(closed_mask.sum())} through the closed cover"
                      + (f", divided by {float(cover_t):g} for its transmission" if cover_t else ""))
    if np.any(moving_mask):
        frames.append(f"{int(moving_mask.sum())} while it moved")
    if frames:
        notes.append("; ".join(frames) + ".")
    notes += [h.note for h in baseline_handles]
    if np.any(open_mask) and has_cover:
        legend_elements.append(Line2D([0], [0], marker='o', color='w',
                                      markerfacecolor='#007AFF', markersize=6,
                                      label='open'))
    if np.any(closed_mask):
        legend_elements.append(Line2D([0], [0], marker='o', color='w',
                                      markerfacecolor='#FF9500', markersize=6,
                                      label='closed'))
    if stacked_window_utc:
        legend_elements.append(Line2D([0], [0], color='#FF9500', linestyle='--',
                                      linewidth=1.2, label='stacked window'))
    if closed_intervals:
        legend_elements.append(Patch(facecolor='#FF9500', alpha=0.25, label='cover closed'))

    if legend_elements:
        ax_sky.legend(handles=legend_elements, loc="upper right", framealpha=0.9, fontsize=8)

    # Bottom panel (environment)
    if ax_env is not None:
        times_arr = []
        box_temps_arr = []
        box_rhs_arr = []
        sens_temps_arr = []
        for i, t in enumerate(times):
            if i > 0 and (t - times[i-1]).total_seconds() > 180:
                times_arr.append(times[i-1] + timedelta(seconds=1))
                box_temps_arr.append(np.nan)
                box_rhs_arr.append(np.nan)
                sens_temps_arr.append(np.nan)
            times_arr.append(t)
            box_temps_arr.append(box_temps[i])
            box_rhs_arr.append(box_rhs[i])
            sens_temps_arr.append(sens_temps[i])

        l_temp, = ax_env.plot(times_arr, box_temps_arr, color="#FF3B30",
                              linewidth=1.4, label="box temp (°C)")
        env_handles = [l_temp]

        has_sens = any(not np.isnan(v) for v in sens_temps)
        if has_sens:
            l_sens, = ax_env.plot(times_arr, sens_temps_arr, color="#AF52DE",
                                  linewidth=1.0, linestyle=":", alpha=0.8,
                                  label="sensor temp (°C)")
            env_handles.append(l_sens)

        ax_env.set_ylabel("temp (°C)", color="#D70015")
        ax_env.tick_params(axis="y", labelcolor="#D70015")
        ax_env.grid(True, alpha=0.25, linestyle=":")

        ax_rh = ax_env.twinx()
        l_rh, = ax_rh.plot(times_arr, box_rhs_arr, color="#34C759",
                           linewidth=1.4, label="relative humidity (%)")
        ax_rh.set_ylabel("humidity (% RH)", color="#248A3D")
        ax_rh.tick_params(axis="y", labelcolor="#248A3D")
        ax_rh.set_ylim(40, 100)
        env_handles.append(l_rh)

        ax_env.legend(handles=env_handles, loc="upper right", framealpha=0.9, fontsize=8)

    # X-axis limits and labels
    bottom_ax = ax_env if ax_env is not None else ax_sky
    first, last = min(times), max(times)
    # A clocks-change night (last Sunday of Mar/Oct) spans two zones: the
    # axis stays continuous in real time, so October shows 01:00 twice.
    # Name both zones and tag each tick with the zone it is in, so the
    # repeated hour reads as "01:00 BST, 01:00 GMT" rather than a glitch.
    tz_first, tz_last = first.astimezone(LONDON).tzname(), last.astimezone(LONDON).tzname()
    if tz_first == tz_last:
        bottom_ax.set_xlabel(f"local time ({tz_first})")
        tick_fmt = mdates.DateFormatter("%H:%M", tz=LONDON)
    else:
        bottom_ax.set_xlabel(f"local time ({tz_first} → {tz_last}, clocks changed)")
        tick_fmt = FuncFormatter(lambda x, _pos: mdates.num2date(x).astimezone(LONDON)
                                 .strftime("%H:%M\n%Z"))

    start = first.replace(minute=0, second=0, microsecond=0)
    floor_last = last.replace(minute=0, second=0, microsecond=0)
    end = floor_last + timedelta(hours=1) if floor_last < last else last
    bottom_ax.set_xlim(start, end)
    bottom_ax.xaxis.set_major_locator(mdates.HourLocator(interval=1))
    bottom_ax.xaxis.set_major_formatter(tick_fmt)

    fig.autofmt_xdate()
    if not has_env and sm is None:
        fig.tight_layout()
    notes_below(fig, notes)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=100, facecolor="white", bbox_inches="tight")
    plt.close(fig)


def find_night_csvs(cfg):
    """Yield (night_str, csv_path) for every per-night brightness CSV, leaving
    out night dirs marked NOT-SKY (see not_sky). Walk: _find_night_csvs_all."""
    for night, csv_p in _find_night_csvs_all(cfg):
        if not not_sky(csv_p.parent):
            yield night, csv_p


def _find_night_csvs_all(cfg):
    """Yield (night_str, csv_path) for every per-night brightness CSV.

    Three layouts are live at once, so this is the single place that
    knows them. Lifted out of bin/combined-brightness 2026-08-24 when
    bin/all-time-brightness needed the same walk — the edge cases below
    are the kind that rot if copied.
    """
    name = "brightness.csv"
    # Canonical layout: <root>/YYYY/MM/DD/<camera>/brightness.csv
    if cfg.night_layout == "canonical":
        root = cfg.frames_root
        if root.exists():
            for y in sorted(p for p in root.iterdir() if p.name.isdigit()):
                for m in sorted(p for p in y.iterdir() if p.name.isdigit()):
                    for d in sorted(p for p in m.iterdir() if p.name.isdigit()):
                        csv_p = d / cfg.name / name
                        if csv_p.exists():
                            yield f"{y.name}-{m.name}-{d.name}", csv_p
        return
    nights_root = cfg.frames_root / "night"
    if not nights_root.exists():
        # astrocam-style flat layout: look directly under frames_root
        for d in sorted(cfg.frames_root.iterdir()):
            csv_p = d / name
            if csv_p.exists() and d.name[:4].isdigit():
                yield d.name, csv_p
        return
    # percam legacy tree: brightness.csv lives at the night level. Naming
    # changed mid-migration — newer nights use plain "brightness.csv",
    # older ones the subcam-prefixed "<subcam>_brightness.csv" (e.g.
    # v3w_brightness.csv). Accept both so pre-migration reference nights
    # (e.g. the dark 2026-06-10) still plot.
    subcam = cfg.name.split("-", 1)[1] if "-" in cfg.name else cfg.name
    # A camera whose products sit in night/<night>/<subcam>/ must not pick up
    # the night-level CSV, which belongs to the camera sharing its tree
    # (eclipticam-hq16 was charting v3w's nights).
    if cfg.get("night_output") == "subcam":
        for d in sorted(nights_root.iterdir()):
            cand = d / subcam / name
            if cand.exists():
                yield d.name, cand
        return
    for d in sorted(nights_root.iterdir()):
        for cand in (d / name, d / f"{subcam}_{name}"):
            if cand.exists():
                yield d.name, cand
                break


def darkest_anchor(times_per_s, window_s: float = 600.0):
    """The median brightness over the darkest contiguous `window_s`
    of the night — the "typical dark frame" anchor. Returns
    (anchor_per_s, anchor_start_utc, anchor_end_utc) or None.

    times_per_s: list of (utc_datetime, per_s) — per_s is the brightness
    quality metric mean/(EXPTIME*GAIN), already computed by the caller.

    10 min is long enough that a single bad frame can't drag the anchor
    off, short enough that twilight can't creep in. Good for automation:
    one knob (window length), no per-camera threshold.
    """
    pts = sorted(times_per_s)
    if len(pts) < 2:
        return None
    times = [p[0] for p in pts]
    vals = np.array([p[1] for p in pts])
    best = None  # (median_per_s, start_utc, end_utc)
    j = 0
    for i in range(len(pts)):
        while j < len(pts) and (times[j] - times[i]).total_seconds() <= window_s:
            j += 1
        n = j - i
        if n < 2:
            continue
        med = float(np.median(vals[i:j]))
        if best is None or med < best[0]:
            best = (med, times[i], times[j - 1])
    return best


def darkest_window(rows, window_s: float):
    """(start_utc, end_utc) of the contiguous window of length window_s
    with the lowest mean brightness, or None if the night is shorter
    than the window. rows as produced by measure()."""
    if len(rows) < 2:
        return None
    pts = sorted((datetime.fromisoformat(r[1]), float(r[3])) for r in rows)
    times = [p[0] for p in pts]
    vals = np.array([p[1] for p in pts])
    if (times[-1] - times[0]).total_seconds() < window_s:
        return times[0], times[-1]
    best = None
    j = 0
    csum = np.concatenate([[0.0], np.cumsum(vals)])
    for i in range(len(pts)):
        while j < len(pts) and (times[j] - times[i]).total_seconds() <= window_s:
            j += 1
        n = j - i
        if n < 2:
            continue
        mean = (csum[j] - csum[i]) / n
        if best is None or mean < best[0]:
            best = (mean, times[i], times[j - 1])
    if best is None:
        return None
    return best[1], best[2]
