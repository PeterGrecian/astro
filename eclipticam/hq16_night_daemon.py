#!/usr/bin/env python3
"""eclipticam-hq16-night — streaming night capture for the HQ 16 mm camera.

The IMX477 HQ camera on cam1 (first light 2026-10-13), beside v3w on cam0.
Same lifecycle as v3w_night_daemon.py: started and stopped by
eclipticam-capture.service on the sun-altitude switch; exits 0 on SIGTERM
or dawn saturation, non-zero on camera failure (systemd restarts it).

Writes Rice-compressed FITS to /var/lib/eclipticam-buffer/hq16/; a second
instance of v3w_uploader.py (V3W_SUBCAM=hq16) drains it to the night tree.
camera.json (eclipticam-hq16) is the single source of truth for params.
"""
import json
import logging
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from astro.capture.streaming import StreamingConfig, run
from astro.config import CameraConfig

CAMERA = "eclipticam-hq16"
BUFFER_DIR = Path(os.environ.get("HQ_BUFFER_DIR",
                                 "/mnt/ssd/eclipticam-buffer/hq16"))
BUFFER_MOUNT = Path(os.environ.get("HQ_BUFFER_MOUNT", "/mnt/ssd"))

# hq16mv's state (eclipticam/hq16mv, the HQ16 stepper mount since 2026-12-29).
# Read, never written, here. Since 2026-12-30 it lives in /var/lib/eclipticam
# (it was in ~/.local/state, where the dotfiles sync stashed it away) and
# carries "angle", hq16mv's own dead reckoning, which is used when present.
# Fallback for a file without it (e.g. one restored from before):
# angle_now() = sign() * (pos - zero) * 360 / STEPS_PER_TURN, sign() = +1 when
# the .reversed flag exists, else -1. Keep these in step with hq16mv.
# HQ16MV_STATE is for tests only: hq16mv itself does not read it.
_MOUNT_DIR = "/var/lib/eclipticam"
if not os.access(_MOUNT_DIR, os.W_OK):      # the same fallback hq16mv makes
    _MOUNT_DIR = os.path.expanduser("~/.local/state")
MOUNT_STATE = Path(os.environ.get("HQ16MV_STATE",
                                  os.path.join(_MOUNT_DIR, "hq16mv.json")))
MOUNT_REVERSED = MOUNT_STATE.with_name("hq16mv.reversed")
STEPS_PER_TURN = 4096


def mount_cards(t0: float, t1: float) -> dict:
    """FITS cards for the HQ16 mount during an exposure from t0 to t1 (unix s).

    MOUNTST says how far to trust MOUNTPOS: ok, moving (the mount moved or was
    mid-move during the exposure), lost (a move was cut off, so the position is
    unknown), unset (hq16mv never zeroed) or unread (no readable state file).
    """
    src = ("hq16mv", "mount angle source: hq16mv state, dead-reckoned")
    try:
        st = json.loads(MOUNT_STATE.read_text())
        mtime = MOUNT_STATE.stat().st_mtime
    except FileNotFoundError:
        return {"MOUNTST": ("unset", "HQ16 mount: hq16mv never zeroed"), "MOUNTSRC": src}
    except (OSError, ValueError):
        return {"MOUNTST": ("unread", "HQ16 mount: hq16mv state unreadable"), "MOUNTSRC": src}
    if "angle" in st:
        angle = float(st["angle"])
    else:
        sign = 1 if MOUNT_REVERSED.exists() else -1
        angle = sign * (st["pos"] - st["zero"]) * 360 / STEPS_PER_TURN + 0.0
    if st.get("moving"):
        # hq16mv rewrites the file every 5 s while it moves; a stale moving
        # flag means the move was cut off (power, kill) and pos is unknown.
        status = "moving" if time.time() - mtime < 30 else "lost"
    else:
        status = "moving" if mtime > t0 - 2 else "ok"
    cards = {
        "MOUNTPOS": (round(angle, 2), "HQ16 mount deg above horizontal (hq16mv)"),
        "MOUNTST": (status, "HQ16 mount state during exposure"),
        "MOUNTSRC": src,
    }
    if st.get("zero_at"):
        cards["MOUNTZER"] = (st["zero_at"][:19], "UTC when hq16mv horizontal was set")
    return cards


def main() -> int:
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    cfg_hq = CameraConfig.load(CAMERA)
    cap = cfg_hq.get("capture") or {}
    exposure_us = int(os.environ.get("HQ_EXPOSURE_US",
                                     cap.get("night_exposure_us", 59_900_000)))
    gain = float(os.environ.get("HQ_GAIN", cap.get("night_gain", 1.0)))
    width, height = cfg_hq.get("resolution")
    position_index = cfg_hq.get("position_index")
    logging.info(f"capture params: exposure_us={exposure_us} gain={gain} "
                 f"position_index={position_index}")

    cfg = StreamingConfig(
        cam_idx=cfg_hq.get("cam_idx", 1),
        sensor_size=(width, height),
        bayer_format=cfg_hq.get("bayer"),
        bayer_pattern="RGGB",
        exposure_us=exposure_us,
        gain=gain,
        lens_position=None,        # manual lens: no VCM
        # The driver already turns the image upright (dtoverlay rotation=0);
        # see camera.json rotate_180_notes.
        rotation_180=bool(cfg_hq.get("rotate_180")),
        camera_name="imx477",
        buffer_dir=BUFFER_DIR,
        pedestal=int(cfg_hq.get("pedestal")),
        black_level=cfg_hq.get("black_level"),
        camera=CAMERA,
        frames_root=cfg_hq.frames_root,
        mode="night",
        position_index=position_index,
        sample_bits=12,
        buffer_count=int(cap.get("buffer_count", 4)),
        buffer_mount=BUFFER_MOUNT,
        extra_cards=mount_cards,
    )
    reason = run(cfg)
    if reason == "capture_failed":
        logging.error(f"exiting on capture failure (reason={reason})")
        return 1
    logging.info(f"exiting cleanly (reason={reason})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
