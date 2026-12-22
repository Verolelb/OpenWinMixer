"""OpenWinMixer — petites briques Windows (processus, noms, icônes)."""

from __future__ import annotations

import ctypes
import os
import re
import struct
import time
import zlib
from ctypes import wintypes
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32 = ctypes.WinDLL("user32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
version = ctypes.WinDLL("version", use_last_error=True)
try:
    dwmapi = ctypes.WinDLL("dwmapi", use_last_error=True)
except OSError:  # pragma: no cover - Windows sans DWM
    dwmapi = None

HICON = wintypes.HANDLE
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
DWMWA_CLOAKED = 14

WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

BROWSER_EXES = {
    "msedge.exe",
    "chrome.exe",
    "brave.exe",
    "firefox.exe",
    "opera.exe",
    "vivaldi.exe",
    "librewolf.exe",
}

ICON_DIR = Path(__file__).resolve().parent.parent / "assets" / "icons"

GENERIC_TITLES = {
    "new tab",
    "nouvel onglet",
    "start page",
    "page d'accueil",
    "untitled",
    "sans titre",
    "microsoft edge",
    "google chrome",
    "brave",
    "mozilla firefox",
    "opera",
    "vivaldi",
}

kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.QueryFullProcessImageNameW.argtypes = [
    wintypes.HANDLE,
    wintypes.DWORD,
    wintypes.LPWSTR,
    ctypes.POINTER(wintypes.DWORD),
]
kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowLongW.restype = ctypes.c_long
user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]

SM_CXICON = 11
SM_CYICON = 12
SM_CXSMICON = 49
SM_CYSMICON = 50
WM_SETICON = 0x0080
ICON_SMALL = 0
ICON_BIG = 1
GCLP_HICON = -14
GCLP_HICONSM = -34
IMAGE_ICON = 1
LR_LOADFROMFILE = 0x00000010
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_FRAMECHANGED = 0x0020

user32.LoadImageW.argtypes = [
    wintypes.HINSTANCE,
    wintypes.LPCWSTR,
    wintypes.UINT,
    ctypes.c_int,
    ctypes.c_int,
    wintypes.UINT,
]
user32.LoadImageW.restype = HICON
user32.SendMessageW.argtypes = [
    wintypes.HWND,
    wintypes.UINT,
    wintypes.WPARAM,
    wintypes.LPARAM,
]
user32.SendMessageW.restype = ctypes.c_ssize_t
user32.GetParent.argtypes = [wintypes.HWND]
user32.GetParent.restype = wintypes.HWND
user32.GetSystemMetrics.argtypes = [ctypes.c_int]
user32.GetSystemMetrics.restype = ctypes.c_int
user32.SetWindowPos.argtypes = [
    wintypes.HWND,
    wintypes.HWND,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    wintypes.UINT,
]
user32.SetWindowPos.restype = wintypes.BOOL
shell32.SetCurrentProcessExplicitAppUserModelID.argtypes = [wintypes.LPCWSTR]
shell32.SetCurrentProcessExplicitAppUserModelID.restype = ctypes.c_long
kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
kernel32.CreateMutexW.restype = wintypes.HANDLE
user32.RegisterWindowMessageW.argtypes = [wintypes.LPCWSTR]
user32.RegisterWindowMessageW.restype = wintypes.UINT
user32.PostMessageW.argtypes = [
    wintypes.HWND,
    wintypes.UINT,
    wintypes.WPARAM,
    wintypes.LPARAM,
]
user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
user32.FindWindowW.restype = wintypes.HWND
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetForegroundWindow.argtypes = [wintypes.HWND]

_set_class_icon = getattr(user32, "SetClassLongPtrW", None)
if _set_class_icon is not None:
    _set_class_icon.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
    _set_class_icon.restype = ctypes.c_ssize_t
else:  # Python 32 bits
    _set_class_icon = user32.SetClassLongW
    _set_class_icon.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
    _set_class_icon.restype = ctypes.c_long

