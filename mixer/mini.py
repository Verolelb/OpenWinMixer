"""Mini mixer flottant : uniquement icônes, volumes, mute et niveau audio.

La fenêtre se redimensionne librement : tout le contenu (icônes, boutons,
curseurs, espacements) est remis à l'échelle proportionnellement à la taille
de la fenêtre, comme un zoom. Les applications se répartissent en colonnes et
lignes pour remplir au mieux la fenêtre.
"""

from __future__ import annotations

import base64
import io
import math
import os
import tkinter as tk
from tkinter import ttk

from .i18n import tr, ui_font
from .widgets import (
    BG,
    MUTED,
    ROW,
    TEXT,
    AppIcon,
    IconButton,
    PeakMeter,
    Slider,
    apply_dark_titlebar,
)

ASSETS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets"
)

# Dimensions de référence, à l'échelle 1.0 (la taille est ensuite multipliée
# par le facteur d'échelle calculé depuis la taille de la fenêtre).
CELL_WIDTH = 150
CELL_HEIGHT = 80
GAP = 8
TOPBAR = 72
MASTER_HEIGHT = 30
ICON_SIZE = 26
MUTE_SIZE = 24
SLIDER_HEIGHT = 22
METER_HEIGHT = 6
BUTTON_SIZE = 28
MIN_SCALE = 0.45
MAX_SCALE = 2.0
SCROLLBAR = 14


