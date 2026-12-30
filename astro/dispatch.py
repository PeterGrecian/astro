"""Stage 3 dispatcher — twice-daily processing trigger.

Reads each assigned camera's state.json on NFS; when stage 1 sets
`pending_process.dawn_window_complete` (or dusk) true, invokes the
deliverables pipeline for the just-finished window and resets the
flag.

The deliverables pipeline itself is unchanged — we shell out to
`bin/publish-night-cam --camera <cam> --night <YYYY-MM-DD>`. This
module is the testable core that decides *when* to run it; the
daemon at bin/astro-process is a thin loop around `tick_once()`.

Two queues (12-21, the morning critical path):
  brightness  `publish-night-cam --phase brightness` the moment a camera's
              dawn flag is seen: the per-frame brightness pass, then the
              chart, combined charts and calendar row. At most 2 at once,
              astrocam first (it is the cloud benchmark).
  images      `--phase images`: stacks, sweeps, derot, fans. ONE at a time,
              niced + ionice idle, never while a brightness job runs or is
              due, not before astrocam's brightness on a morning, and only
              when memory/IO pressure allow (`gate_reason`). Pending nights
              persist in state.json as pending_process.images_pending_nights.
A run that finds no frames (rc 3) or fails keeps its flag and is retried
hourly; the dawn flag is given up 4 h after the night's noon end.

Module name "dispatch" (not "process") avoids the clash with the
existing astro.process subpackage (bayer / brightness / derot / ...).
"""
from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable

from .config import CameraConfig
from .nightdir import night_window
from .state import atomic_write_text, load_state, state_path


# Match the daemon's per-camera CameraLoop in bin/astro-state: writes
# pending_process via decide() in astro.state.
PENDING_FLAGS = ("dusk_window_complete", "dawn_window_complete")
DAWN = "dawn_window_complete"
DUSK = "dusk_window_complete"
IMAGES_KEY = "images_pending_nights"     # list of nights whose images are due
PRIORITY = ("astrocam",)                 # first in both queues
MAX_BRIGHTNESS = 2
NICE_BRIGHTNESS, NICE_IMAGES = 5, 15     # absolute targets (the unit runs at 10)
NO_FRAMES_RC = 3
RETRY_S = 3600
GIVEUP_AFTER_END_H = 4                   # night N ends N+1 12:00 UTC -> 16:00
IMAGES_MAX_ATTEMPTS = 3
HOLD_FOR_ASTROCAM_UTC = (3, 10)          # image jobs wait for astrocam's dawn
GATE_MAX_HOLD_S = 2 * 3600
# hardware (#1194) first guesses: hold image jobs while memory or IO is
# under pressure or free memory is short (2.5 GiB, or 30% on a small host).
GATE = {"mem_some_avg60": 10.0, "io_full_avg60": 10.0,
        "mem_avail_gib": 2.5, "mem_avail_frac": 0.3}

_sync_lock = threading.Lock()
_bright: dict[str, threading.Thread] = {}
_image: dict[str, object] = {"thread": None, "what": None}
_children: set[int] = set()              # pids of our publish-night-cam runs
_retry: dict[tuple, datetime] = {}       # (camera, phase, night) -> not before
_attempts: dict[tuple, int] = {}
_hold: dict[str, object] = {"reason": None, "gate_since": None}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def giveup_time(night: str) -> datetime:
    return night_window(night)[1] + timedelta(hours=GIVEUP_AFTER_END_H)


# --- state.json ------------------------------------------------------------