shell32.ExtractIconExW.argtypes = [
    wintypes.LPCWSTR,
    ctypes.c_int,
    ctypes.POINTER(HICON),
    ctypes.POINTER(HICON),
    wintypes.UINT,
]
shell32.ExtractIconExW.restype = wintypes.UINT
user32.GetIconInfo.argtypes = [HICON, ctypes.c_void_p]
user32.DestroyIcon.argtypes = [HICON]
user32.GetDC.argtypes = [wintypes.HWND]
user32.GetDC.restype = wintypes.HDC
user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
gdi32.CreateCompatibleDC.restype = wintypes.HDC
gdi32.DeleteDC.argtypes = [wintypes.HDC]
gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
gdi32.GetObjectW.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p]

version.GetFileVersionInfoSizeW.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(wintypes.DWORD)]
version.GetFileVersionInfoSizeW.restype = wintypes.DWORD
version.GetFileVersionInfoW.argtypes = [
    wintypes.LPCWSTR,
    wintypes.DWORD,
    wintypes.DWORD,
    ctypes.c_void_p,
]
version.GetFileVersionInfoW.restype = wintypes.BOOL
version.VerQueryValueW.argtypes = [
    ctypes.c_void_p,
    wintypes.LPCWSTR,
    ctypes.POINTER(ctypes.c_void_p),
    ctypes.POINTER(wintypes.UINT),
]
version.VerQueryValueW.restype = wintypes.BOOL


class BITMAP(ctypes.Structure):
    _fields_ = [
        ("bmType", ctypes.c_long),
        ("bmWidth", ctypes.c_long),
        ("bmHeight", ctypes.c_long),
        ("bmWidthBytes", ctypes.c_long),
        ("bmPlanes", wintypes.WORD),
        ("bmBitsPixel", wintypes.WORD),
        ("bmBits", ctypes.c_void_p),
    ]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", ctypes.c_long),
        ("biHeight", ctypes.c_long),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", ctypes.c_long),
        ("biYPelsPerMeter", ctypes.c_long),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


class ICONINFO(ctypes.Structure):
    _fields_ = [
        ("fIcon", wintypes.BOOL),
        ("xHotspot", wintypes.DWORD),
        ("yHotspot", wintypes.DWORD),
        ("hbmMask", wintypes.HBITMAP),
        ("hbmColor", wintypes.HBITMAP),
    ]


@dataclass(slots=True)
class WindowApp:
    name: str
    exe: str
    title: str
    pid: int


def process_exe(pid: int) -> str:
    """Chemin complet de l'exécutable d'un processus ("" si inaccessible)."""
    if pid <= 0:
        return ""
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return ""
    try:
        size = wintypes.DWORD(1024)
        buffer = ctypes.create_unicode_buffer(size.value)
        if kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
            return buffer.value
        return ""
    finally:
        kernel32.CloseHandle(handle)


def _file_description(path: str) -> str:
    try:
        size = version.GetFileVersionInfoSizeW(path, None)
        if not size:
            return ""
        data = ctypes.create_string_buffer(size)
        if not version.GetFileVersionInfoW(path, 0, size, data):
            return ""
        block = ctypes.cast(data, ctypes.c_void_p)

        lang, codepage = 0x0409, 0x04B0
        pointer = ctypes.c_void_p()
        length = wintypes.UINT()
        if version.VerQueryValueW(
            block,
            "\\VarFileInfo\\Translation",
            ctypes.byref(pointer),
            ctypes.byref(length),
        ) and length.value >= 4 and pointer.value:
            translations = ctypes.cast(pointer, ctypes.POINTER(wintypes.WORD))
            lang, codepage = translations[0], translations[1]

        for pair in ((lang, codepage), (0x0409, 0x04B0), (0x040C, 0x04B0)):
            key = f"\\StringFileInfo\\{pair[0]:04x}{pair[1]:04x}\\FileDescription"
            pointer = ctypes.c_void_p()
            length = wintypes.UINT()
            if version.VerQueryValueW(
                block, key, ctypes.byref(pointer), ctypes.byref(length)
            ) and pointer.value:
                text = ctypes.wstring_at(pointer, length.value)
                text = text.split("\x00", 1)[0].strip()
                if text:
                    return text
    except Exception:
        return ""
    return ""