def _scaled_photo(png: bytes, size: int):
    """Image de l'application redimensionnée à `size` pixels (carré)."""
    try:
        from PIL import Image

        image = Image.open(io.BytesIO(png)).convert("RGBA")
        if image.size != (size, size):
            image = image.resize(
                (size, size), Image.Resampling.LANCZOS
            )
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        return tk.PhotoImage(
            data=base64.b64encode(buffer.getvalue()).decode("ascii")
        )
    except Exception:
        pass
    try:
        photo = tk.PhotoImage(data=base64.b64encode(png).decode("ascii"))
        factor = max(1, -(-photo.width() // max(1, size)))
        if factor > 1:
            photo = photo.subsample(factor, factor)
        return photo
    except Exception:
        return None


class ResizeGrip(tk.Canvas):
    """Poignée en bas à droite : glisser pour étirer le mini mixer."""

    SIZE = 16

    def __init__(self, master, window) -> None:
        super().__init__(
            master,
            width=self.SIZE,
            height=self.SIZE,
            bg=BG,
            highlightthickness=0,
            bd=0,
            cursor="sizing",
        )
        self.window = window
        self._start = None
        self._hover = False
        self._draw()
        self.bind("<Button-1>", self._press)
        self.bind("<B1-Motion>", self._drag)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)

    def _draw(self) -> None:
        self.delete("all")
        color = TEXT if self._hover else MUTED
        size = self.SIZE
        for gap in (5, 9, 13):
            self.create_line(
                size - 2,
                size - gap,
                size - gap,
                size - 2,
                fill=color,
                width=1.6,
            )

    def _enter(self, _event=None) -> None:
        self._hover = True
        self._draw()

    def _leave(self, _event=None) -> None:
        self._hover = False
        self._draw()

    def _press(self, event) -> None:
        try:
            self._start = (
                event.x_root,
                event.y_root,
                self.window.winfo_width(),
                self.window.winfo_height(),
            )
        except tk.TclError:
            self._start = None

    def _drag(self, event) -> None:
        if self._start is None:
            return
        x0, y0, width, height = self._start
        min_w, min_h = self.window.minsize()
        new_w = max(max(min_w, 120), width + (event.x_root - x0))
        new_h = max(max(min_h, 60), height + (event.y_root - y0))
        try:
            self.window.geometry(f"{new_w}x{new_h}")
        except tk.TclError:
            pass

    def _release(self, _event=None) -> None:
        self._start = None
        save = getattr(self.window, "_save_geometry", None)
        if save is not None:
            try:
                save()
            except Exception:
                pass


class MiniMaster(tk.Frame):
    """Volume principal (Général) tout en haut du mini mixer."""

    def __init__(self, master, app) -> None:
        super().__init__(
            master,
            bg=ROW,
            width=CELL_WIDTH,
            height=MASTER_HEIGHT,
            highlightthickness=1,
            highlightbackground="#252932",
            highlightcolor="#252932",
        )
        self.pack_propagate(False)
        self._app = app
        self.scale = 0.0
        self._volume = 1.0
        self._muted = False

        self.label = tk.Label(
            self,
            text=tr("Général"),
            bg=ROW,
            fg=MUTED,
            font=ui_font(9, bold=True),
        )
        self.label.pack(side="left", padx=(8, 4))
        self.mute_btn = IconButton(
            self, "mute", self._toggle_mute, bg=ROW, size=MUTE_SIZE
        )
        self.mute_btn.pack(side="right", padx=(4, 6))
        self.slider = Slider(
            self,
            value=1.0,
            width=120,
            height=SLIDER_HEIGHT,
            bg=ROW,
            on_change=self._change,
            on_release=self._release,
        )
        self.slider.pack(side="left", fill="x", expand=True, padx=2)

    def retranslate(self) -> None:
        self.label.configure(text=tr("Général"))

    # ------------------------------------------------------------------ scale
    def apply_scale(self, scale: float) -> None:
        self.scale = scale
        self.configure(
            width=max(40, round(CELL_WIDTH * scale)),
            height=max(16, round(MASTER_HEIGHT * scale)),
        )
        self.label.configure(font=ui_font(max(7, round(9 * scale)), bold=True))
        self.label.pack_configure(
            padx=(max(2, round(8 * scale)), max(1, round(4 * scale)))
        )
        self.mute_btn.set_size(max(12, round(MUTE_SIZE * scale)))
        self.mute_btn.pack_configure(
            padx=(max(1, round(4 * scale)), max(2, round(6 * scale)))
        )
        self.slider.configure(height=max(10, round(SLIDER_HEIGHT * scale)))
        self.slider.set_scale(scale)
        self.slider.pack_configure(padx=max(1, round(2 * scale)))

    # ------------------------------------------------------------------ data
    def update_state(self, volume: float, muted: bool, enabled: bool) -> None:
        self.slider.set_enabled(enabled)
        self.mute_btn.set_enabled(enabled)
        if not self.slider.dragging:
            self._volume = volume
            self.slider.set_value(volume)
        self._muted = muted
        self.mute_btn.set_active(muted)

    def _change(self, value: float) -> None:
        self._volume = value
        self._app._master_volume(value)

    def _release(self, _value: float) -> None:
        self._app._save_config()

    def _toggle_mute(self) -> None:
        self._muted = not self._muted
        self.mute_btn.set_active(self._muted)
        self._app._toggle_master_mute()


class MiniChannel(tk.Frame):
    """Une application dans le mini mixer : icône, mute, curseur et vu-mètre."""

    def __init__(self, master, app, key: str, png) -> None:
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
        self.key = key
        self.png = png
        self.photo = None
        self.scale = 0.0
        self._app = app
        self._icon_kind = "letter"
        self._icon_letter = "?"
        self._volume = 1.0
        self._muted = False

        self.top = tk.Frame(self, bg=ROW)
        self.top.pack(fill="x", padx=8, pady=(8, 2))
        self.icon = AppIcon(self.top, bg=ROW, size=ICON_SIZE)
        self.icon.pack(side="left")
        self.mute_btn = IconButton(
            self.top, "mute", self._toggle_mute, bg=ROW, size=MUTE_SIZE
        )
        self.mute_btn.pack(side="right")

        self.slider = Slider(
            self,
            value=1.0,
            width=120,
            height=SLIDER_HEIGHT,
            bg=ROW,
            on_change=self._change,
            on_release=self._release,
        )
        self.slider.pack(fill="x", padx=6, pady=(2, 2))
        self.meter = PeakMeter(self, bg=ROW, height=METER_HEIGHT)
        self.meter.pack(fill="x", padx=6, pady=(0, 6))

    # ------------------------------------------------------------------ scale
    def apply_scale(self, scale: float, photo) -> None:
        """Redimensionne la tranche et tous ses éléments proportionnellement."""
        self.scale = scale
        self.photo = photo
        self.configure(
            width=max(40, round(CELL_WIDTH * scale)),
            height=max(24, round(CELL_HEIGHT * scale)),
        )
        gap = max(1, round(2 * scale))
        self.top.pack_configure(
            padx=max(2, round(8 * scale)),
            pady=(max(2, round(8 * scale)), gap),
        )
        self.icon.set_size(max(10, round(ICON_SIZE * scale)))
        self.mute_btn.set_size(max(12, round(MUTE_SIZE * scale)))
        self.slider.configure(height=max(10, round(SLIDER_HEIGHT * scale)))
        self.slider.set_scale(scale)
        self.slider.pack_configure(
            padx=max(2, round(6 * scale)),
            pady=(gap, gap),
        )
        self.meter.configure(height=max(3, round(METER_HEIGHT * scale)))
        self.meter.set_scale(scale)
        self.meter.pack_configure(
            padx=max(2, round(6 * scale)),
            pady=(0, max(2, round(6 * scale))),
        )
        self._refresh_icon()

    def _refresh_icon(self) -> None:
        if self._icon_kind == "speaker":
            self.icon.set_speaker()
        elif self._icon_kind == "photo" and self.photo is not None:
            self.icon.set_photo(self.photo)
        else:
            self.icon.set_letter(self._icon_letter)

    # ------------------------------------------------------------------ data
    def update_channel(self, channel) -> None:
        self._icon_letter = channel.name or "?"
        if channel.is_system:
            self._icon_kind = "speaker"
        elif self.png is not None:
            self._icon_kind = "photo"
        else:
            self._icon_kind = "letter"
        self._refresh_icon()
        if not self.slider.dragging:
            self._volume = channel.volume
            self.slider.set_value(channel.volume)
        self._muted = channel.muted
        self.mute_btn.set_active(channel.muted)
        # Application ouverte mais silencieuse : le volume est mémorisé et
        # appliqué dès que la session audio démarre.
        self.slider.set_enabled(True)

    def set_peak(self, level: float) -> None:
        self.meter.set_level(level)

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
        self._items: dict[str, int] = {}
        self._order: list[str] = []
        self._scale = 1.0
        self._columns = 1
        self._geo_job = None
        self._layout_job = None
        self._photo_cache: dict[tuple[str, int], object] = {}
        self.title(tr("Mini mixer — OpenWinMixer"))
        self.configure(bg=BG)
        self.on_top = app.config.mini_on_top
        self.attributes("-topmost", self.on_top)
        self.minsize(180, 90)
        logo = os.path.join(ASSETS_DIR, "logo.ico")
        if os.path.isfile(logo):
            try:
                self.iconbitmap(logo)
            except tk.TclError:
                pass
        self.protocol("WM_DELETE_WINDOW", self.close)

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
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.vbar.grid(row=0, column=1, sticky="ns")
        self.hbar.grid(row=1, column=0, sticky="ew")
        self.vbar.grid_remove()
        self.hbar.grid_remove()
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Barre supérieure dessinée dans le canvas : elle suit le zoom.
        self.top_btn = IconButton(self.canvas, "pin", self._toggle_topmost, bg=BG)
        self._top_item = self.canvas.create_window(
            0, 0, window=self.top_btn, anchor="ne"
        )
        self.top_btn.set_active(self.on_top)
        self.refresh_btn = IconButton(
            self.canvas, "refresh", self._refresh, bg=BG
        )
        self._refresh_item = self.canvas.create_window(
            0, 0, window=self.refresh_btn, anchor="ne"
        )

        # Curseur Général (volume principal) tout en haut du mini mixer.
        self.master_bar = MiniMaster(self.canvas, app)
        self._master_item = self.canvas.create_window(
            0, 0, window=self.master_bar, anchor="nw"
        )

        # Poignée de redimensionnement, toujours visible dans le coin.
        self.grip = ResizeGrip(self, self)
        self.grip.place(relx=1.0, rely=1.0, x=-1, y=-1, anchor="se")
        tk.Misc.tkraise(self.grip)

        self.canvas.bind("<Configure>", self._on_resize)
        self.bind("<Configure>", self._on_configure)
        self._bind_wheel(self.canvas)
        self._bind_wheel(self.top_btn)
        self._bind_wheel(self.refresh_btn)
        self._bind_wheel(self.master_bar)

        geometry = app.config.mini_geometry
        if not geometry:
            width, height = 520, 250
            screen_w = self.winfo_screenwidth()
            screen_h = self.winfo_screenheight()
            x = max(0, screen_w - width - 32)
            y = max(0, screen_h - height - 110)
            geometry = f"{width}x{height}+{x}+{y}"
        self.geometry(geometry)
        apply_dark_titlebar(self)

    def retranslate(self) -> None:
        """Met à jour les textes du mini mixer après un changement de langue."""
        self.title(tr("Mini mixer — OpenWinMixer"))
        self.master_bar.retranslate()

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
    @staticmethod
    def _best_fit(count: int, avail_w: float, avail_h: float):
        """Grille qui donne la plus grande échelle dans l'espace disponible."""
        best = None
        for columns in range(1, count + 1):
            rows = math.ceil(count / columns)
            natural_w = columns * CELL_WIDTH + (columns - 1) * GAP
            natural_h = TOPBAR + rows * CELL_HEIGHT + (rows - 1) * GAP
            raw = min(avail_w / natural_w, avail_h / natural_h)
            scale = max(MIN_SCALE, min(MAX_SCALE, raw))
            score = (round(scale, 4), -rows, -columns)
            if best is None or score > best[0]:
                best = (score, columns, natural_w, natural_h, scale)
        return best[1], best[2], best[3], best[4]

    def _on_resize(self, _event=None) -> None:
        self._schedule_relayout()

    def _schedule_relayout(self) -> None:
        if self._layout_job is not None:
            return
        try:
            self._layout_job = self.after(16, self._relayout)
        except tk.TclError:
            self._layout_job = None

    def _relayout(self) -> None:
        self._layout_job = None
        try:
            width = self.winfo_width()
            height = self.winfo_height()
        except tk.TclError:
            return
        if width < 8 or height < 8:
            return
        count = len(self._order)
        if count == 0:
            self.vbar.grid_remove()
            self.hbar.grid_remove()
            self._apply_geometry(
                1.0, 1, float(width), 0.0, 0.0, 0.0, float(width), float(height)
            )
            return
        avail_w, avail_h = float(width), float(height)
        columns, natural_w, natural_h, scale = self._best_fit(
            count, avail_w, avail_h
        )
        need_h = need_v = False
        for _ in range(4):
            columns, natural_w, natural_h, scale = self._best_fit(
                count, avail_w, avail_h
            )
            need_h = natural_w * scale > avail_w + 0.5
            need_v = natural_h * scale > avail_h + 0.5
            next_w = width - (SCROLLBAR if need_v else 0)
            next_h = height - (SCROLLBAR if need_h else 0)
            if next_w == avail_w and next_h == avail_h:
                break
            avail_w, avail_h = float(next_w), float(next_h)
        if need_v:
            self.vbar.grid()
        else:
            self.vbar.grid_remove()
        if need_h:
            self.hbar.grid()
        else:
            self.hbar.grid_remove()
        content_w = natural_w * scale
        content_h = natural_h * scale
        offset_x = max(0.0, (avail_w - content_w) / 2.0)
        offset_y = max(0.0, (avail_h - content_h) / 2.0)
        self._apply_geometry(
            scale,
            columns,
            offset_x,
            offset_y,
            content_w,
            content_h,
            avail_w,
            avail_h,
        )

    def _apply_geometry(
        self,
        scale: float,
        columns: int,
        offset_x: float,
        offset_y: float,
        content_w: float,
        content_h: float,
        vis_w: float,
        vis_h: float,
    ) -> None:
        self._scale = scale
        self._columns = columns
        button = max(16, round(BUTTON_SIZE * scale))
        self.top_btn.set_size(button)
        self.refresh_btn.set_size(button)
        if self._order:
            right = offset_x + content_w
            top = offset_y
        else:
            right = vis_w
            top = 0.0
        margin = 4 * scale
        self.canvas.coords(
            self._top_item, round(right - margin), round(top + margin)
        )
        self.canvas.coords(
            self._refresh_item,
            round(right - (4 + BUTTON_SIZE + 2) * scale),
            round(top + margin),
        )
        # Barre Général pleine largeur, juste sous l'épingle et le ↻.
        if self._order:
            master_x = offset_x
            master_y = offset_y + 36 * scale
            master_w = content_w
        else:
            master_x = 4.0
            master_y = 4.0
            master_w = max(0.0, vis_w - 8.0)
        self.canvas.coords(
            self._master_item, round(master_x), round(master_y)
        )
        self.canvas.itemconfigure(
            self._master_item,
            width=max(40, round(master_w)),
            height=max(16, round(MASTER_HEIGHT * scale)),
        )
        if abs(self.master_bar.scale - scale) > 0.002:
            self.master_bar.apply_scale(scale)
        index = 0
        for key in self._order:
            cell = self.cells.get(key)
            item = self._items.get(key)
            if cell is None or item is None:
                continue
            row, col = divmod(index, columns)
            index += 1
            x = offset_x + col * (CELL_WIDTH + GAP) * scale
            y = offset_y + (TOPBAR + row * (CELL_HEIGHT + GAP)) * scale
            self.canvas.coords(item, round(x), round(y))
            self.canvas.itemconfigure(
                item,
                width=round(CELL_WIDTH * scale),
                height=round(CELL_HEIGHT * scale),
            )
            icon_size = max(10, round(ICON_SIZE * scale))
            photo = self._photo_for(key, cell.png, icon_size)
            if (
                abs(cell.scale - scale) > 0.002
                or (cell.photo is None and photo is not None)
            ):
                cell.apply_scale(scale, photo)
        region_w = max(vis_w, offset_x + content_w)
        region_h = max(vis_h, offset_y + content_h)
        self.canvas.configure(scrollregion=(0, 0, region_w, region_h))

    def _photo_for(self, key: str, png, size: int):
        if png is None:
            return None
        cache_key = (key, size)
        if cache_key in self._photo_cache:
            return self._photo_cache[cache_key]
        if len(self._photo_cache) > 600:
            self._photo_cache.clear()
        photo = _scaled_photo(png, size)
        self._photo_cache[cache_key] = photo
        return photo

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
        for item in self._items.values():
            try:
                self.canvas.delete(item)
            except tk.TclError:
                pass
        self._items.clear()
        for cell in self.cells.values():
            cell.destroy()
        self.cells.clear()
        for channel in channels:
            png = None if channel.is_system else self.app._icon_png_for(channel)
            cell = MiniChannel(self.canvas, self.app, channel.key, png)
            item = self.canvas.create_window(
                0,
                0,
                window=cell,
                anchor="nw",
                width=CELL_WIDTH,
                height=CELL_HEIGHT,
            )
            self._items[channel.key] = item
            self._bind_wheel(cell)
            self.cells[channel.key] = cell
        self._relayout()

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