def _update_pending(path: Path, log: logging.Logger, clear: Iterable[str] = (),
                    night: str | None = None, add_images: str | None = None,
                    drop_images: str | None = None) -> None:
    """Read-modify-write pending_process in one state.json.

    clear: flags to set False, each only if its recorded night
      (<flag>_night) is `night` or unrecorded: a flag set again for a newer
      night while the run went on is left set.
    add_images / drop_images: a night to add to / remove from IMAGES_KEY."""
    try:
        data = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as e:
        log.warning(f"state: cannot read {path}: {e}")
        return
    pending = dict(data.get("pending_process") or {})
    for flag in clear:
        if not pending.get(flag):
            continue
        rec = pending.get(f"{flag}_night")
        if night and rec and rec != night:
            log.info(f"state: {flag} is now for {rec}, not {night}: left set")
            continue
        pending[flag] = False
    nights = list(pending.get(IMAGES_KEY) or [])
    if add_images and add_images not in nights:
        nights.append(add_images)
    if drop_images in nights:
        nights.remove(drop_images)
    pending[IMAGES_KEY] = sorted(nights)
    data["pending_process"] = pending
    data["written_at_utc"] = _now().strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        atomic_write_text(path, json.dumps(data, indent=2))
    except OSError as e:
        log.warning(f"state: cannot write {path} (old copy kept): {e}")


def _reset_pending(state_path_: Path, flag: str, log: logging.Logger,
                   night: str | None = None) -> None:
    _update_pending(state_path_, log, clear=[flag], night=night)


# --- host load -------------------------------------------------------------

def _psi(kind: str, line: str, field: str = "avg60") -> float:
    try:
        for ln in Path(f"/proc/pressure/{kind}").read_text().splitlines():
            if ln.startswith(line):
                return float(dict(kv.split("=") for kv in ln.split()[1:])[field])
    except (OSError, KeyError, ValueError):
        pass
    return 0.0


def _meminfo() -> dict[str, int]:
    out = {}
    try:
        for ln in Path("/proc/meminfo").read_text().splitlines():
            k, v = ln.split(":", 1)
            out[k] = int(v.split()[0]) * 1024
    except (OSError, ValueError):
        pass
    return out


def gate_reason() -> str | None:
    """Why an image job should not start now, or None."""
    ms = _psi("memory", "some")
    if ms > GATE["mem_some_avg60"]:
        return f"memory pressure {ms:.0f}% (some avg60)"
    io = _psi("io", "full")
    if io > GATE["io_full_avg60"]:
        return f"IO pressure {io:.0f}% (full avg60)"
    mi = _meminfo()
    if mi.get("MemTotal"):
        need = min(GATE["mem_avail_gib"] * 2**30,
                   GATE["mem_avail_frac"] * mi["MemTotal"])
        if mi.get("MemAvailable", 0) < need:
            return (f"MemAvailable {mi['MemAvailable']/2**30:.1f} GiB "
                    f"< {need/2**30:.1f} GiB")
    return None


def default_jobs() -> int:
    """publish-night-cam's own default: min(cores, RAM GiB), 1..8."""
    cores = os.cpu_count() or 1
    gib = _meminfo().get("MemTotal", 0) // 2**30
    return max(1, min(8, cores, gib))


def image_jobs() -> int:
    """--jobs for an image run: what is free now, never above the default."""
    cores = os.cpu_count() or 1
    samples = []
    for _ in range(5):
        try:
            r = Path("/proc/loadavg").read_text().split()[3].split("/")[0]
            samples.append(max(0, int(r) - 1))      # minus the reader
        except (OSError, ValueError, IndexError):
            pass
        time.sleep(0.2)
    other = round(sum(samples) / len(samples)) if samples else 0
    return max(1, min(default_jobs(), cores - 1 - other))