@lru_cache(maxsize=256)
def app_display_name(exe: str) -> str:
    """Nom lisible d'une application (description du fichier .exe sinon son nom)."""
    if not exe:
        return "Application"
    description = _file_description(exe)
    if description:
        return description
    stem = os.path.splitext(os.path.basename(exe))[0]
    return stem[:1].upper() + stem[1:] if stem else "Application"


def _clean_window_title(title: str) -> str:
    """« Reddit - The heart of the internet » -> « Reddit »."""
    text = " ".join(title.split())
    lower = text.casefold()
    for suffix in (
        " - microsoft edge",
        " - google chrome",
        " - brave",
        " - mozilla firefox",
        " - opera",
        " - vivaldi",
        " — mozilla firefox",
    ):
        if lower.endswith(suffix):
            text = text[: -len(suffix)].strip()
            lower = text.casefold()
            break
    if " and " in lower and "more page" in lower:
        text = text.split(" and ", 1)[0].strip()
    for separator in (" - ", " — ", " | "):
        if separator in text:
            head = text.split(separator, 1)[0].strip()
            if 2 <= len(head) <= 48:
                text = head
            break
    text = text.strip(" -*•·")
    if len(text) > 42:
        text = text[:41].rstrip() + "…"
    return text


def _window_app_name(exe: str, title: str) -> str:
    """Nom de la fenêtre : titre de page pour un navigateur, sinon nom du .exe."""
    base = app_display_name(exe)
    if os.path.basename(exe).lower() not in BROWSER_EXES:
        return base
    cleaned = _clean_window_title(title)
    if (
        cleaned
        and cleaned.casefold() not in GENERIC_TITLES
        and len(cleaned) <= 28
        and "_" not in cleaned
        and len(cleaned.split()) <= 5
    ):
        return cleaned
    return base


def _icon_slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (name or "").casefold()).strip("-")


@lru_cache(maxsize=128)
def bundled_icon_png(name: str) -> bytes | None:
    """Icône fournie avec OpenWinMixer (assets/icons/<nom>.png), sinon None."""
    slug = _icon_slug(name)
    if not slug:
        return None
    path = ICON_DIR / f"{slug}.png"
    try:
        return path.read_bytes() if path.is_file() else None
    except OSError:
        return None


def _app_icon_handle(exe: str) -> HICON:
    large = HICON()
    small = HICON()
    try:
        count = shell32.ExtractIconExW(
            exe, 0, ctypes.byref(large), ctypes.byref(small), 1
        )
    except Exception:
        return HICON()
    if count and large.value:
        if small.value:
            user32.DestroyIcon(small)
        return large
    if small.value:
        return small
    return HICON()


