"""Composants graphiques sur mesure (thème sombre, style table de mixage)."""

from __future__ import annotations

import math
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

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
        pad = 9
        span = max(1, width - 2 * pad)
        value = clamp((x - pad) / span)
        if abs(value - self._value) > 0.0004:
            self._value = value
            if self.on_change:
                self.on_change(value)
            self._draw()

    def _draw(self) -> None:
        self.delete("all")
        width = self.winfo_width()
        height = max(self.winfo_height(), 12)
        pad = 9
        if width <= 2 * pad:
            return
        center = height / 2
        accent = self.accent if self._enabled else "#39404f"
        self.create_line(
            pad, center, width - pad, center, width=6, capstyle="round", fill=TRACK
        )
        x = pad + (width - 2 * pad) * self._value
        if self._value > 0.001:
            self.create_line(
                pad, center, x, center, width=6, capstyle="round", fill=accent
            )
        radius = 6 if (self._hover or self._drag) else 5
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

    def __init__(self, master, bg: str = ROW, height: int = 5) -> None:
        super().__init__(
            master,
            height=height,
            bg=bg,
            highlightthickness=0,
            bd=0,
        )
        self._level = 0.0
        self.bind("<Configure>", lambda _event: self._draw())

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
        self.create_line(
            2,
            center,
            width - 2,
            center,
            width=3,
            capstyle="round",
            fill="#262a33",
        )
        if self._level > 0.01:
            color = (
                GREEN
                if self._level < 0.72
                else (AMBER if self._level < 0.9 else RED)
            )
            end = 2 + (width - 4) * self._level
            self.create_line(
                2,
                center,
                max(end, 3),
                center,
                width=3,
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
        self.set_letter("?")

    def set_photo(self, photo: tk.PhotoImage) -> None:
        self.delete("all")
        self.create_image(self._size // 2, self._size // 2, image=photo)
        self._photo = photo

    def set_letter(self, text: str) -> None:
        self.delete("all")
        self._photo = None
        size = self._size
        self.create_oval(1, 1, size - 1, size - 1, fill="#252a36", outline="")
        self.create_text(
            size // 2,
            size // 2 + 1,
            text=(text[:1] or "?").upper(),
            fill="#9db4ff",
            font=("Segoe UI Semibold", 12),
        )

    def set_speaker(self) -> None:
        self.delete("all")
        self._photo = None
        size = self._size
        self.create_oval(1, 1, size - 1, size - 1, fill="#252a36", outline="")
        self.create_rectangle(9, 15, 13, 21, fill="#9db4ff", outline="")
        self.create_polygon(
            13, 15, 13, 21, 20, 25, 20, 11, fill="#9db4ff", outline=""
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
        self._hover = False
        self._active = False
        self._enabled = True
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<Button-1>", self._click)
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
        if self._hover and self._enabled:
            rounded_rect(self, 1, 1, 27, 27, 7, fill=HOVER, outline="")
        enabled = self._enabled
        if self.kind == "mute":
            color = RED if self._active else (TEXT if enabled else DIM)
            self.create_rectangle(7, 12, 11, 18, fill=color, outline="")
            self.create_polygon(
                11, 12, 11, 18, 17, 22, 17, 8, fill=color, outline=""
            )
            if self._active:
                self.create_line(7, 7, 23, 24, fill=RED, width=2)
            else:
                self.create_arc(
                    12,
                    10,
                    22,
                    20,
                    start=-55,
                    extent=110,
                    style="arc",
                    outline=color,
                    width=2,
                )
        elif self.kind == "remove":
            color = TEXT if (self._hover and enabled) else (MUTED if enabled else DIM)
            self.create_line(8, 8, 20, 21, fill=color, width=2, capstyle="round")
            self.create_line(20, 8, 8, 21, fill=color, width=2, capstyle="round")
        elif self.kind == "refresh":
            color = TEXT if enabled else DIM
            self.create_arc(
                7,
                7,
                21,
                21,
                start=55,
                extent=295,
                style="arc",
                outline=color,
                width=2,
            )
            self.create_polygon(
                16, 10, 23, 10, 21, 17, fill=color, outline=""
            )
        else:  # "pin"
            color = ACCENT if (self._active and enabled) else (MUTED if enabled else DIM)
            points = [10, 6, 20, 6, 20, 23, 15, 18, 10, 23]
            if self._active and enabled:
                self.create_polygon(points, fill=ACCENT, outline="")
            else:
                self.create_polygon(points, fill="", outline=color, width=2)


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
        font: tuple = ("Segoe UI Semibold", 9),
        active_fill: str | None = None,
    ) -> None:
        self._label_font = tkfont.Font(family=font[0], size=font[1])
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
