"""Sessions audio Windows (WASAPI) : toutes les sorties, tous les volumes."""

from __future__ import annotations

import threading
import time
from collections import defaultdict
from dataclasses import dataclass, field

import comtypes  # noqa: F401  (initialise COM dans le thread principal)
from comtypes import COMObject
from pycaw.api.audioclient import ISimpleAudioVolume
from pycaw.api.audiopolicy import IAudioSessionControl2, IAudioSessionNotification
from pycaw.api.endpointvolume import IAudioMeterInformation
from pycaw.constants import DEVICE_STATE, EDataFlow
from pycaw.utils import AudioUtilities

from . import routing
from .config import Config
from .i18n import tr
from .wininfo import app_display_name, process_exe

SYSTEM_KEY = "system:sounds"
ALL_DEVICES = "__all__"
FLOW_RENDER = "render"
FLOW_CAPTURE = "capture"


@dataclass
class SessionHandle:
    """Une session audio concrète (un flux d'une application sur une sortie)."""

    ctl: object
    volume: object
    device_id: str
    device_name: str
    pid: int
    exe: str
    display_name: str
    icon_path: str
    state: int
    is_system: bool
    key: str
    name: str
    volume_value: float
    muted: bool
    meter: object | None = field(default=None, repr=False)

    def peak(self) -> float:
        try:
            if self.meter is None:
                self.meter = self.ctl.QueryInterface(IAudioMeterInformation)
            value = float(self.meter.GetPeakValue())
            if value != value:  # NaN
                return 0.0
            return max(0.0, min(1.0, value))
        except Exception:
            return 0.0


@dataclass
class Channel:
    """Une tranche de la table de mixage (application, éventuellement multi-sorties)."""

    key: str
    name: str
    exe: str
    is_system: bool
    handles: list[SessionHandle]
    volume: float
    muted: bool
    active: bool
    pinned: bool
    device_names: tuple[str, ...]
    pids: tuple[int, ...]
    route_device_id: str | None = None
    route_device_name: str = ""
    default_device_name: str = ""

    @property
    def has_session(self) -> bool:
        return bool(self.handles)

    @property
    def session_count(self) -> int:
        return len(self.handles)


class _SessionNotification(COMObject):
    """Callback Windows appelé dès qu'une application crée une session audio."""

    _com_interfaces_ = (IAudioSessionNotification,)

    def __init__(self, event: threading.Event) -> None:
        super().__init__()
        self._event = event

    def OnSessionCreated(self, new_session):  # noqa: N802 (nom COM)
        try:
            self._event.set()
        except Exception:
            pass
        return 0