def _icon_rgba(hicon: HICON) -> tuple[bytes, int, int] | None:
    info = ICONINFO()
    if not user32.GetIconInfo(hicon, ctypes.byref(info)):
        return None
    try:
        if not info.hbmColor:
            return None
        bitmap = BITMAP()
        if not gdi32.GetObjectW(
            info.hbmColor, ctypes.sizeof(BITMAP), ctypes.byref(bitmap)
        ):
            return None
        width, height = int(bitmap.bmWidth), int(bitmap.bmHeight)
        if width <= 0 or height <= 0 or width > 512 or height > 512:
            return None

        screen = user32.GetDC(None)
        memory = gdi32.CreateCompatibleDC(screen)
        try:
            header = BITMAPINFO()
            header.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
            header.bmiHeader.biWidth = width
            header.bmiHeader.biHeight = -height
            header.bmiHeader.biPlanes = 1
            header.bmiHeader.biBitCount = 32
            header.bmiHeader.biCompression = 0  # BI_RGB

            buffer = ctypes.create_string_buffer(width * height * 4)
            gdi32.GetDIBits.argtypes = [
                wintypes.HDC,
                wintypes.HBITMAP,
                wintypes.UINT,
                wintypes.UINT,
                ctypes.c_void_p,
                ctypes.POINTER(BITMAPINFO),
                wintypes.UINT,
            ]
            gdi32.GetDIBits.restype = ctypes.c_int
            if not gdi32.GetDIBits(
                memory,
                info.hbmColor,
                0,
                height,
                buffer,
                ctypes.byref(header),
                0,
            ):
                return None

            pixels = bytearray(buffer.raw)
            has_alpha = any(pixels[index] for index in range(3, len(pixels), 4))

            mask = bytearray(width * height)
            if info.hbmMask:
                mask_header = BITMAPINFO()
                mask_header.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
                mask_header.bmiHeader.biWidth = width
                mask_header.bmiHeader.biHeight = -height
                mask_header.bmiHeader.biPlanes = 1
                mask_header.bmiHeader.biBitCount = 1
                mask_header.bmiHeader.biCompression = 0
                stride = ((width + 31) // 32) * 4
                mask_buffer = ctypes.create_string_buffer(stride * height)
                if gdi32.GetDIBits(
                    memory,
                    info.hbmMask,
                    0,
                    height,
                    mask_buffer,
                    ctypes.byref(mask_header),
                    0,
                ):
                    raw_mask = mask_buffer.raw
                    for y in range(height):
                        row = y * stride
                        for x in range(width):
                            if raw_mask[row + (x >> 3)] & (0x80 >> (x & 7)):
                                mask[y * width + x] = 1
                else:
                    mask = bytearray(width * height)

            for index in range(0, len(pixels), 4):
                blue, green, red, alpha = pixels[index : index + 4]
                masked = mask[index // 4]
                if masked:
                    alpha = 0
                elif not has_alpha:
                    alpha = 255
                pixels[index] = red
                pixels[index + 1] = green
                pixels[index + 2] = blue
                pixels[index + 3] = alpha
            return bytes(pixels), width, height
        finally:
            gdi32.DeleteDC(memory)
            user32.ReleaseDC(None, screen)
    finally:
        if info.hbmColor:
            gdi32.DeleteObject(info.hbmColor)
        if info.hbmMask:
            gdi32.DeleteObject(info.hbmMask)


def _png(rgba: bytes, width: int, height: int) -> bytes:
    stride = width * 4
    raw = bytearray()
    for y in range(height):
        raw.append(0)  # filtre PNG "None"
        raw += rgba[y * stride : (y + 1) * stride]

    def chunk(tag: bytes, payload: bytes) -> bytes:
        return (
            struct.pack(">I", len(payload))
            + tag
            + payload
            + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)
        )

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(
            b"IHDR",
            struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0),
        )
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )


SINGLE_INSTANCE_MUTEX = "Local\\OpenWinMixer.SingleInstance"
RESTORE_MESSAGE_NAME = "OpenWinMixer.RestoreWindow"
HWND_BROADCAST = 0xFFFF
SW_SHOW = 5
ERROR_ALREADY_EXISTS = 183
_single_instance_handle = None


def acquire_single_instance() -> bool:
    """Réserve l'instance unique. Faux si OpenWinMixer tourne déjà."""
    global _single_instance_handle
    handle = kernel32.CreateMutexW(None, False, SINGLE_INSTANCE_MUTEX)
    if not handle:
        return True
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        kernel32.CloseHandle(handle)
        return False
    _single_instance_handle = handle
    return True


def restore_existing_instance(title: str) -> None:
    """Demande à l'instance déjà lancée de réafficher sa fenêtre."""
    message = user32.RegisterWindowMessageW(RESTORE_MESSAGE_NAME)
    for _ in range(8):
        if message:
            user32.PostMessageW(HWND_BROADCAST, message, 0, 0)
        hwnd = user32.FindWindowW(None, title)
        if hwnd:
            user32.ShowWindow(hwnd, SW_SHOW)
            user32.SetForegroundWindow(hwnd)
            return
        time.sleep(0.25)


def set_app_user_model_id(app_id: str = "Verolelb.OpenWinMixer.Source") -> bool:
    """Identité Windows propre, pour que la barre des tâches n'utilise pas
    l'icône de pythonw.exe. À appeler avant de créer la fenêtre Tk.
    L'identifiant diffère de l'ancien « OpenWinMixer.Desktop », dont Windows
    avait mis l'icône Tk (plume) en cache."""
    try:
        return shell32.SetCurrentProcessExplicitAppUserModelID(app_id) == 0
    except Exception:
        return False


def load_icon_file(path, size: int = 0) -> HICON:
    if not path or not os.path.isfile(path):
        return HICON()
    if size <= 0:
        size = user32.GetSystemMetrics(SM_CXICON) or 32
    return user32.LoadImageW(
        None, str(path), IMAGE_ICON, size, size, LR_LOADFROMFILE
    )


