"""Persistance légère des préférences OpenWinMixer."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from .i18n import CODES


def app_data_dir() -> Path:
    override = os.environ.get("OPENWINMIXER_CONFIG")
    if override:
        return Path(override).expanduser().parent
    base = os.environ.get("APPDATA") or str(Path.home())
    return Path(base) / "OpenWinMixer"


def default_config_path() -> Path:
    override = os.environ.get("OPENWINMIXER_CONFIG")
    if override:
        return Path(override).expanduser()
    return app_data_dir() / "config.json"


def log_path() -> Path:
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("TEMP") or str(Path.home())
    return Path(base) / "OpenWinMixer" / "openwinmixer.log"


class Config:
    """Réglages : sortie choisie + applications épinglées avec leur volume."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path else default_config_path()
        self.device_id: str | None = None
        self.capture_device_id: str | None = None
        self.pinned: dict[str, dict] = {}
        self.capture_pinned: dict[str, dict] = {}
        self.hidden: dict[str, dict[str, dict]] = {"render": {}, "capture": {}}
        self.routes: dict[str, dict[str, dict]] = {"render": {}, "capture": {}}
        self.mini_geometry = ""
        self.always_on_top = False
        self.mini_on_top = True
        self.language = "fr"
        self.load()

    def load(self) -> None:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return
        if not isinstance(raw, dict):
            return
        device = raw.get("device_id")
        self.device_id = device if isinstance(device, str) and device else None
        capture = raw.get("capture_device_id")
        self.capture_device_id = (
            capture if isinstance(capture, str) and capture else None
        )
        mini = raw.get("mini_geometry")
        self.mini_geometry = mini if isinstance(mini, str) else ""
        top = raw.get("always_on_top")
        if isinstance(top, bool):
            self.always_on_top = top
        mini_top = raw.get("mini_on_top")
        if isinstance(mini_top, bool):
            self.mini_on_top = mini_top
        language = raw.get("language")
        if isinstance(language, str) and language in CODES:
            self.language = language
        routes = raw.get("routes")
        if isinstance(routes, dict):
            for flow in ("render", "capture"):
                entries = routes.get(flow)
                if not isinstance(entries, dict):
                    continue
                for key, entry in entries.items():
                    if not isinstance(entry, dict):
                        continue
                    device_id = entry.get("device_id")
                    if not isinstance(device_id, str) or not device_id:
                        continue
                    self.routes[flow][str(key)] = {
                        "device_id": device_id,
                        "name": str(entry.get("name") or ""),
                    }
        self.pinned = self._clean_pinned(raw.get("pinned"))
        self.capture_pinned = self._clean_pinned(raw.get("capture_pinned"))
        clean_hidden: dict[str, dict[str, dict]] = {"render": {}, "capture": {}}
        hidden = raw.get("hidden")
        if isinstance(hidden, dict):
            for flow in ("render", "capture"):
                entries = hidden.get(flow)
                if not isinstance(entries, dict):
                    continue
                for key, entry in entries.items():
                    if not isinstance(entry, dict):
                        continue
                    clean_hidden[flow][str(key)] = {
                        "name": str(entry.get("name") or key),
                        "exe": str(entry.get("exe") or ""),
                    }
        self.hidden = clean_hidden

    @staticmethod
    def _clean_pinned(pinned) -> dict[str, dict]:
        clean: dict[str, dict] = {}
        if not isinstance(pinned, dict):
            return clean
        for key, entry in pinned.items():
            if not isinstance(entry, dict):
                continue
            try:
                volume = float(entry.get("volume", 1.0))
            except (TypeError, ValueError):
                volume = 1.0
            clean[str(key)] = {
                "name": str(entry.get("name") or key),
                "exe": str(entry.get("exe") or ""),
                "volume": max(0.0, min(1.0, volume)),
                "muted": bool(entry.get("muted", False)),
            }
        return clean

    def save(self) -> None:
        data = {
            "version": 1,
            "device_id": self.device_id,
            "capture_device_id": self.capture_device_id,
            "pinned": self.pinned,
            "capture_pinned": self.capture_pinned,
            "hidden": self.hidden,
            "routes": self.routes,
            "mini_geometry": self.mini_geometry,
            "always_on_top": self.always_on_top,
            "mini_on_top": self.mini_on_top,
            "language": self.language,
        }
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            handle, temporary = tempfile.mkstemp(
                dir=str(self.path.parent), prefix=".config-", suffix=".tmp"
            )
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                json.dump(data, stream, ensure_ascii=False, indent=2)
            os.replace(temporary, self.path)
        except Exception:
            pass

    def pinned_for(self, flow: str) -> dict[str, dict]:
        return self.pinned if flow == "render" else self.capture_pinned

    def pin(
        self,
        key: str,
        name: str,
        exe: str,
        volume: float = 1.0,
        muted: bool = False,
        flow: str = "render",
    ) -> None:
        self.pinned_for(flow)[key] = {
            "name": name,
            "exe": exe,
            "volume": max(0.0, min(1.0, float(volume))),
            "muted": bool(muted),
        }

    def unpin(self, key: str, flow: str = "render") -> None:
        self.pinned_for(flow).pop(key, None)

    def hide(self, flow: str, key: str, name: str, exe: str) -> None:
        self.hidden.setdefault(flow, {})[key] = {
            "name": name,
            "exe": exe,
        }

    def unhide(self, flow: str, key: str) -> None:
        self.hidden.get(flow, {}).pop(key, None)

    def route(self, flow: str, key: str) -> dict | None:
        return self.routes.get(flow, {}).get(key)

    def set_route(
        self, flow: str, key: str, device_id: str, name: str = ""
    ) -> None:
        self.routes.setdefault(flow, {})[key] = {
            "device_id": device_id,
            "name": name,
        }

    def clear_route(self, flow: str, key: str) -> None:
        self.routes.get(flow, {}).pop(key, None)
