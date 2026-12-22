"""Mini mixer flottant : uniquement icônes, volumes et mute."""

from __future__ import annotations

import os
import tkinter as tk
from tkinter import ttk

from .widgets import AppIcon, BG, IconButton, ROW, Slider

ASSETS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets"
)

CELL_WIDTH = 150
CELL_HEIGHT = 74
GAP = 8


class MiniChannel(tk.Frame):
    """Une application dans le mini mixer : icône, mute et curseur."""

    def __init__(self, master, app, key: str, photo) -> None:
        super().__init__(
            master,
            bg=ROW,
            width=CELL_WIDTH,
            height=CELL_HEIGHT,
            highlightthickness=1,
            highlightbackground="#252932",
            highlightcolor="#252932",
        )
        self.pack_propagate(False)
        self.grid_propagate(False)
        self.key = key
        self._app = app
        self._photo = photo
        self._volume = 1.0
        self._muted = False

        top = tk.Frame(self, bg=ROW)
        top.pack(fill="x", padx=8, pady=(8, 2))
        self.icon = AppIcon(top, bg=ROW, size=26)
        self.icon.pack(side="left")
        self.mute_btn = IconButton(
            top, "mute", self._toggle_mute, bg=ROW, size=24
        )
        self.mute_btn.pack(side="right")

        self.slider = Slider(
            self,
            value=1.0,
            width=120,
            height=22,
            bg=ROW,
            on_change=self._change,
            on_release=self._release,
        )
        self.slider.pack(fill="x", padx=6, pady=(2, 6))

    def update_channel(self, channel) -> None:
        if channel.is_system:
            self.icon.set_speaker()
        elif self._photo is not None:
            self.icon.set_photo(self._photo)
        else:
            self.icon.set_letter(channel.name)
        if not self.slider.dragging:
            self._volume = channel.volume
            self.slider.set_value(channel.volume)
        self._muted = channel.muted
        self.mute_btn.set_active(channel.muted)
        # Application ouverte mais silencieuse : le volume est mémorisé et
        # appliqué dès que la session audio démarre.
        self.slider.set_enabled(True)

    def _change(self, value: float) -> None:
        self._volume = value
        self._app._volume_changed(self.key, value)

    def _release(self, value: float) -> None:
        self._app._volume_committed(self.key, value)

    def _toggle_mute(self) -> None:
        self._muted = not self._muted
        self.mute_btn.set_active(self._muted)
        self._app._mute_toggled(self.key, self._muted)