def apply_app_icon(hwnd, path) -> list:
    """Pose le logo sur la fenêtre et sur sa classe de fenêtre : c'est
    l'icône que Windows utilise pour le bouton de la barre des tâches."""
    handles: list = []
    big = load_icon_file(path, user32.GetSystemMetrics(SM_CXICON) or 32)
    small = load_icon_file(path, user32.GetSystemMetrics(SM_CXSMICON) or 16)
    if big:
        user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, big)
        _set_class_icon(hwnd, GCLP_HICON, big)
        handles.append(big)
    if small:
        user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, small)
        _set_class_icon(hwnd, GCLP_HICONSM, small)
        handles.append(small)
    if handles:
        user32.SetWindowPos(
            hwnd,
            None,
            0,
            0,
            0,
            0,
            SWP_NOMOVE
            | SWP_NOSIZE
            | SWP_NOZORDER
            | SWP_NOACTIVATE
            | SWP_FRAMECHANGED,
        )
    return handles


def parent_window(hwnd):
    """Fenêtre native de haut niveau qui porte l'icône de la barre des tâches."""
    try:
        return user32.GetParent(hwnd) or hwnd
    except Exception:
        return hwnd


def free_app_icons(handles: list) -> None:
    for handle in handles:
        if handle:
            try:
                user32.DestroyIcon(handle)
            except Exception:
                pass
    handles.clear()


def app_icon_handle(exe: str):
    """HICON de l'application, à libérer avec DestroyIcon par l'appelant."""
    if not exe or not os.path.isfile(exe):
        return HICON()
    return _app_icon_handle(exe)


def extract_icon_png(exe: str) -> bytes | None:
    """Icône de l'application, encodée en PNG (None si indisponible)."""
    if not exe or not os.path.isfile(exe):
        return None
    hicon = _app_icon_handle(exe)
    if not hicon.value:
        return None
    try:
        rgba = _icon_rgba(hicon)
        if rgba is None:
            return None
        pixels, width, height = rgba
        return _png(pixels, width, height)
    except Exception:
        return None
    finally:
        user32.DestroyIcon(hicon)


def visible_apps() -> list[WindowApp]:
    """Applications ouvertes ayant une fenêtre visible (une entrée par .exe)."""
    found: dict[str, WindowApp] = {}
    current_pid = os.getpid()

    @WNDENUMPROC
    def callback(hwnd, _lparam):  # noqa: ANN001
        if not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return True
        if user32.GetWindowLongW(hwnd, GWL_EXSTYLE) & WS_EX_TOOLWINDOW:
            return True
        if dwmapi is not None:
            cloaked = wintypes.DWORD()
            try:
                if (
                    dwmapi.DwmGetWindowAttribute(
                        hwnd,
                        DWMWA_CLOAKED,
                        ctypes.byref(cloaked),
                        ctypes.sizeof(cloaked),
                    )
                    == 0
                    and cloaked.value
                ):
                    return True
            except Exception:
                pass

        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if not pid.value or pid.value == current_pid:
            return True
        exe = process_exe(pid.value)
        if not exe or not os.path.isabs(exe):
            return True
        exe_name = os.path.basename(exe).lower()
        if exe_name in {
            "explorer.exe",
            "applicationframehost.exe",
            "textinputhost.exe",
            "shellexperiencehost.exe",
            "startmenuexperiencehost.exe",
            "searchhost.exe",
            "lockapp.exe",
        }:
            return True

        title_buffer = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, title_buffer, length + 1)
        title = title_buffer.value.strip()
        if not title:
            return True

        # Une entrée par fenêtre : « Reddit » (msedge.exe) et « Microsoft Edge »
        # ne se masquent plus l'un l'autre.
        key = (exe.lower(), title.casefold())
        if key in found:
            return True
        found[key] = WindowApp(
            name=_window_app_name(exe, title),
            exe=exe,
            title=title,
            pid=pid.value,
        )
        return True

    try:
        user32.EnumWindows(callback, 0)
    except Exception:
        pass
    return sorted(found.values(), key=lambda app: app.name.casefold())
