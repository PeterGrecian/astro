"""Per-camera configuration loader.

Each camera has a directory <repo>/<name>/ containing camera.json
(hardware + pipeline facts) plus optional sibling files with their own
lifecycles: occlusion.json, quality.json, location.json, privacy.json.

Usage:
    from astro.config import CameraConfig
    cam = CameraConfig.load("astrocam")
    cam.bayer, cam.frames_root, cam.s3["bucket"]
    cam.occlusion          # dict or None
"""
import json
import os
import socket
from pathlib import Path

# ASTRO_REPO_ROOT overrides where camera dirs are looked up (tests).
REPO_ROOT = Path(os.environ.get("ASTRO_REPO_ROOT",
                                Path(__file__).resolve().parent.parent))

_SIBLINGS = ("occlusion", "quality", "location", "privacy")


class CameraConfig:
    def __init__(self, data: dict, camera_dir: Path):
        self._data = data
        self.camera_dir = camera_dir
        for key in _SIBLINGS:
            fname = data.get(f"{key}_file")
            val = None
            if fname and (camera_dir / fname).exists():
                val = json.loads((camera_dir / fname).read_text())
            setattr(self, key, val)

    @classmethod
    def load(cls, name: str, repo_root: Path | None = None) -> "CameraConfig":
        camera_dir = (repo_root or REPO_ROOT) / name
        cfg_path = camera_dir / "camera.json"
        if not cfg_path.exists():
            raise FileNotFoundError(f"no camera.json for '{name}' at {cfg_path}")
        return cls(json.loads(cfg_path.read_text()), camera_dir)

    def __getattr__(self, key):
        try:
            return self._data[key]
        except KeyError:
            raise AttributeError(f"{self._data.get('name', '?')}: no config field '{key}'")

    def get(self, key, default=None):
        return self._data.get(key, default)

    def epoch_of_night(self, night: str) -> int | None:
        """Calibration epoch (position_registry key) for a night label
        YYYY-MM-DD, from the registry 'dates' (first..last, either end open).

        DATE RULE (Peter, 2026-12-24): these dates are authoritative and win
        over a frame's POSINDEX header when the two disagree (POSINDEX is
        stamped from whatever position_index the daemon loaded, so it lags a
        hardware change until camera.json is bumped). None if no epoch covers
        the night or the camera has no registry."""
        for key, entry in (self._data.get("position_registry") or {}).items():
            first, _, last = str(entry.get("dates", "")).partition("..")
            if (not first or night >= first) and (not last or night <= last):
                return int(key)
        return None

    @property
    def frames_root(self) -> Path:
        """Where this camera's frames live, resolved per-host.

        The same physical store is reached by different paths on different
        machines (e.g. muppet's bigstore export is automounted at
        ~/astrocam-frames on the capture Pi but at /mnt/muppet/bigstore/...
        on pip), so a single string can't be right everywhere. Resolution
        order:
          1. `frames_root_by_host[<hostname>]` if present for this host
          2. `frames_root` (the host-agnostic default / fallback)
        Hostname is the short name (socket.gethostname() up to the first
        dot). Cameras without a `frames_root_by_host` map are unaffected.
        """
        by_host = self._data.get("frames_root_by_host")
        if by_host:
            host = socket.gethostname().split(".", 1)[0]
            if host in by_host:
                return Path(by_host[host]).expanduser()
        return Path(self._data["frames_root"]).expanduser()

    @property
    def search_roots(self) -> list[Path]:
        """Ordered roots to resolve a night's data across, highest priority
        first. Lets data move to cold/archive disks without rewriting paths:
        register a new root and the resolver finds the night wherever it now
        lives. Defaults to [frames_root] when no `frames_roots` configured,
        so existing single-root cameras are unaffected."""
        roots = self._data.get("frames_roots")
        if roots:
            return [Path(r).expanduser() for r in roots]
        return [self.frames_root]

    @property
    def stack_brightness_max_per_s(self):
        """Quality threshold on mean/(EXPTIME*GAIN) above which a frame is
        twilight/moonlight-polluted and must not enter stacks. Comes from
        the sibling quality.json when its camera matches this sensor
        (eclipticam's file covers only the v3w/imx708; v1 is unset)."""
        q = self.quality
        sensor = self._data.get("sensor") or ""
        if q and q.get("camera", "").lower() == sensor.lower():
            return q.get("stack_brightness_max_per_s")
        return None

