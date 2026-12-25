"""Composants graphiques sur mesure (thème sombre, style table de mixage)."""

from __future__ import annotations

import ctypes
import math
import tkinter as tk
from ctypes import wintypes
from tkinter import font as tkfont
from tkinter import ttk

from .i18n import font_family, ui_font

BG = "#121317"
PANEL = "#191b21"
ROW = "#1b1e25"
HOVER = "#252a34"
TRACK = "#2c303a"
TEXT = "#eef0f5"
MUTED = "#8b92a1"
DIM = "#5b6270"
ACCENT = "#4f8cff"
GREEN = "#3ddc97"
AMBER = "#f5b942"
RED = "#ff5c6c"


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, float(value)))


def _colorref(color: str) -> int:
    value = color.lstrip("#")
    red, green, blue = (
        int(value[0:2], 16),
        int(value[2:4], 16),
        int(value[4:6], 16),
    )
    return red | (green << 8) | (blue << 16)


def apply_dark_titlebar(
    window, caption: str = BG, text: str = TEXT, border: str = HOVER
) -> None:
    """Barre de titre sombre (Windows 10 2004+ et Windows 11).

    Ignoré sans erreur sur les versions de Windows qui ne connaissent pas
    ces attributs DWM.
    """
    try:
        dwmapi = ctypes.WinDLL("dwmapi", use_last_error=True)
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        set_attribute = dwmapi.DwmSetWindowAttribute
        set_attribute.argtypes = [
            wintypes.HWND,
            wintypes.DWORD,
            ctypes.c_void_p,
            wintypes.DWORD,
        ]
        set_attribute.restype = ctypes.c_long
        user32.GetParent.argtypes = [wintypes.HWND]
        user32.GetParent.restype = wintypes.HWND
        window.update_idletasks()
        hwnd = 0
        try:
            hwnd = int(window.wm_frame(), 16)
        except Exception:
            hwnd = 0
        if not hwnd:
            hwnd = user32.GetParent(
                wintypes.HWND(window.winfo_id())
            ) or window.winfo_id()

        def put(attribute: int, value: int) -> bool:
            data = ctypes.c_uint(value)
            result = set_attribute(
                hwnd, attribute, ctypes.byref(data), ctypes.sizeof(data)
            )
            return result == 0

        # 20 : mode sombre (19 sur les premières versions de Windows 10).
        if not put(20, 1):
            put(19, 1)
        # 35 : couleur de la barre, 36 : couleur du texte, 34 : bordure.
        put(35, _colorref(caption))
        put(36, _colorref(text))
        put(34, _colorref(border))
    except Exception:
        pass


def rounded_rect(canvas: tk.Canvas, x1, y1, x2, y2, radius, **kwargs):
    """Rectangle à coins arrondis (polygone lissé)."""
    radius = min(radius, (x2 - x1) / 2, (y2 - y1) / 2)
    points = [
        x1 + radius,
        y1,
        x2 - radius,
        y1,
        x2,
        y1,
        x2,
        y1 + radius,
        x2,
        y2 - radius,
        x2,
        y2,
        x2 - radius,
        y2,
        x1 + radius,
        y2,
        x1,
        y2,
        x1,
        y2 - radius,
        x1,
        y1 + radius,
        x1,
        y1,
    ]
    return canvas.create_polygon(
        points, smooth=True, splinesteps=24, **kwargs
    )