class SessionWatcher:
    """Signale immédiatement toute nouvelle session audio (sortie ou entrée).

    Les notifications COM tournent dans un thread MTA dédié : le thread Tk
    garde son appartement STA.
    """

    def __init__(self) -> None:
        self.event = threading.Event()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(
            target=self._run, name="OpenWinMixerAudioWatch", daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def _run(self) -> None:
        keep: list[tuple[object, object]] = []
        try:
            comtypes.CoInitializeEx(comtypes.COINIT_MULTITHREADED)
        except Exception:
            pass
        try:
            for flow in (EDataFlow.eRender.value, EDataFlow.eCapture.value):
                try:
                    devices = AudioUtilities.GetAllDevices(
                        data_flow=flow,
                        device_state=DEVICE_STATE.ACTIVE.value,
                    )
                except Exception:
                    continue
                for device in devices:
                    try:
                        manager = device.AudioSessionManager
                        notification = _SessionNotification(self.event)
                        manager.RegisterSessionNotification(notification)
                        manager.GetSessionEnumerator()
                        keep.append((manager, notification))
                    except Exception:
                        continue
            while not self._stop.wait(0.5):
                pass
        finally:
            for manager, notification in keep:
                try:
                    manager.UnregisterSessionNotification(notification)
                except Exception:
                    pass
            keep.clear()
            try:
                comtypes.CoUninitialize()
            except Exception:
                pass


class AudioBackend:
    """Énumère et pilote les sessions audio de toutes les sorties actives."""

    def __init__(self, config: Config) -> None:
        self.config = config
        self.flow = FLOW_RENDER
        self.last_error = ""
        self._open_apps: dict[str, tuple[str, str, int]] = {}
        self._pending: dict[str, dict[str, list]] = {
            FLOW_RENDER: {},
            FLOW_CAPTURE: {},
        }
        self._devices: dict[str, list] = {
            FLOW_RENDER: [],
            FLOW_CAPTURE: [],
        }
        self._device_by_id: dict[str, dict[str, object]] = {
            FLOW_RENDER: {},
            FLOW_CAPTURE: {},
        }
        self._scan_at = {FLOW_RENDER: 0.0, FLOW_CAPTURE: 0.0}
        self._all_handles: dict[str, list[SessionHandle]] = {}
        self._channels: dict[str, Channel] = {}
        self._restored: set[tuple[str, int, str]] = set()
        self._name_cache: dict[str, str] = {}
        self._route_cache: dict[tuple[str, str], tuple[float, str | None, str]] = {}
        try:
            comtypes.CoInitialize()
        except Exception:
            pass
        try:
            self.routing_available = routing.available()
        except Exception:
            self.routing_available = False
        self.scan_devices(FLOW_RENDER)
        self.scan_devices(FLOW_CAPTURE)
        self.last_error = ""

    @property
    def devices(self) -> list:
        return self._devices[self.flow]

    # ------------------------------------------------------------------ périphériques
    def scan_devices(self, flow: str | None = None) -> list:
        flow = flow or self.flow
        data_flow = (
            EDataFlow.eRender.value
            if flow == FLOW_RENDER
            else EDataFlow.eCapture.value
        )
        try:
            devices = AudioUtilities.GetAllDevices(
                data_flow=data_flow,
                device_state=DEVICE_STATE.ACTIVE.value,
            )
        except Exception as exc:
            if flow == self.flow:
                self.last_error = tr(
                    "Périphériques audio illisibles ({error})", error=exc
                )
            return self._devices[flow]
        self._devices[flow] = [
            d for d in devices if getattr(d, "FriendlyName", "")
        ]
        self._device_by_id[flow] = {
            d.id: d for d in self._devices[flow]
        }
        self._scan_at[flow] = time.monotonic()
        if flow == self.flow:
            self.last_error = ""
        return self._devices[flow]

    def set_flow(self, flow: str) -> None:
        if flow == self.flow:
            return
        self.flow = flow
        self._all_handles = {}
        self._channels = {}
        self._restored = set()
        self.last_error = ""

    def default_device_id(self, flow: str | None = None) -> str | None:
        flow = flow or self.flow
        try:
            if flow == FLOW_CAPTURE:
                return AudioUtilities.GetMicrophone().GetId()
            return AudioUtilities.GetSpeakers().id
        except Exception:
            devices = self._devices[flow]
            return devices[0].id if devices else None

    def master(self, device_id: str) -> tuple[float, bool] | None:
        device = self._device_by_id[self.flow].get(device_id)
        if device is None:
            return None
        try:
            endpoint = device.EndpointVolume
            return (
                float(endpoint.GetMasterVolumeLevelScalar()),
                bool(endpoint.GetMute()),
            )
        except Exception:
            return None

    def set_master(
        self,
        device_id: str,
        volume: float | None = None,
        muted: bool | None = None,
    ) -> None:
        device = self._device_by_id[self.flow].get(device_id)
        if device is None:
            return
        try:
            endpoint = device.EndpointVolume
            if volume is not None:
                endpoint.SetMasterVolumeLevelScalar(
                    max(0.0, min(1.0, float(volume))), None
                )
            if muted is not None:
                endpoint.SetMute(bool(muted), None)
        except Exception:
            pass

    # ------------------------------------------------------------------ routage par app
    def device_name(self, flow: str, device_id: str | None) -> str:
        if not device_id:
            return ""
        for device in self._devices.get(flow, []):
            if device.id == device_id:
                return getattr(device, "FriendlyName", "") or ""
        for entry in self.config.routes.get(flow, {}).values():
            if entry.get("device_id") == device_id:
                return str(entry.get("name") or "")
        return ""

    def route_state(
        self, key: str, flow: str | None = None
    ) -> tuple[str | None, str]:
        """Périphérique choisi pour cette application : (identifiant, nom)."""
        flow = flow or self.flow
        cached = self._route_cache.get((key, flow))
        now = time.monotonic()
        if cached is not None and now - cached[0] < 3.0:
            return cached[1], cached[2]

        device_id: str | None = None
        pids = [handle.pid for handle in self._all_handles.get(key, []) if handle.pid]
        if pids and self.routing_available:
            try:
                device_id = routing.get_endpoint(pids[0], flow)
            except Exception:
                device_id = None
        elif not pids:
            entry = self.config.route(flow, key)
            if entry:
                device_id = str(entry.get("device_id") or "") or None

        name = self.device_name(flow, device_id)
        if device_id and not name:
            name = device_id
        self._route_cache[(key, flow)] = (now, device_id, name)
        return device_id, name

    def set_default_device(self, device_id: str) -> str:
        """Définit la sortie par défaut de Windows. Renvoie un message d'erreur."""
        if self.flow != FLOW_RENDER:
            return ""
        if device_id not in self._device_by_id[FLOW_RENDER]:
            return tr("Périphérique introuvable.")
        if not routing.set_default_endpoint(device_id):
            return tr("Impossible de définir la sortie par défaut de Windows.")
        self._route_cache.clear()
        return ""

    def set_app_route(
        self,
        key: str,
        flow: str,
        device_id: str | None,
        device_name: str = "",
    ) -> str:
        """Route une application vers un périphérique. Renvoie un message d'erreur."""
        if not self.routing_available:
            return tr(
                "Le choix du périphérique par application demande "
                "Windows 10 1803 ou plus récent."
            )
        pids = sorted(
            {handle.pid for handle in self._all_handles.get(key, []) if handle.pid}
        )
        if not pids:
            channel = self.get_channel(key)
            if channel is not None:
                pids = list(channel.pids)
        if not pids:
            return tr("Lancez l'application pour changer son périphérique.")
        try:
            failures = routing.set_endpoint(pids, flow, device_id)
        except Exception as exc:
            return tr("Routage impossible : {error}", error=exc)
        self._route_cache.pop((key, flow), None)
        if device_id:
            self.config.set_route(
                flow,
                key,
                device_id,
                device_name or self.device_name(flow, device_id),
            )
        else:
            self.config.clear_route(flow, key)
        self.config.save()
        if failures:
            return tr(
                "Certaines sessions refusent le changement : "
                "relancez la lecture de l'application."
            )
        return ""

    # ------------------------------------------------------------------ sessions
    def set_open_apps(self, apps) -> None:
        """Applications actuellement ouvertes (fenêtre visible, exe, pid)."""
        opened: dict[str, tuple[str, str, int]] = {}
        for app in apps:
            exe = str(getattr(app, "exe", "") or "").strip()
            if not exe:
                continue
            key = exe.lower()
            if key in opened:
                continue
            try:
                pid = int(getattr(app, "pid", 0) or 0)
            except (TypeError, ValueError):
                pid = 0
            opened[key] = (app_display_name(exe), exe, pid)
        self._open_apps = opened

    def refresh(
        self,
        device_filter: str = ALL_DEVICES,
        flow: str | None = None,
    ) -> None:
        if flow is not None and flow != self.flow:
            self.set_flow(flow)
        if (
            not self.devices
            or time.monotonic() - self._scan_at[self.flow] > 15
        ):
            self.scan_devices(self.flow)

        handles: dict[str, list[SessionHandle]] = defaultdict(list)
        for device in list(self.devices):
            try:
                manager = device.AudioSessionManager
                enumerator = manager.GetSessionEnumerator()
                count = enumerator.GetCount()
            except Exception:
                continue
            for index in range(count):
                handle = self._read_session(enumerator, index, device)
                if handle is not None:
                    handles[handle.key].append(handle)

        self._all_handles = dict(handles)
        pinned_map = self.config.pinned_for(self.flow)
        live = {
            (handle.key, handle.pid, handle.device_id)
            for group in self._all_handles.values()
            for handle in group
        }
        self._restored &= live
        self._restore_pinned(pinned_map)
        self._restore_pending()
        for key, entry in pinned_map.items():
            group = self._all_handles.get(key)
            if not group:
                continue
            if self.flow == FLOW_CAPTURE:
                group = [h for h in group if not h.is_system]
                if not group:
                    continue
            entry["volume"] = max(h.volume_value for h in group)
            entry["muted"] = all(h.muted for h in group)

        filtered: dict[str, list[SessionHandle]] = {}
        for key, group in self._all_handles.items():
            if device_filter == ALL_DEVICES:
                filtered[key] = list(group)
            else:
                kept = [h for h in group if h.device_id == device_filter]
                if kept:
                    filtered[key] = kept
        self._build_channels(filtered)

    def _app_name(self, exe: str, display_name: str, pid: int) -> str:
        if exe:
            cached = self._name_cache.get(exe)
            if cached:
                return cached
            name = app_display_name(exe)
            self._name_cache[exe] = name
            return name
        if display_name and not display_name.startswith("@"):
            return display_name
        return tr("Processus {pid}", pid=pid)

    def _read_session(self, enumerator, index: int, device) -> SessionHandle | None:
        try:
            ctl = enumerator.GetSession(index)
            if ctl is None:
                return None
            ctl2 = ctl.QueryInterface(IAudioSessionControl2)
            if ctl2 is None:
                return None
            pid = int(ctl2.GetProcessId() or 0)
            try:
                display_name = ctl2.GetDisplayName() or ""
            except Exception:
                display_name = ""
            try:
                icon_path = ctl2.GetIconPath() or ""
            except Exception:
                icon_path = ""
            is_system = pid == 0
            exe = "" if is_system else process_exe(pid)
            volume = ctl2.QueryInterface(ISimpleAudioVolume)
            value = float(volume.GetMasterVolume())
            muted = bool(volume.GetMute())
            state = int(ctl2.GetState())
            key = (
                SYSTEM_KEY
                if is_system
                else (exe.lower() if exe else f"pid:{pid}")
            )
            return SessionHandle(
                ctl=ctl2,
                volume=volume,
                device_id=device.id,
                device_name=getattr(device, "FriendlyName", ""),
                pid=pid,
                exe=exe,
                display_name=display_name,
                icon_path=icon_path,
                state=state,
                is_system=is_system,
                key=key,
                name=(
                    tr("Sons système")
                    if is_system
                    else self._app_name(exe, display_name, pid)
                ),
                volume_value=value,
                muted=muted,
            )
        except Exception:
            return None

    def _restore_pinned(self, pinned_map: dict[str, dict]) -> None:
        for key, group in self._all_handles.items():
            entry = pinned_map.get(key)
            if not entry:
                continue
            volume = max(0.0, min(1.0, float(entry.get("volume", 1.0))))
            muted = bool(entry.get("muted", False))
            for handle in group:
                marker = (key, handle.pid, handle.device_id)
                if marker in self._restored:
                    continue
                try:
                    handle.volume.SetMasterVolume(volume, None)
                    handle.volume.SetMute(muted, None)
                    handle.volume_value = volume
                    handle.muted = muted
                except Exception:
                    pass
                self._restored.add(marker)

    def _restore_pending(self) -> None:
        """Applique le volume réglé avant l'arrivée de la session audio."""
        pending = self._pending.get(self.flow, {})
        if not pending:
            return
        pinned_map = self.config.pinned_for(self.flow)
        for key in list(pending):
            if key in pinned_map:
                pending.pop(key, None)
                continue
            group = self._all_handles.get(key)
            if not group:
                continue
            volume, muted = pending.pop(key)
            volume = max(0.0, min(1.0, float(volume)))
            for handle in group:
                marker = (key, handle.pid, handle.device_id)
                if marker in self._restored:
                    continue
                try:
                    handle.volume.SetMasterVolume(volume, None)
                    handle.volume.SetMute(bool(muted), None)
                    handle.volume_value = volume
                    handle.muted = bool(muted)
                except Exception:
                    pass
                self._restored.add(marker)

    def _build_channels(self, filtered: dict[str, list[SessionHandle]]) -> None:
        channels: dict[str, Channel] = {}
        default_name = self.device_name(
            self.flow, self.default_device_id(self.flow)
        )
        pinned_map = self.config.pinned_for(self.flow)
        hidden = self.config.hidden.get(self.flow, {})
        for key, group in filtered.items():
            if key in hidden:
                continue
            first = group[0]
            entry = pinned_map.get(key)
            display_name = first.name
            if entry is not None and entry.get("name"):
                display_name = str(entry["name"])
            route_id, route_name = self.route_state(key, self.flow)
            channels[key] = Channel(
                key=key,
                name=display_name,
                exe=first.exe,
                is_system=first.is_system,
                handles=list(group),
                volume=max((h.volume_value for h in group), default=1.0),
                muted=all(h.muted for h in group),
                active=any(h.state == 1 for h in group),
                pinned=key in pinned_map,
                device_names=tuple(sorted({h.device_name for h in group})),
                pids=tuple(sorted({h.pid for h in group if h.pid})),
                route_device_id=route_id,
                route_device_name=route_name,
                default_device_name="" if route_id else default_name,
            )
        self._add_pending_channels(channels, pinned_map, hidden, default_name)
        self._channels = channels

    def _add_pending_channels(
        self,
        channels: dict[str, Channel],
        pinned_map: dict[str, dict],
        hidden: dict[str, dict],
        default_name: str,
    ) -> None:
        """Ajoute les applications ouvertes mais encore silencieuses."""
        if not self._open_apps:
            return
        pending = self._pending.get(self.flow, {})
        for key, (name, exe, pid) in self._open_apps.items():
            if key in channels or key in hidden or key in pinned_map:
                continue
            if key in self._all_handles:
                continue
            stored = pending.get(key)
            volume = float(stored[0]) if stored else 1.0
            muted = bool(stored[1]) if stored else False
            route_id, route_name = self.route_state(key, self.flow)
            channels[key] = Channel(
                key=key,
                name=name,
                exe=exe,
                is_system=False,
                handles=[],
                volume=max(0.0, min(1.0, volume)),
                muted=muted,
                active=False,
                pinned=False,
                device_names=(),
                pids=(pid,) if pid else (),
                route_device_id=route_id,
                route_device_name=route_name,
                default_device_name="" if route_id else default_name,
            )

    # ------------------------------------------------------------------ actions
    def set_volume(self, key: str, value: float) -> None:
        value = max(0.0, min(1.0, float(value)))
        handles = self._all_handles.get(key, [])
        for handle in handles:
            try:
                handle.volume.SetMasterVolume(value, None)
                handle.volume_value = value
                self._restored.add((key, handle.pid, handle.device_id))
            except Exception:
                pass
        channel = self._channels.get(key)
        if channel is not None:
            channel.volume = value
        entry = self.config.pinned_for(self.flow).get(key)
        if entry is not None:
            entry["volume"] = value
        elif not handles:
            # Application ouverte mais encore silencieuse : on garde le volume
            # choisi pour l'appliquer dès que sa session audio apparaît.
            pending = self._pending.setdefault(self.flow, {})
            muted = (
                bool(pending[key][1])
                if key in pending
                else bool(channel.muted if channel else False)
            )
            pending[key] = [value, muted]

    def set_mute(self, key: str, muted: bool) -> None:
        handles = self._all_handles.get(key, [])
        for handle in handles:
            try:
                handle.volume.SetMute(bool(muted), None)
                handle.muted = bool(muted)
                self._restored.add((key, handle.pid, handle.device_id))
            except Exception:
                pass
        channel = self._channels.get(key)
        if channel is not None:
            channel.muted = bool(muted)
        entry = self.config.pinned_for(self.flow).get(key)
        if entry is not None:
            entry["muted"] = bool(muted)
        elif not handles:
            pending = self._pending.setdefault(self.flow, {})
            volume = (
                float(pending[key][0])
                if key in pending
                else float(channel.volume if channel else 1.0)
            )
            pending[key] = [volume, bool(muted)]

    def peak(self, key: str) -> float:
        best = 0.0
        for handle in self._all_handles.get(key, []):
            best = max(best, handle.peak())
        return best

    # ------------------------------------------------------------------ lecture
    def channels(self) -> list[Channel]:
        """Tranches actives + applications épinglées en attente de son."""
        hidden = self.config.hidden.get(self.flow, {})
        if self.flow == FLOW_CAPTURE:
            result = [
                c
                for c in self._channels.values()
                if not c.is_system and c.key not in hidden
            ]
        else:
            result = [
                c for c in self._channels.values() if c.key not in hidden
            ]
        known = {c.key for c in result}
        pinned_map = self.config.pinned_for(self.flow)
        for key, entry in pinned_map.items():
            if key in known or key in hidden or key == SYSTEM_KEY:
                continue
            group = self._all_handles.get(key, [])
            if group:
                if self.flow == FLOW_CAPTURE:
                    group = [h for h in group if not h.is_system]
                if group:
                    volume = max(h.volume_value for h in group)
                    muted = all(h.muted for h in group)
                    active = any(h.state == 1 for h in group)
                    devices = tuple(sorted({h.device_name for h in group}))
                    pids = tuple(sorted({h.pid for h in group if h.pid}))
                else:
                    group = []
            if not group:
                volume = max(
                    0.0, min(1.0, float(entry.get("volume", 1.0)))
                )
                muted = bool(entry.get("muted", False))
                active = False
                devices = ()
                pids = ()
            route_id, route_name = self.route_state(key, self.flow)
            default_name = (
                ""
                if route_id
                else self.device_name(
                    self.flow, self.default_device_id(self.flow)
                )
            )
            result.append(
                Channel(
                    key=key,
                    name=str(entry.get("name") or key),
                    exe=str(entry.get("exe") or ""),
                    is_system=False,
                    handles=[],
                    volume=volume,
                    muted=muted,
                    active=active,
                    pinned=True,
                    device_names=devices,
                    pids=pids,
                    route_device_id=route_id,
                    route_device_name=route_name,
                    default_device_name=default_name,
                )
            )
        return result

    def get_channel(self, key: str) -> Channel | None:
        if key in self._channels:
            return self._channels[key]
        group = self._all_handles.get(key)
        if group:
            first = group[0]
            route_id, route_name = self.route_state(key, self.flow)
            default_name = (
                ""
                if route_id
                else self.device_name(
                    self.flow, self.default_device_id(self.flow)
                )
            )
            return Channel(
                key=key,
                name=first.name,
                exe=first.exe,
                is_system=first.is_system,
                handles=list(group),
                volume=max(h.volume_value for h in group),
                muted=all(h.muted for h in group),
                active=any(h.state == 1 for h in group),
                pinned=key in self.config.pinned_for(self.flow),
                device_names=tuple(
                    sorted({h.device_name for h in group})
                ),
                pids=tuple(sorted({h.pid for h in group if h.pid})),
                route_device_id=route_id,
                route_device_name=route_name,
                default_device_name=default_name,
            )
        for channel in self.channels():
            if channel.key == key:
                return channel
        return None

    @property
    def session_count(self) -> int:
        if self.flow == FLOW_CAPTURE:
            return sum(
                1
                for group in self._all_handles.values()
                for handle in group
                if not handle.is_system
            )
        return sum(len(group) for group in self._all_handles.values())

    @property
    def active_session_count(self) -> int:
        return sum(
            1
            for group in self._all_handles.values()
            for handle in group
            if handle.state == 1 and not (self.flow == FLOW_CAPTURE and handle.is_system)
        )
