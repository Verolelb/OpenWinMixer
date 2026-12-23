"""Icône de la zone de notification Windows, sans dépendance externe."""

from __future__ import annotations

import ctypes
import os
from collections import deque
from ctypes import wintypes

from .i18n import tr
from .wininfo import RESTORE_MESSAGE_NAME, app_icon_handle

user32 = ctypes.WinDLL("user32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

WM_NULL = 0x0000
WM_LBUTTONUP = 0x0202
WM_LBUTTONDBLCLK = 0x0203
WM_RBUTTONUP = 0x0205
WM_USER = 0x0400
WM_TRAYICON = WM_USER + 20
NIN_SELECT = WM_USER

NIM_ADD = 0
NIM_MODIFY = 1
NIM_DELETE = 2
NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004
IMAGE_ICON = 1
LR_LOADFROMFILE = 0x00000010
SM_CXSMICON = 49
SM_CYSMICON = 50

TPM_LEFTALIGN = 0x0000
TPM_RIGHTBUTTON = 0x0002
TPM_RETURNCMD = 0x0100
MF_STRING = 0x00000000
MF_SEPARATOR = 0x00000800

ID_OPEN = 1001
ID_QUIT = 1002
ID_MINI = 1003

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(
    LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
)


class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("hWnd", wintypes.HWND),
        ("uID", wintypes.UINT),
        ("uFlags", wintypes.UINT),
        ("uCallbackMessage", wintypes.UINT),
        ("hIcon", wintypes.HANDLE),
        ("szTip", wintypes.WCHAR * 128),
        ("dwState", wintypes.DWORD),
        ("dwStateMask", wintypes.DWORD),
        ("szInfo", wintypes.WCHAR * 256),
        ("uVersion", wintypes.UINT),
        ("szInfoTitle", wintypes.WCHAR * 64),
        ("dwInfoFlags", wintypes.DWORD),
        ("guidItem", GUID),
        ("hBalloonIcon", wintypes.HANDLE),
    ]


class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HANDLE),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HANDLE),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
    ]


kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE
user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
user32.RegisterClassW.restype = wintypes.ATOM
user32.UnregisterClassW.argtypes = [wintypes.LPCWSTR, wintypes.HINSTANCE]
user32.CreateWindowExW.argtypes = [
    wintypes.DWORD,
    wintypes.LPCWSTR,
    wintypes.LPCWSTR,
    wintypes.DWORD,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    wintypes.HWND,
    wintypes.HMENU,
    wintypes.HINSTANCE,
    ctypes.c_void_p,
]
user32.CreateWindowExW.restype = wintypes.HWND
user32.DestroyWindow.argtypes = [wintypes.HWND]
user32.DefWindowProcW.argtypes = [
    wintypes.HWND,
    wintypes.UINT,
    wintypes.WPARAM,
    wintypes.LPARAM,
]
user32.DefWindowProcW.restype = LRESULT
user32.LoadCursorW.argtypes = [wintypes.HINSTANCE, ctypes.c_void_p]
user32.LoadCursorW.restype = wintypes.HANDLE
user32.LoadIconW.argtypes = [wintypes.HINSTANCE, ctypes.c_void_p]
user32.LoadIconW.restype = wintypes.HANDLE
user32.LoadImageW.argtypes = [
    wintypes.HINSTANCE,
    wintypes.LPCWSTR,
    wintypes.UINT,
    ctypes.c_int,
    ctypes.c_int,
    wintypes.UINT,
]
user32.LoadImageW.restype = wintypes.HANDLE
user32.DestroyIcon.argtypes = [wintypes.HANDLE]
user32.RegisterWindowMessageW.argtypes = [wintypes.LPCWSTR]
user32.RegisterWindowMessageW.restype = wintypes.UINT
user32.CreatePopupMenu.restype = wintypes.HMENU
user32.AppendMenuW.argtypes = [
    wintypes.HMENU,
    wintypes.UINT,
    ctypes.c_size_t,
    wintypes.LPCWSTR,
]
user32.TrackPopupMenu.argtypes = [
    wintypes.HMENU,
    wintypes.UINT,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    wintypes.HWND,
    ctypes.c_void_p,
]
user32.TrackPopupMenu.restype = ctypes.c_int
user32.GetSystemMetrics.argtypes = [ctypes.c_int]
user32.GetSystemMetrics.restype = ctypes.c_int
user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.PostMessageW.argtypes = [
    wintypes.HWND,
    wintypes.UINT,
    wintypes.WPARAM,
    wintypes.LPARAM,
]
user32.DestroyMenu.argtypes = [wintypes.HMENU]
shell32.Shell_NotifyIconW.argtypes = [
    wintypes.DWORD,
    ctypes.POINTER(NOTIFYICONDATAW),
]
shell32.Shell_NotifyIconW.restype = wintypes.BOOL