class Slider(tk.Canvas):
    """Curseur horizontal dessiné à la main (arrondi, réactif au glisser)."""

    def __init__(
        self,
        master,
        value: float = 1.0,
        width: int = 180,
        height: int = 24,
        bg: str = ROW,
        accent: str = ACCENT,
        on_change=None,
        on_release=None,
        on_press=None,
        scale: float = 1.0,
    ) -> None:
        super().__init__(
            master,
            width=width,
            height=height,
            bg=bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self._value = clamp(value)
        self._enabled = True
        self._drag = False
        self._hover = False
        self._scale = float(scale)
        self.accent = accent
        self.on_change = on_change
        self.on_release = on_release
        self.on_press = on_press
        self.bind("<Configure>", lambda _event: self._draw())
        self.bind("<Button-1>", self._press)
        self.bind("<B1-Motion>", self._motion)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)

    @property
    def dragging(self) -> bool:
        return self._drag

    @property
    def value(self) -> float:
        return self._value

    def set_value(self, value: float) -> None:
        if self._drag:
            return
        value = clamp(value)
        if abs(value - self._value) < 0.0008:
            return
        self._value = value
        self._draw()

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = bool(enabled)
        self.configure(cursor="hand2" if enabled else "arrow")
        self._draw()

    def set_scale(self, scale: float) -> None:
        """Redimensionne le dessin (piste, épaisseur, poignée) proportionnellement."""
        scale = max(0.2, float(scale))
        if abs(scale - self._scale) < 0.001:
            return
        self._scale = scale
        self._draw()

    def _enter(self, _event) -> None:
        self._hover = True
        self._draw()

    def _leave(self, _event) -> None:
        self._hover = False
        self._draw()

    def _press(self, event) -> None:
        if not self._enabled:
            return
        self._drag = True
        self._hover = True
        if self.on_press:
            self.on_press()
        self._set_from_x(event.x)
        self._draw()

    def _motion(self, event) -> None:
        if self._drag:
            self._set_from_x(event.x)

    def _release(self, _event) -> None:
        if not self._drag:
            return
        self._drag = False
        self._draw()
        if self.on_release:
            self.on_release(self._value)

    def _set_from_x(self, x: int) -> None:
        width = max(self.winfo_width(), 20)
        pad = max(3, round(9 * self._scale))
        span = max(1, width - 2 * pad)
        value = clamp((x - pad) / span)
        if abs(value - self._value) > 0.0004:
            self._value = value
            if self.on_change:
                self.on_change(value)
            self._draw()

    def _draw(self) -> None:
        self.delete("all")
        scale = self._scale
        width = self.winfo_width()
        height = max(self.winfo_height(), 12)
        pad = max(3, round(9 * scale))
        if width <= 2 * pad:
            return
        center = height / 2
        thickness = max(3, round(6 * scale))
        accent = self.accent if self._enabled else "#39404f"
        self.create_line(
            pad,
            center,
            width - pad,
            center,
            width=thickness,
            capstyle="round",
            fill=TRACK,
        )
        x = pad + (width - 2 * pad) * self._value
        if self._value > 0.001:
            self.create_line(
                pad,
                center,
                x,
                center,
                width=thickness,
                capstyle="round",
                fill=accent,
            )
        radius = (6 if (self._hover or self._drag) else 5) * scale
        radius = max(2.5, min(radius, height / 2))
        knob = "#ffffff" if self._enabled else "#6a7180"
        self.create_oval(
            x - radius,
            center - radius,
            x + radius,
            center + radius,
            fill=knob,
            outline="",
        )


class PeakMeter(tk.Canvas):
    """VU-mètre horizontal (échelle décibels, vert → ambre → rouge)."""

    def __init__(
        self, master, bg: str = ROW, height: int = 5, scale: float = 1.0
    ) -> None:
        super().__init__(
            master,
            height=height,
            bg=bg,
            highlightthickness=0,
            bd=0,
        )
        self._level = 0.0
        self._scale = float(scale)
        self.bind("<Configure>", lambda _event: self._draw())

    def set_scale(self, scale: float) -> None:
        """Redimensionne le dessin (piste, épaisseur) proportionnellement."""
        scale = max(0.2, float(scale))
        if abs(scale - self._scale) < 0.001:
            return
        self._scale = scale
        self._draw()

    def set_level(self, raw: float) -> None:
        if raw <= 0.0004:
            target = 0.0
        else:
            target = (20.0 * math.log10(raw) + 60.0) / 60.0
        target = clamp(target)
        self._level = max(target, self._level * 0.78)
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        width = self.winfo_width()
        height = max(self.winfo_height(), 3)
        if width < 8:
            return
        center = height / 2
        scale = self._scale
        pad = max(1, round(2 * scale))
        thickness = max(2, round(3 * scale))
        self.create_line(
            pad,
            center,
            width - pad,
            center,
            width=thickness,
            capstyle="round",
            fill="#262a33",
        )
        if self._level > 0.01:
            color = (
                GREEN
                if self._level < 0.72
                else (AMBER if self._level < 0.9 else RED)
            )
            end = pad + (width - 2 * pad) * self._level
            self.create_line(
                pad,
                center,
                max(end, pad + 1),
                center,
                width=thickness,
                capstyle="round",
                fill=color,
            )