def _ours(pid: int) -> bool:
    """pid is one of our runs or a descendant (bash forks subshells that
    carry the same command line)."""
    for _ in range(8):
        if pid in _children:
            return True
        try:
            pid = int(Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            return False
        if pid <= 1:
            return False
    return False


def other_publish_running() -> bool:
    """A publish-night-cam we did not start (derot-after-ship, a backfill)."""
    for d in Path("/proc").iterdir():
        if not d.name.isdigit():
            continue
        try:
            argv = (d / "cmdline").read_bytes().split(b"\0")[:2]
        except OSError:
            continue
        if any(a.endswith(b"bin/publish-night-cam") for a in argv) \
                and not _ours(int(d.name)):
            return True
    return False


def _sync_repo(repo_root: Path, log: logging.Logger) -> None:
    """Fast-forward the checkout before a run (bin/astro-sync). The run
    goes ahead whatever happens: a refusal costs freshness, not a night.
    The daemon itself keeps the code it started with; publish-night-cam,
    a fresh process, gets the pulled code."""
    try:
        r = subprocess.run([str(repo_root / "bin" / "astro-sync")],
                           check=False, capture_output=True, text=True,
                           timeout=300)
    except (OSError, subprocess.TimeoutExpired) as e:
        log.warning(f"astro-sync did not run: {e}")
        return
    for line in (r.stdout + r.stderr).splitlines():
        log.info(line)


def _publish_cmd(repo_root: Path, camera: str, night: str) -> list[str]:
    return [str(repo_root / "bin" / "publish-night-cam"),
            "--camera", camera, "--night", night]


def run_phase(camera: str, night: str, phase: str, repo_root: Path,
              log: logging.Logger, nice: int | None = None,
              jobs: int | None = None, dry_run: bool = False) -> int:
    """publish-night-cam --phase <phase> for one (camera, night). Returns rc."""
    cmd = []
    if nice is not None:
        incr = nice - os.nice(0)
        if incr > 0:
            cmd += ["nice", "-n", str(incr)]
    if phase == "images":
        cmd += ["ionice", "-c", "3"]
    cmd += _publish_cmd(repo_root, camera, night) + ["--phase", phase]
    if jobs:
        cmd += ["--jobs", str(jobs)]
    log.info(f"[{camera}/{night}] {phase}: {' '.join(cmd)}")
    if dry_run:
        return 0
    with _sync_lock:
        _sync_repo(repo_root, log)
    try:
        p = subprocess.Popen(cmd)
    except OSError as e:
        log.error(f"[{camera}/{night}] {phase}: failed to start: {e}")
        return -1
    _children.add(p.pid)
    try:
        rc = p.wait()
    finally:
        _children.discard(p.pid)
    log.log(logging.INFO if rc == 0 else logging.WARNING,
            f"[{camera}/{night}] {phase} rc={rc}")
    return rc


def run_for_camera(camera: str, night: str, repo_root: Path,
                   log: logging.Logger, dry_run: bool = False) -> int:
    """Both phases in one run (manual use)."""
    return run_phase(camera, night, "all", repo_root, log, dry_run=dry_run)


def run_day_moon_tracking(camera: str, night: str, repo_root: Path,
                          log: logging.Logger,
                          dry_run: bool = False) -> int:
    """Process the DAY session that just ended (fired at dusk).

    The day-mode frames are JPEGs; their deliverable is MOON TRACKING —
    auto-detect the moon across the day's frames and extend the camera's
    moon-net thread (bin/moon-track). That pipeline is not finished yet,
    so this is currently a clean no-op: it logs intent and returns 0 so
    the dusk flag clears without firing the NIGHT pipeline (which has no
    data for a night that has barely started — see git history / the
    dusk-targets-empty-night bug this replaced).

    TODO: when moon-track runs unattended, invoke:
        bin/moon-track --camera <camera> --night <night> --mode day --append
    and return its rc.
    """
    log.info(f"[{camera}/{night}] dusk: day-frame moon tracking "
             f"not yet wired (moon-track WIP) — skipping cleanly")
    return 0


# --- the two jobs ----------------------------------------------------------

def _brightness_job(camera: str, cfg, night: str, repo_root: Path,
                    log: logging.Logger, dry_run: bool) -> int:
    rc = run_phase(camera, night, "brightness", repo_root, log,
                   nice=NICE_BRIGHTNESS, dry_run=dry_run)
    if dry_run:
        return rc
    now = _now()
    sp = state_path(cfg.frames_root, camera, when=now)  # the file current NOW
    if rc == 0:
        _update_pending(sp, log, clear=[DAWN], night=night, add_images=night)
        _retry.pop((camera, "brightness", night), None)
    elif now >= giveup_time(night):
        log.warning(f"[{camera}/{night}] brightness rc={rc}: giving up "
                    f"(past {giveup_time(night):%m-%d %H:%M} UTC)")
        _update_pending(sp, log, clear=[DAWN], night=night)
    else:
        _retry[(camera, "brightness", night)] = now + timedelta(seconds=RETRY_S)
        log.info(f"[{camera}/{night}] brightness rc={rc}: "
                 f"{'no frames' if rc == NO_FRAMES_RC else 'failed'}; flag kept, "
                 f"retry after {_retry[(camera, 'brightness', night)]:%H:%M} UTC")
    return rc


def _images_job(camera: str, cfg, night: str, repo_root: Path,
                log: logging.Logger, dry_run: bool, jobs: int) -> int:
    rc = run_phase(camera, night, "images", repo_root, log,
                   nice=NICE_IMAGES, jobs=jobs, dry_run=dry_run)
    if dry_run:
        return rc
    key = (camera, "images", night)
    _attempts[key] = _attempts.get(key, 0) + 1
    sp = state_path(cfg.frames_root, camera, when=_now())
    if rc in (0, NO_FRAMES_RC) or _attempts[key] >= IMAGES_MAX_ATTEMPTS:
        if rc not in (0, NO_FRAMES_RC):
            log.warning(f"[{camera}/{night}] images rc={rc}: giving up "
                        f"after {_attempts[key]} attempts")
        _update_pending(sp, log, drop_images=night)
        _retry.pop(key, None)
        _attempts.pop(key, None)
    else:
        _retry[key] = _now() + timedelta(seconds=RETRY_S)
    return rc


def _spawn(name: str, fn, wait: bool):
    if wait:
        fn()
        return None
    t = threading.Thread(target=fn, name=name, daemon=True)
    t.start()
    return t


def _guarded(log, what, fn, *a):
    def run():
        try:
            fn(*a)
        except Exception as e:  # a worker must not die silently
            log.error(f"{what}: {e}")
    return run


def _due(key, now) -> bool:
    t = _retry.get(key)
    return t is None or now >= t


def _images_hold(order, states, now) -> str | None:
    """Why no image job may start now (other than the gate), or None."""
    if any(t.is_alive() for t in _bright.values()):
        return "a brightness job is running"
    for cam in order:
        st = states.get(cam)
        if not st or not st[1]:
            continue
        pend = st[1].pending_process or {}
        if pend.get(DAWN):
            night = pend.get(f"{DAWN}_night") or st[1].night
            if _due((cam, "brightness", night), now):
                return f"{cam}'s brightness is due"
    if "astrocam" in states and states["astrocam"][1] is not None \
            and HOLD_FOR_ASTROCAM_UTC[0] <= now.hour < HOLD_FOR_ASTROCAM_UTC[1] \
            and states["astrocam"][1].mode != "day":
        return "waiting for astrocam's dawn"
    if other_publish_running():
        return "another publish-night-cam is running"
    return None


def _log_hold(log, reason, now):
    """Log a hold when its reason changes (not every tick)."""
    kind = re.sub(r"[\d.]+", "#", reason) if reason else None
    if kind != _hold.get("kind"):
        _hold["kind"] = kind
        if reason:
            log.info(f"images held: {reason}")
        _hold["reason"] = reason


def tick_once(cameras: Iterable[str], repo_root: Path,
              log: logging.Logger, dry_run: bool = False,
              wait: bool = False, now: datetime | None = None
              ) -> list[tuple[str, str, int | None]]:
    """One pass over both queues. Returns (camera, night, rc) per run
    started: rc None for a run started in the background (wait=False);
    wait=True (--once) and dry_run run inline."""
    now = now or _now()
    wait = wait or dry_run
    cams = list(cameras)
    order = sorted(cams, key=lambda c: (c not in PRIORITY, cams.index(c)))
    states = {}
    for cam in order:
        try:
            cfg = CameraConfig.load(cam)
        except FileNotFoundError as e:
            log.warning(f"[{cam}] skip: {e}")
            continue
        states[cam] = (cfg, load_state(cfg.frames_root, cam, when=now))
    fired: list[tuple[str, str, int | None]] = []

    # dusk: the day session's deliverable (moon tracking, a no-op for now)
    for cam, (cfg, st) in states.items():
        if st and (st.pending_process or {}).get(DUSK):
            night = st.pending_process.get(f"{DUSK}_night") or st.night
            rc = run_day_moon_tracking(cam, night, repo_root, log, dry_run=dry_run)
            if rc == 0 and not dry_run:
                _update_pending(state_path(cfg.frames_root, cam, when=_now()),
                                log, clear=[DUSK], night=night)

    # brightness: as soon as the night ends, astrocam first, at most 2
    for cam in order:
        if cam not in states or states[cam][1] is None:
            continue
        cfg, st = states[cam]
        running = [c for c, t in _bright.items() if t.is_alive()]
        if cam in running:
            continue
        if len(running) >= MAX_BRIGHTNESS:
            break
        pend = st.pending_process or {}
        if not pend.get(DAWN):
            continue
        night = pend.get(f"{DAWN}_night") or st.night
        if not _due((cam, "brightness", night), now):
            continue
        res = {}
        def job(cam=cam, cfg=cfg, night=night, res=res):
            res["rc"] = _brightness_job(cam, cfg, night, repo_root, log, dry_run)
        t = _spawn(f"bright-{cam}", _guarded(log, f"[{cam}/{night}] brightness", job), wait)
        if t is not None:
            _bright[cam] = t
        fired.append((cam, night, res.get("rc")))

    # images: one at a time, after brightness, gated
    t = _image["thread"]
    if t is None or not t.is_alive():
        if wait:      # inline: the brightness above has finished; reload
            for cam in list(states):
                cfg = states[cam][0]
                states[cam] = (cfg, load_state(cfg.frames_root, cam, when=_now()))
        pick = None
        for cam in order:
            st = states.get(cam, (None, None))[1]
            for night in sorted((st.pending_process or {}).get(IMAGES_KEY) or []) if st else []:
                if _due((cam, "images", night), now):
                    pick = (cam, night)
                    break
            if pick:
                break
        reason = _images_hold(order, states, now) if pick else None
        if pick and reason is None:
            g = gate_reason()
            if g is None:
                _hold["gate_since"] = None
            else:
                since = _hold.get("gate_since") or now
                _hold["gate_since"] = since
                if (now - since).total_seconds() < GATE_MAX_HOLD_S:
                    reason = f"gate: {g}"
                else:
                    log.warning(f"images: gate still says '{g}' after "
                                f"{(now - since).total_seconds()/3600:.1f} h; "
                                f"starting anyway")
                    _hold["gate_since"] = None
        _log_hold(log, reason, now)
        if pick and reason is None:
            cam, night = pick
            cfg = states[cam][0]
            jobs = image_jobs() if not dry_run else default_jobs()
            res = {}
            def ijob(cam=cam, cfg=cfg, night=night, jobs=jobs, res=res):
                res["rc"] = _images_job(cam, cfg, night, repo_root, log, dry_run, jobs)
            _image["what"] = pick
            _image["thread"] = _spawn(f"images-{cam}",
                                      _guarded(log, f"[{cam}/{night}] images", ijob), wait)
            fired.append((cam, night, res.get("rc")))
    return fired