class TrayIcon:
    """Icône persistante de la zone de notification + menu Ouvrir/Quitter."""

    def __init__(
        self,
        root,
        on_open,
        on_quit,
        on_mini=None,
        tooltip: str | None = None,
        icon_path: str | None = None,
    ) -> None:
        self.root = root
        self.on_open = on_open
        self.on_quit = on_quit
        self.on_mini = on_mini
        self.tooltip = tooltip or tr("OpenWinMixer — table de mixage")
        self._icon_path = icon_path
        self.available = False
        self._hwnd = None
        self._hicon = None
        self._own_icon = False
        self._added = False
        self._pending: deque[str] = deque()
        self._poll_job = None
        self._class_name = f"OpenWinMixerTray_{os.getpid()}_{id(self)}"
        self._wndproc_ref = WNDPROC(self._wndproc)
        self._taskbar_created = user32.RegisterWindowMessageW("TaskbarCreated")
        self._restore_message = user32.RegisterWindowMessageW(
            RESTORE_MESSAGE_NAME
        )
        try:
            self._create()
        except Exception:
            self.available = False
            self._release()
        try:
            self._poll_job = self.root.after(120, self._poll)
        except Exception:
            self._poll_job = None

    # ------------------------------------------------------------------ setup
    def _create(self) -> None:
        instance = kernel32.GetModuleHandleW(None)
        window_class = WNDCLASSW()
        window_class.lpfnWndProc = self._wndproc_ref
        window_class.hInstance = instance
        window_class.hCursor = user32.LoadCursorW(None, ctypes.c_void_p(32512))
        window_class.lpszClassName = self._class_name
        user32.RegisterClassW(ctypes.byref(window_class))

        self._hwnd = user32.CreateWindowExW(
            0,
            self._class_name,
            "OpenWinMixer",
            0,
            0,
            0,
            0,
            0,
            None,
            None,
            instance,
            None,
        )
        if not self._hwnd:
            raise OSError("Fenêtre de notification indisponible")

        self._load_icon()
        self._add()
        self.available = self._added

    def _load_icon(self) -> None:
        if self._icon_path and os.path.isfile(self._icon_path):
            size = user32.GetSystemMetrics(SM_CXSMICON) or 16
            height = user32.GetSystemMetrics(SM_CYSMICON) or size
            handle = user32.LoadImageW(
                None,
                self._icon_path,
                IMAGE_ICON,
                size,
                height,
                LR_LOADFROMFILE,
            )
            if handle:
                self._hicon = handle
                self._own_icon = True
                return
        system_root = os.environ.get("SystemRoot", r"C:\Windows")
        handle = app_icon_handle(
            os.path.join(system_root, "System32", "AudioSrv.dll")
        )
        if handle and handle.value:
            self._hicon = handle
            self._own_icon = True
            return
        self._hicon = user32.LoadIconW(None, ctypes.c_void_p(32512))
        self._own_icon = False

    def _base_data(self) -> NOTIFYICONDATAW:
        data = NOTIFYICONDATAW()
        data.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        data.hWnd = self._hwnd
        data.uID = 1
        return data

    def _add(self) -> None:
        if not self._hwnd:
            return
        data = self._base_data()
        data.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
        data.uCallbackMessage = WM_TRAYICON
        data.hIcon = self._hicon
        data.szTip = self.tooltip[:127]
        self._added = bool(
            shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(data))
        )

    def set_tooltip(self, text: str) -> None:
        """Met à jour l'infobulle (changement de langue)."""
        self.tooltip = text
        if not (self._added and self._hwnd):
            return
        try:
            data = self._base_data()
            data.uFlags = NIF_TIP
            data.szTip = text[:127]
            shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(data))
        except Exception:
            pass

    # ------------------------------------------------------------------ events
    def _wndproc(self, hwnd, message, wparam, lparam):
        # Aucun appel Tk ici : on dépose juste l'événement, la boucle Tk le
        # consomme ensuite (appeler Tk depuis un WndProc fait planter Python).
        try:
            if self._taskbar_created and message == self._taskbar_created:
                self._added = False
                self._add()
                return 0
            if self._restore_message and message == self._restore_message:
                self._pending.append("open")
                return 0
            if message == WM_TRAYICON:
                event = int(lparam) & 0xFFFF
                if event in (WM_LBUTTONUP, WM_LBUTTONDBLCLK, NIN_SELECT):
                    self._pending.append("open")
                elif event == WM_RBUTTONUP:
                    self._pending.append("menu")
                return 0
        except Exception:
            pass
        return user32.DefWindowProcW(hwnd, message, wparam, lparam)

    def _poll(self) -> None:
        try:
            while self._pending:
                action = self._pending.popleft()
                if action == "open":
                    self.on_open()
                elif action == "menu":
                    self.show_menu()
            self._poll_job = self.root.after(120, self._poll)
        except Exception:
            self._poll_job = None

    def show_menu(self) -> None:
        menu = user32.CreatePopupMenu()
        if not menu:
            return
        command = 0
        try:
            user32.AppendMenuW(
                menu, MF_STRING, ID_OPEN, tr("Ouvrir OpenWinMixer")
            )
            if self.on_mini is not None:
                user32.AppendMenuW(
                    menu, MF_STRING, ID_MINI, tr("Mini mixer flottant")
                )
            user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
            user32.AppendMenuW(
                menu, MF_STRING, ID_QUIT, tr("Quitter OpenWinMixer")
            )
            point = wintypes.POINT()
            user32.GetCursorPos(ctypes.byref(point))
            user32.SetForegroundWindow(self._hwnd)
            command = user32.TrackPopupMenu(
                menu,
                TPM_LEFTALIGN | TPM_RIGHTBUTTON | TPM_RETURNCMD,
                point.x,
                point.y,
                0,
                self._hwnd,
                None,
            )
            user32.PostMessageW(self._hwnd, WM_NULL, 0, 0)
        finally:
            user32.DestroyMenu(menu)
        if command == ID_OPEN:
            self.on_open()
        elif command == ID_MINI and self.on_mini is not None:
            self.on_mini()
        elif command == ID_QUIT:
            self.on_quit()

    # ------------------------------------------------------------------ cleanup
    def destroy(self) -> None:
        if self._poll_job is not None:
            try:
                self.root.after_cancel(self._poll_job)
            except Exception:
                pass
            self._poll_job = None
        if self._added and self._hwnd:
            data = self._base_data()
            try:
                shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(data))
            except Exception:
                pass
            self._added = False
        self.available = False
        self._release()

    def _release(self) -> None:
        if self._hwnd:
            try:
                user32.DestroyWindow(self._hwnd)
            except Exception:
                pass
            self._hwnd = None
        if self._class_name:
            try:
                user32.UnregisterClassW(
                    self._class_name, kernel32.GetModuleHandleW(None)
                )
            except Exception:
                pass
        if self._own_icon and self._hicon:
            try:
                user32.DestroyIcon(self._hicon)
            except Exception:
                pass
        self._hicon = None
        self._own_icon = False
