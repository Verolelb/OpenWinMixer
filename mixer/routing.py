"""Routage audio par application (Windows 10 1803+ / Windows 11).

Utilise ``Windows.Media.Internal.AudioPolicyConfig`` : la même voie que la
page Windows « Mélangeur de volume » et que SoundVolumeView. Chaque application
garde un périphérique de sortie et un périphérique d'entrée persistants, sans
toucher aux réglages globaux de Windows.
"""

from __future__ import annotations

import ctypes
import sys
from functools import lru_cache

from comtypes import GUID

POLICY_CONFIG_CLASS = "Windows.Media.Internal.AudioPolicyConfig"
IID_21H2 = GUID("{ab3d4648-e242-459f-b02f-541c70306324}")
IID_DOWNLEVEL = GUID("{2a59116d-6c4f-45e0-a74f-707e3fef9258}")

INDEX_RELEASE = 2
INDEX_SET_ENDPOINT = 25
INDEX_GET_ENDPOINT = 26

MIN_BUILD = 17134
BUILD_21H2 = 21390

POLICY_CONFIG_CLASS_ID = GUID("{870af99c-171d-4f9e-af0d-e63df40c2bc9}")
IID_POLICY_CONFIG = GUID("{f8679f50-850a-41cf-9c72-430f290290c8}")
INDEX_SET_DEFAULT_ENDPOINT = 13

HR_NOT_FOUND = -2147023728  # 0x80070490 : aucune route enregistrée

MMDEVAPI_TOKEN = r"\\?\SWD#MMDEVAPI#"
DEVINTERFACE_RENDER = "#{e6327cad-dcec-4949-ae8a-991e976a79d2}"
DEVINTERFACE_CAPTURE = "#{2eef81be-33fa-4800-9670-1cd474972c3f}"

ROLES = (0, 1, 2)  # Console, Multimédia, Communications


class RoutingError(RuntimeError):
    """Le routage par application a échoué."""


def _hr(hr: int) -> str:
    return f"0x{hr & 0xFFFFFFFF:08X}"


@lru_cache(maxsize=1)
def _api():
    combase = ctypes.WinDLL("combase")

    create = combase.WindowsCreateString
    create.argtypes = [
        ctypes.c_wchar_p,
        ctypes.c_uint32,
        ctypes.POINTER(ctypes.c_void_p),
    ]
    create.restype = ctypes.c_long

    delete = combase.WindowsDeleteString
    delete.argtypes = [ctypes.c_void_p]
    delete.restype = ctypes.c_long

    buffer = combase.WindowsGetStringRawBuffer
    buffer.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
    buffer.restype = ctypes.c_wchar_p

    factory = combase.RoGetActivationFactory
    factory.argtypes = [
        ctypes.c_void_p,
        ctypes.POINTER(GUID),
        ctypes.POINTER(ctypes.c_void_p),
    ]
    factory.restype = ctypes.c_long

    try:
        combase.RoInitialize(0)
    except Exception:
        pass

    return create, delete, buffer, factory


def _iid() -> GUID:
    return IID_21H2 if sys.getwindowsversion().build >= BUILD_21H2 else IID_DOWNLEVEL


def _prototype(*argtypes):
    return ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *argtypes)


def _release(pointer) -> None:
    try:
        vtable = ctypes.cast(
            pointer, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))
        ).contents
        release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(
            vtable[INDEX_RELEASE]
        )
        release(pointer)
    except Exception:
        pass


def _open():
    create, _delete, _buffer, factory = _api()
    name = ctypes.c_void_p()
    hr = int(
        create(POLICY_CONFIG_CLASS, len(POLICY_CONFIG_CLASS), ctypes.byref(name))
    )
    if hr < 0:
        raise RoutingError(f"WindowsCreateString {_hr(hr)}")
    try:
        iid = _iid()
        pointer = ctypes.c_void_p()
        hr = int(factory(name, ctypes.byref(iid), ctypes.byref(pointer)))
        if hr < 0 or not pointer:
            raise RoutingError(f"RoGetActivationFactory {_hr(hr)}")
        return pointer
    finally:
        _delete(name)


def available() -> bool:
    """Vrai si Windows accepte la route audio par application."""
    if sys.platform != "win32":
        return False
    try:
        if sys.getwindowsversion().build < MIN_BUILD:
            return False
    except Exception:
        return False
    try:
        _release(_open())
        return True
    except Exception:
        return False