class MiniMixer(tk.Toplevel):
    """Fenêtre flottante compacte : icônes, volumes et mute seulement."""

    def __init__(self, app) -> None:
        super().__init__(app.root)
        self.app = app
        self.cells: dict[str, MiniChannel] = {}
        self._order: list[str] = []
        self._columns = 0
        self._geo_job = None
        self.title("Mini mixer — OpenWinMixer")
        self.configure(bg=BG)
        self.on_top = app.config.mini_on_top
        self.attributes("-topmost", self.on_top)
        self.minsize(220, 120)
        logo = os.path.join(ASSETS_DIR, "logo.ico")
        if os.path.isfile(logo):
            try:
                self.iconbitmap(logo)
            except tk.TclError:
                pass
        self.protocol("WM_DELETE_WINDOW", self.close)

        self.topbar = tk.Frame(self, bg=BG)
        self.top_btn = IconButton(
            self.topbar, "pin", self._toggle_topmost, bg=BG
        )
        self.top_btn.pack(side="right", padx=(0, 4), pady=(4, 0))
        self.top_btn.set_active(self.on_top)
        self.refresh_btn = IconButton(
            self.topbar, "refresh", self._refresh, bg=BG
        )
        self.refresh_btn.pack(side="right", padx=(0, 2), pady=(4, 0))

        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0, bd=0)
        self.vbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.canvas.yview,
            style="Mixer.Vertical.TScrollbar",
        )
        self.hbar = ttk.Scrollbar(
            self,
            orient="horizontal",
            command=self.canvas.xview,
            style="Mixer.Horizontal.TScrollbar",
        )
        self.canvas.configure(
            yscrollcommand=self.vbar.set, xscrollcommand=self.hbar.set
        )
        self.topbar.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.canvas.grid(row=1, column=0, sticky="nsew")
        self.vbar.grid(row=1, column=1, sticky="ns")
        self.hbar.grid(row=2, column=0, sticky="ew")
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.inner = tk.Frame(self.canvas, bg=BG)
        self._window = self.canvas.create_window(
            (0, 0), window=self.inner, anchor="nw"
        )
        self.inner.bind("<Configure>", self._sync_region)
        self.canvas.bind("<Configure>", self._on_canvas_resize)
        self.bind("<Configure>", self._on_configure)
        self._bind_wheel(self.canvas)
        self._bind_wheel(self.inner)

        geometry = app.config.mini_geometry
        if not geometry:
            width, height = 520, 250
            screen_w = self.winfo_screenwidth()
            screen_h = self.winfo_screenheight()
            x = max(0, screen_w - width - 32)
            y = max(0, screen_h - height - 110)
            geometry = f"{width}x{height}+{x}+{y}"
        self.geometry(geometry)

    # ------------------------------------------------------------------ topmost
    def _toggle_topmost(self) -> None:
        self.on_top = not self.on_top
        try:
            self.attributes("-topmost", self.on_top)
            if self.on_top:
                self.lift()
        except tk.TclError:
            pass
        self.top_btn.set_active(self.on_top)
        self.app.config.mini_on_top = self.on_top
        self.app.config.save()

    def _refresh(self) -> None:
        try:
            self.app.refresh()
        except Exception:
            pass

    # ------------------------------------------------------------------ layout
    def _sync_region(self, _event=None) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_resize(self, event) -> None:
        columns = max(1, (event.width - GAP) // (CELL_WIDTH + GAP))
        if columns != self._columns:
            self._columns = columns
            self._layout()

    def _layout(self) -> None:
        columns = max(1, self._columns)
        for index, cell in enumerate(self.cells.values()):
            rank = index % columns
            cell.grid(
                row=index // columns,
                column=rank,
                padx=(GAP if rank else 0, 0),
                pady=(GAP if index >= columns else 0, 0),
                sticky="nw",
            )
        self.inner.update_idletasks()
        self._sync_region()

    def _on_configure(self, event) -> None:
        if event.widget is not self or self.state() != "normal":
            return
        if self._geo_job is not None:
            self.after_cancel(self._geo_job)
        self._geo_job = self.after(500, self._save_geometry)

    def _save_geometry(self) -> None:
        self._geo_job = None
        try:
            geometry = self.geometry()
        except tk.TclError:
            return
        if geometry:
            self.app.config.mini_geometry = geometry
            self.app.config.save()

    # ------------------------------------------------------------------ data
    def sync(self, channels) -> None:
        order = [channel.key for channel in channels]
        if order != self._order:
            self._order = order
            self._rebuild(channels)
        for channel in channels:
            cell = self.cells.get(channel.key)
            if cell is not None:
                cell.update_channel(channel)

    def _rebuild(self, channels) -> None:
        for cell in self.cells.values():
            cell.destroy()
        self.cells.clear()
        for channel in channels:
            photo = None if channel.is_system else self.app._icon_for(channel)
            cell = MiniChannel(self.inner, self.app, channel.key, photo)
            self._bind_wheel(cell)
            self.cells[channel.key] = cell
        if self._columns <= 0:
            width = max(self.canvas.winfo_width(), CELL_WIDTH + GAP)
            self._columns = max(1, (width - GAP) // (CELL_WIDTH + GAP))
        self._layout()

    # ------------------------------------------------------------------ events
    def _bind_wheel(self, widget) -> None:
        widget.bind("<MouseWheel>", self._wheel, add="+")
        widget.bind("<Shift-MouseWheel>", self._wheel_horizontal, add="+")
        for child in widget.winfo_children():
            self._bind_wheel(child)

    def _wheel(self, event) -> None:
        self.canvas.yview_scroll(-3 if event.delta > 0 else 3, "units")

    def _wheel_horizontal(self, event) -> None:
        self.canvas.xview_scroll(-3 if event.delta > 0 else 3, "units")

    def close(self) -> None:
        self.app._mini_closed(self)
        try:
            self.destroy()
        except tk.TclError:
            pass
