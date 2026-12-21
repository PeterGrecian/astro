"""Stage 3 dispatcher — twice-daily processing trigger.

Reads each assigned camera's state.json on NFS; when stage 1 sets
`pending_process.dawn_window_complete` (or dusk) true, invokes the
deliverables pipeline for the just-finished window and resets the
flag.

The deliverables pipeline itself is unchanged — we shell out to
`bin/publish-night-cam --camera <cam> --night <YYYY-MM-DD>`. This
module is the testable core that decides *when* to run it; the
daemon at bin/astro-process is a thin loop around `tick_once()`.

Module name "dispatch" (not "process") avoids the clash with the
existing astro.process subpackage (bayer / brightness / derot / ...).
"""
from __future__ import annotations

import json
import logging
import os
import subprocess
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from .config import CameraConfig
from .nightdir import night_of
from .state import load_state, state_path


# Match the daemon's per-camera CameraLoop in bin/astro-state: writes
# pending_process via decide() in astro.state.
PENDING_FLAGS = ("dusk_window_complete", "dawn_window_complete")


def _publish_cmd(repo_root: Path, camera: str, night: str) -> list[str]:
    return [str(repo_root / "bin" / "publish-night-cam"),
            "--camera", camera, "--night", night]


def _reset_pending(state_path_: Path, flag: str, log: logging.Logger,
                   night: str | None = None) -> None:
    """Set pending_process[flag] = False after handling it, unless the flag
    now belongs to a newer night (set again while the run went on)."""
    try:
        data = json.loads(state_path_.read_text())
    except (OSError, json.JSONDecodeError) as e:
        log.warning(f"reset: cannot read {state_path_}: {e}")
        return
    pending = dict(data.get("pending_process") or {})
    if not pending.get(flag):
        return
    if night and pending.get(f"{flag}_night", night) != night:
        log.info(f"reset: {flag} is now for {pending[f'{flag}_night']}, "
                 f"not {night}: left set")
        return
    pending[flag] = False
    data["pending_process"] = pending
    data["written_at_utc"] = datetime.now(timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")
    try:
        state_path_.write_text(json.dumps(data, indent=2))
    except OSError as e:
        log.warning(f"reset: cannot write {state_path_}: {e}")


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


def run_for_camera(camera: str, night: str, repo_root: Path,
                   log: logging.Logger,
                   dry_run: bool = False) -> int:
    """Invoke publish-night-cam for one (camera, night). Returns rc."""
    cmd = _publish_cmd(repo_root, camera, night)
    log.info(f"[{camera}/{night}] running: {' '.join(cmd)}")
    if dry_run:
        log.info(f"[{camera}/{night}] dry-run: would invoke")
        return 0
    with _sync_lock:
        _sync_repo(repo_root, log)
    try:
        result = subprocess.run(cmd, check=False)
    except OSError as e:
        log.error(f"[{camera}/{night}] subprocess failed to start: {e}")
        return -1
    rc = result.returncode
    if rc == 0:
        log.info(f"[{camera}/{night}] publish-night-cam OK")
    else:
        log.warning(f"[{camera}/{night}] publish-night-cam rc={rc}")
    return rc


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


# One worker thread per camera, so a long xoverpi stack no longer holds
# astrocam's brightness chart back till past noon (12-20: xoverpi ran
# 07:10-12:48 and astrocam waited behind it).
_workers: dict[str, threading.Thread] = {}
_sync_lock = threading.Lock()


def _service(camera: str, cfg, flag: str, night: str, repo_root: Path,
             log: logging.Logger, dry_run: bool) -> int:
    if flag == "dawn_window_complete":
        rc = run_for_camera(camera, night, repo_root, log, dry_run=dry_run)
    else:  # dusk_window_complete
        rc = run_day_moon_tracking(camera, night, repo_root, log,
                                   dry_run=dry_run)
    if rc == 0 and not dry_run:
        # Reset in the file that is current NOW: past noon stage 1 has
        # carried the flag into the next night's state.json.
        sp = state_path(cfg.frames_root, camera,
                        when=datetime.now(timezone.utc))
        _reset_pending(sp, flag, log, night=night)
    log.info(f"fired: camera={camera} night={night} flag={flag} rc={rc}")
    return rc


def tick_once(cameras: Iterable[str], repo_root: Path,
              log: logging.Logger, dry_run: bool = False,
              wait: bool = False) -> list[tuple[str, str, int]]:
    """One pass: for each camera not already busy, read its current
    state.json; if a pending flag is set, start a worker that fires the
    deliverables and then clears the flag.

    Returns (camera, night, rc) per run: rc is None for a run started
    in the background (wait=False); wait=True runs inline (--once).
    """
    fired: list[tuple[str, str, int]] = []
    when = datetime.now(timezone.utc)
    for camera in cameras:
        t = _workers.get(camera)
        if t is not None and t.is_alive():
            continue
        try:
            cfg = CameraConfig.load(camera)
        except FileNotFoundError as e:
            log.warning(f"[{camera}] skip: {e}")
            continue
        state = load_state(cfg.frames_root, camera, when=when)
        if state is None:
            continue
        pending = state.pending_process or {}
        jobs = []
        for flag in PENDING_FLAGS:
            if not pending.get(flag):
                continue
            # The night the flag was set in; state.night only for flags
            # written before the flag carried its night.
            night = pending.get(f"{flag}_night") or state.night
            jobs.append((flag, night))
        if not jobs:
            continue

        def work(camera=camera, cfg=cfg, jobs=jobs):
            for flag, night in jobs:
                try:
                    _service(camera, cfg, flag, night, repo_root, log,
                             dry_run)
                except Exception as e:  # keep the worker from dying silently
                    log.error(f"[{camera}/{night}] {flag}: {e}")

        if wait or dry_run:
            work()
            fired += [(camera, n, 0) for _, n in jobs]
        else:
            t = threading.Thread(target=work, name=f"pub-{camera}",
                                 daemon=True)
            _workers[camera] = t
            t.start()
            fired += [(camera, n, None) for _, n in jobs]
    return fired