def pack_device_id(device_id: str, flow: str) -> str:
    suffix = DEVINTERFACE_CAPTURE if flow == "capture" else DEVINTERFACE_RENDER
    return f"{MMDEVAPI_TOKEN}{device_id}{suffix}"


def unpack_device_id(packed: str | None) -> str | None:
    if not packed:
        return None
    value = packed
    if value.startswith(MMDEVAPI_TOKEN):
        value = value[len(MMDEVAPI_TOKEN) :]
    for suffix in (DEVINTERFACE_RENDER, DEVINTERFACE_CAPTURE):
        if value.endswith(suffix):
            value = value[: -len(suffix)]
            break
    return value or None


def set_endpoint(pids, flow: str, device_id: str | None) -> int:
    """Applique un périphérique aux processus donnés. Renvoie le nombre d'échecs."""
    pids = [int(pid) for pid in pids if pid]
    if not pids:
        return len(pids)
    create, delete, _buffer, _factory = _api()
    packed = pack_device_id(device_id, flow) if device_id else None
    flow_value = 1 if flow == "capture" else 0
    pointer = _open()
    failures = 0
    try:
        vtable = ctypes.cast(
            pointer, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))
        ).contents
        call = _prototype(
            ctypes.c_uint32, ctypes.c_int, ctypes.c_int, ctypes.c_void_p
        )(vtable[INDEX_SET_ENDPOINT])
        for pid in pids:
            for role in ROLES:
                handle = ctypes.c_void_p()
                if packed:
                    hr = int(create(packed, len(packed), ctypes.byref(handle)))
                    if hr < 0:
                        failures += 1
                        continue
                try:
                    result = int(call(pointer, pid, flow_value, role, handle))
                finally:
                    if handle:
                        delete(handle)
                if result < 0:
                    failures += 1
    finally:
        _release(pointer)
    return failures


def set_default_endpoint(device_id: str) -> bool:
    """Définit le périphérique par défaut de Windows (rôles 0, 1 et 2)."""
    if not device_id or sys.platform != "win32":
        return False
    try:
        ole32 = ctypes.WinDLL("ole32")
        ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        ole32.CoInitializeEx.restype = ctypes.c_long
        ole32.CoCreateInstance.argtypes = [
            ctypes.POINTER(GUID),
            ctypes.c_void_p,
            ctypes.c_uint32,
            ctypes.POINTER(GUID),
            ctypes.POINTER(ctypes.c_void_p),
        ]
        ole32.CoCreateInstance.restype = ctypes.c_long
        try:
            ole32.CoInitializeEx(None, 0)
        except Exception:
            pass
        pointer = ctypes.c_void_p()
        hr = int(
            ole32.CoCreateInstance(
                ctypes.byref(POLICY_CONFIG_CLASS_ID),
                None,
                23,  # CLSCTX_ALL
                ctypes.byref(IID_POLICY_CONFIG),
                ctypes.byref(pointer),
            )
        )
        if hr < 0 or not pointer:
            return False
        try:
            vtable = ctypes.cast(
                pointer, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))
            ).contents
            call = _prototype(ctypes.c_wchar_p, ctypes.c_int)(
                vtable[INDEX_SET_DEFAULT_ENDPOINT]
            )
            failures = 0
            for role in ROLES:
                if int(call(pointer, device_id, role)) < 0:
                    failures += 1
            return failures == 0
        finally:
            _release(pointer)
    except Exception:
        return False


def get_endpoint(pid: int, flow: str) -> str | None:
    """Périphérique enregistré pour un processus, ou None si c'est le défaut."""
    if not pid:
        return None
    _create, delete, buffer, _factory = _api()
    flow_value = 1 if flow == "capture" else 0
    pointer = _open()
    try:
        vtable = ctypes.cast(
            pointer, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))
        ).contents
        call = _prototype(
            ctypes.c_uint32,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_void_p),
        )(vtable[INDEX_GET_ENDPOINT])
        handle = ctypes.c_void_p()
        result = int(
            call(pointer, int(pid), flow_value, 1, ctypes.byref(handle))
        )
        if result == HR_NOT_FOUND:
            return None
        if result < 0:
            return None
        if not handle:
            return None
        try:
            length = ctypes.c_uint32()
            raw = buffer(handle, ctypes.byref(length))
            text = ctypes.wstring_at(raw, length.value) if raw else None
        finally:
            delete(handle)
    finally:
        _release(pointer)
    return unpack_device_id(text)