class AppIcon(tk.Canvas):
    """Icône d'application : image PNG, initiale ou haut-parleur."""

    def __init__(self, master, bg: str = ROW, size: int = 34) -> None:
        super().__init__(
            master,
            width=size,
            height=size,
            bg=bg,
            highlightthickness=0,
            bd=0,
        )
        self._size = size
        self._photo = None
        self._kind = "letter"
        self._letter = "?"
        self._draw()

    def set_size(self, size: int) -> None:
        size = max(8, int(size))
        if size == self._size:
            return
        self._size = size
        self.configure(width=size, height=size)
        self._draw()

    def set_photo(self, photo: tk.PhotoImage) -> None:
        self._photo = photo
        self._kind = "photo"
        self._draw()

    def set_letter(self, text: str) -> None:
        self._letter = text[:1] or "?"
        self._photo = None
        self._kind = "letter"
        self._draw()

    def set_speaker(self) -> None:
        self._photo = None
        self._kind = "speaker"
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        size = self._size
        if self._kind == "photo" and self._photo is not None:
            self.create_image(size // 2, size // 2, image=self._photo)
            return
        if self._kind == "speaker":
            k = size / 34.0
            self.create_oval(1, 1, size - 1, size - 1, fill="#252a36", outline="")
            self.create_rectangle(
                9 * k, 15 * k, 13 * k, 21 * k, fill="#9db4ff", outline=""
            )
            self.create_polygon(
                13 * k,
                15 * k,
                13 * k,
                21 * k,
                20 * k,
                25 * k,
                20 * k,
                11 * k,
                fill="#9db4ff",
                outline="",
            )
            return
        self.create_oval(1, 1, size - 1, size - 1, fill="#252a36", outline="")
        font_px = max(7, round(size * 0.45))
        self.create_text(
            size // 2,
            size // 2 + 1,
            text=self._letter.upper(),
            fill="#9db4ff",
            font=(font_family(), -font_px, "bold"),
        )


class IconButton(tk.Canvas):
    """Petit bouton-icône vectoriel (muet / épingler / actualiser)."""

    def __init__(
        self,
        master,
        kind: str,
        command,
        bg: str = ROW,
        size: int = 28,
    ) -> None:
        super().__init__(
            master,
            width=size,
            height=size,
            bg=bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.kind = kind
        self.command = command
        self._size = int(size)
        self._scale = self._size / 28.0
        self._hover = False
        self._active = False
        self._enabled = True
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<Button-1>", self._click)
        self._draw()

    def set_size(self, size: int) -> None:
        """Change la taille du bouton ; le dessin suit proportionnellement."""
        size = max(12, int(size))
        if size == self._size:
            return
        self._size = size
        self._scale = size / 28.0
        self.configure(width=size, height=size)
        self._draw()

    def set_active(self, active: bool) -> None:
        if bool(active) == self._active:
            return
        self._active = bool(active)
        self._draw()

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = bool(enabled)
        self.configure(cursor="hand2" if enabled else "arrow")
        self._draw()

    def _enter(self, _event) -> None:
        self._hover = True
        self._draw()

    def _leave(self, _event) -> None:
        self._hover = False
        self._draw()

    def _click(self, _event) -> None:
        if self._enabled and self.command:
            self.command()

    def _draw(self) -> None:
        self.delete("all")
        s = self._scale
        w = max(1, round(2 * s))
        if self._hover and self._enabled:
            rounded_rect(self, 1 * s, 1 * s, 27 * s, 27 * s, 7 * s, fill=HOVER, outline="")
        enabled = self._enabled
        if self.kind == "mute":
            color = RED if self._active else (TEXT if enabled else DIM)
            self.create_rectangle(7 * s, 12 * s, 11 * s, 18 * s, fill=color, outline="")
            self.create_polygon(
                11 * s,
                12 * s,
                11 * s,
                18 * s,
                17 * s,
                22 * s,
                17 * s,
                8 * s,
                fill=color,
                outline="",
            )
            if self._active:
                self.create_line(7 * s, 7 * s, 23 * s, 24 * s, fill=RED, width=w)
            else:
                self.create_arc(
                    12 * s,
                    10 * s,
                    22 * s,
                    20 * s,
                    start=-55,
                    extent=110,
                    style="arc",
                    outline=color,
                    width=w,
                )
        elif self.kind == "remove":
            color = TEXT if (self._hover and enabled) else (MUTED if enabled else DIM)
            self.create_line(8 * s, 8 * s, 20 * s, 21 * s, fill=color, width=w, capstyle="round")
            self.create_line(20 * s, 8 * s, 8 * s, 21 * s, fill=color, width=w, capstyle="round")
        elif self.kind == "refresh":
            color = TEXT if enabled else DIM
            self.create_arc(
                7 * s,
                7 * s,
                21 * s,
                21 * s,
                start=55,
                extent=295,
                style="arc",
                outline=color,
                width=w,
            )
            self.create_polygon(
                16 * s,
                10 * s,
                23 * s,
                10 * s,
                21 * s,
                17 * s,
                fill=color,
                outline="",
            )
        elif self.kind == "settings":
            color = TEXT if (self._hover and enabled) else (MUTED if enabled else DIM)
            self.create_oval(9 * s, 9 * s, 19 * s, 19 * s, outline=color, width=w)
            gear_width = max(1, round(2.2 * s))
            for angle in range(0, 360, 45):
                rad = math.radians(angle)
                self.create_line(
                    14 * s + 6.5 * s * math.cos(rad),
                    14 * s + 6.5 * s * math.sin(rad),
                    14 * s + 10 * s * math.cos(rad),
                    14 * s + 10 * s * math.sin(rad),
                    fill=color,
                    width=gear_width,
                    capstyle="round",
                )
        else:  # "pin"
            color = ACCENT if (self._active and enabled) else (MUTED if enabled else DIM)
            points = [
                10 * s,
                6 * s,
                20 * s,
                6 * s,
                20 * s,
                23 * s,
                15 * s,
                18 * s,
                10 * s,
                23 * s,
            ]
            if self._active and enabled:
                self.create_polygon(points, fill=ACCENT, outline="")
            else:
                self.create_polygon(points, fill="", outline=color, width=w)


class PillButton(tk.Canvas):
    """Bouton arrondi avec texte et survol."""

    def __init__(
        self,
        master,
        text: str,
        command,
        bg: str = BG,
        fill: str = "#242833",
        hover: str = "#303646",
        fg: str = TEXT,
        height: int = 32,
        padx: int = 16,
        font: tuple | None = None,
        active_fill: str | None = None,
    ) -> None:
        if font is None:
            font = ui_font(9, bold=True)
        weight = "bold" if "bold" in font[2:] else "normal"
        self._label_font = tkfont.Font(family=font[0], size=font[1], weight=weight)
        self._padx = padx
        width = self._label_font.measure(text) + padx * 2
        super().__init__(
            master,
            width=width,
            height=height,
            bg=bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self._text = text
        self._command = command
        self._fill = fill
        self._hover_fill = hover
        self._active_fill = active_fill or fill
        self._fg = fg
        self._hover = False
        self._active = False
        self._enabled = True
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<Button-1>", self._click)
        self.bind("<Configure>", lambda _event: self._draw())
        self._draw()

    def set_active(self, active: bool) -> None:
        self._active = bool(active)
        self._draw()

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = bool(enabled)
        self.configure(cursor="hand2" if self._enabled else "arrow")
        self._draw()

    def set_text(self, text: str) -> None:
        if text == self._text:
            return
        self._text = text
        width = self._label_font.measure(text) + self._padx * 2
        self.configure(width=width)
        self._draw()

    def _click(self, _event) -> None:
        if self._enabled and self._command:
            self._command()

    def _enter(self, _event) -> None:
        self._hover = True
        self._draw()

    def _leave(self, _event) -> None:
        self._hover = False
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        width = self.winfo_width()
        height = max(self.winfo_height(), 10)
        if width <= 2:
            return
        if not self._enabled:
            fill = "#1c1f27"
        elif self._active:
            fill = self._active_fill
        else:
            fill = self._hover_fill if self._hover else self._fill
        rounded_rect(
            self,
            0.5,
            0.5,
            width - 0.5,
            height - 0.5,
            height / 2,
            fill=fill,
            outline="",
        )
        self.create_text(
            width / 2,
            height / 2 + 1,
            text=self._text,
            fill=self._fg if self._enabled else DIM,
            font=self._label_font,
        )


class ScrollFrame(tk.Frame):
    """Zone défilante (canvas + cadre intérieur)."""

    def __init__(self, master, bg: str = BG) -> None:
        super().__init__(master, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.canvas.yview,
            style="Mixer.Vertical.TScrollbar",
        )
        self.scrollbar.pack(side="right", fill="y", padx=(0, 2))
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._window = self.canvas.create_window(
            (0, 0), window=self.inner, anchor="nw"
        )
        self.inner.bind("<Configure>", self._sync_region)
        self.canvas.bind("<Configure>", self._sync_width)

    def _sync_region(self, _event=None) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _sync_width(self, event) -> None:
        self.canvas.itemconfigure(self._window, width=event.width)
