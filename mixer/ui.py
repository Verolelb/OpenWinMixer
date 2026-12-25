"""OpenWinMixer — fenêtre principale de la table de mixage."""

from __future__ import annotations

import base64
import ctypes
import os
import queue
import sys
import threading
import time
import traceback
import tkinter as tk
import webbrowser
from tkinter import messagebox, ttk

from . import __version__, startup, updater
from .i18n import (
    LANGUAGES,
    font_family,
    language_label,
    set_language,
    tr,
    ui_font,
)
from .audio import (
    ALL_DEVICES,
    FLOW_CAPTURE,
    FLOW_RENDER,
    AudioBackend,
    Channel,
    SessionWatcher,
)
from .config import Config, log_path
from .mini import MiniMixer
from .tray import TrayIcon
from .widgets import (
    ACCENT,
    BG,
    DIM,
    MUTED,
    PANEL,
    RED,
    ROW,
    TEXT,
    AppIcon,
    IconButton,
    PeakMeter,
    PillButton,
    ScrollFrame,
    Slider,
    apply_dark_titlebar,
)
from .wininfo import (
    WindowApp,
    app_display_name,
    apply_app_icon,
    bundled_icon_png,
    extract_icon_png,
    free_app_icons,
    parent_window,
    acquire_single_instance,
    restore_existing_instance,
    set_app_user_model_id,
    visible_apps,
)

ASSETS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets"
)
WINDOW_TITLE = "OpenWinMixer — table de mixage Windows"
DONATE_URL = "https://paypal.me/NicolasDEROUSSEAUX"


def window_title() -> str:
    return tr(WINDOW_TITLE)


def enable_dpi_awareness() -> None:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def short_device(name: str, limit: int = 24) -> str:
    name = name.strip()
    return name if len(name) <= limit else name[: limit - 1] + "…"


def log_exception(exc_type, exc_value, tb) -> None:
    try:
        path = log_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as stream:
            stream.write(time.strftime("\n[%Y-%m-%d %H:%M:%S]\n"))
            traceback.print_exception(exc_type, exc_value, tb, file=stream)
    except Exception:
        pass


class ChannelRow(tk.Frame):
    """Une tranche : icône, nom, curseur, VU-mètre, mute, épingle."""

    def __init__(
        self,
        master,
        key: str,
        photo,
        on_volume,
        on_volume_commit,
        on_mute,
        on_pin,
        on_route,
        on_remove,
    ) -> None:
        super().__init__(
            master,
            bg=ROW,
            highlightthickness=1,
            highlightbackground="#252932",
            highlightcolor="#252932",
        )
        self.key = key
        self._photo = photo
        self._on_volume = on_volume
        self._on_volume_commit = on_volume_commit
        self._on_mute = on_mute
        self._on_pin = on_pin
        self._on_route = on_route
        self._on_remove = on_remove
        self._route_shown = False
        self._volume = 1.0
        self._muted = False
        self._system = False

        self.grid_columnconfigure(2, weight=1)

        self.icon = AppIcon(self, bg=ROW, size=34)
        self.icon.grid(row=0, column=0, rowspan=2, padx=(12, 12), pady=12)

        self.text = tk.Frame(self, bg=ROW)
        self.text.grid(row=0, column=1, rowspan=2, sticky="w")
        self.name = tk.Label(
            self.text,
            text="",
            bg=ROW,
            fg=TEXT,
            font=ui_font(10, bold=True),
            anchor="w",
            width=30,
        )
        self.name.pack(anchor="w")
        self.sub = tk.Label(
            self.text,
            text="",
            bg=ROW,
            fg=MUTED,
            font=ui_font(8),
            anchor="w",
            width=40,
        )
        self.sub.pack(anchor="w", pady=(2, 0))

        self.route_btn = tk.Label(
            self.text,
            text="",
            bg="#20242e",
            fg=MUTED,
            font=ui_font(8),
            padx=8,
            pady=2,
            cursor="hand2",
            anchor="w",
        )
        self.route_btn.bind(
            "<Button-1>", lambda _event: self._on_route(self.key)
        )
        self.route_btn.bind(
            "<Enter>",
            lambda _event: self.route_btn.configure(bg="#2b3244", fg=TEXT),
        )
        self.route_btn.bind(
            "<Leave>",
            lambda _event: self.route_btn.configure(bg="#20242e", fg=MUTED),
        )

        self.controls = tk.Frame(self, bg=ROW)
        self.controls.grid(
            row=0, column=2, rowspan=2, sticky="ew", padx=(6, 10), pady=(11, 9)
        )
        self.slider = Slider(
            self.controls,
            value=1.0,
            bg=ROW,
            on_change=self._change,
            on_release=self._release,
        )
        self.slider.pack(fill="x")
        self.meter = PeakMeter(self.controls, bg=ROW)
        self.meter.pack(fill="x", pady=(2, 0))

        self.pct = tk.Label(
            self,
            text="100 %",
            bg=ROW,
            fg=TEXT,
            font=ui_font(10, bold=True),
            width=5,
            anchor="e",
        )
        self.pct.grid(row=0, column=3, rowspan=2, padx=(0, 6))

        self.mute_btn = IconButton(self, "mute", self._toggle_mute, bg=ROW)
        self.mute_btn.grid(row=0, column=4, rowspan=2, padx=(0, 2))
        self.pin_btn = IconButton(self, "pin", self._toggle_pin, bg=ROW)
        self.pin_btn.grid(row=0, column=5, rowspan=2, padx=(0, 2))
        self.remove_btn = IconButton(self, "remove", self._remove, bg=ROW)
        self.remove_btn.grid(row=0, column=6, rowspan=2, padx=(0, 12))

    # ------------------------------------------------------------------ update
    def update_channel(
        self,
        channel: Channel,
        show_device: bool,
        allow_pin: bool = True,
        flow: str = FLOW_RENDER,
        show_route: bool = True,
    ) -> None:
        self._system = channel.is_system
        self.name.configure(text=channel.name or tr("Application"))
        self.sub.configure(text=self._subtitle(channel, show_device, flow))
        self._update_route(channel, flow, show_route)

        if channel.is_system:
            self.icon.set_speaker()
        elif self._photo is not None:
            self.icon.set_photo(self._photo)
        else:
            self.icon.set_letter(channel.name)

        if channel.is_system or not allow_pin:
            self.pin_btn.grid_remove()
        else:
            self.pin_btn.grid()
        if channel.is_system:
            self.remove_btn.grid_remove()
        else:
            self.remove_btn.grid()

        if not self.slider.dragging:
            self._volume = channel.volume
            self.slider.set_value(channel.volume)
            self.pct.configure(text=f"{int(round(channel.volume * 100))} %")
        self._muted = channel.muted
        self.mute_btn.set_active(channel.muted)
        self.pin_btn.set_active(channel.pinned and allow_pin)
        # Une application ouverte mais encore silencieuse reste réglable : le
        # volume choisi est appliqué dès que sa session audio démarre.
        self.slider.set_enabled(True)

    def _update_route(
        self, channel: Channel, flow: str, show_route: bool
    ) -> None:
        if channel.is_system or not show_route:
            if self._route_shown:
                self.route_btn.pack_forget()
                self._route_shown = False
            return
        prefix = tr("Entrée") if flow == FLOW_CAPTURE else tr("Sortie")
        if channel.route_device_name:
            text = f"{prefix} · {short_device(channel.route_device_name, 30)}   ▾"
        elif channel.default_device_name:
            default = short_device(channel.default_device_name, 22)
            text = f"{prefix} · {tr('Par défaut ({name})', name=default)}   ▾"
        else:
            text = f"{prefix} · {tr('Par défaut')}   ▾"
        self.route_btn.configure(text=text)
        if not self._route_shown:
            self.route_btn.pack(anchor="w", pady=(6, 0))
            self._route_shown = True

    def _subtitle(self, channel: Channel, show_device: bool, flow: str = FLOW_RENDER) -> str:
        parts: list[str] = []
        if channel.is_system:
            parts.append(tr("Sons système Windows"))
        elif channel.exe:
            parts.append(os.path.basename(channel.exe))
            base_name = app_display_name(channel.exe)
            if channel.name and channel.name.casefold() != base_name.casefold():
                parts.append(base_name)
        else:
            parts.append(tr("application"))
        if channel.pids:
            parts.append(f"PID {channel.pids[0]}")
        if channel.has_session:
            parts.append(tr("en lecture") if channel.active else tr("silencieux"))
            if channel.session_count > 1:
                parts.append(tr("{count} sessions", count=channel.session_count))
            if show_device and len(channel.device_names) == 1:
                parts.append(short_device(channel.device_names[0]))
        elif channel.device_names:
            if channel.active:
                parts.append(tr("en lecture"))
            parts.append(
                tr(
                    "sur {devices}",
                    devices=short_device(" / ".join(channel.device_names)),
                )
            )
        else:
            parts.append(
                tr("en attente de micro")
                if flow == FLOW_CAPTURE
                else tr("en attente d'audio")
            )
        return "  ·  ".join(parts)

    def set_peak(self, level: float) -> None:
        self.meter.set_level(level)

    # ------------------------------------------------------------------ events
    def _change(self, value: float) -> None:
        self._volume = value
        self.pct.configure(text=f"{int(round(value * 100))} %")
        self._on_volume(self.key, value)

    def _release(self, value: float) -> None:
        self._on_volume_commit(self.key, value)

    def _toggle_mute(self) -> None:
        new_state = not self._muted
        self._muted = new_state
        self.mute_btn.set_active(new_state)
        self._on_mute(self.key, new_state)

    def _toggle_pin(self) -> None:
        self._on_pin(self.key)

    def _remove(self) -> None:
        self._on_remove(self.key)

    def bind_wheel(self, handler) -> None:
        def bind(widget) -> None:
            widget.bind("<MouseWheel>", handler, add="+")
            for child in widget.winfo_children():
                bind(child)

        bind(self)


class AddAppDialog(tk.Toplevel):
    """Liste des applications ouvertes pour les épingler dans la table."""

    WIDTH = 620
    HEIGHT = 560

    def __init__(self, app: "MixerApp") -> None:
        super().__init__(app.root)
        self.app = app
        self.title(tr("Ajouter une application"))
        logo = os.path.join(ASSETS_DIR, "logo.ico")
        if os.path.isfile(logo):
            try:
                self.iconbitmap(logo)
            except tk.TclError:
                pass
        self.configure(bg=BG)
        self.resizable(False, True)
        self.transient(app.root)
        self.flow = app.flow
        self._apps: list = []
        self._visible: list = []

        container = tk.Frame(self, bg=BG)
        container.pack(fill="both", expand=True, padx=22, pady=18)

        tk.Label(
            container,
            text=tr("Ajouter une application"),
            bg=BG,
            fg=TEXT,
            font=ui_font(15, bold=True),
        ).pack(anchor="w")
        if self.flow == FLOW_CAPTURE:
            description = tr(
                "Choisissez une application ouverte : elle restera dans la table, "
                "même quand elle n'utilise pas le micro, avec le volume que vous réglez."
            )
        else:
            description = tr(
                "Choisissez une application ouverte : elle restera dans la table, "
                "même quand elle ne joue aucun son, avec le volume que vous réglez."
            )
        tk.Label(
            container,
            text=description,
            bg=BG,
            fg=MUTED,
            font=ui_font(9),
            wraplength=560,
            justify="left",
        ).pack(anchor="w", pady=(4, 12))

        self.search_var = tk.StringVar()
        search = tk.Entry(
            container,
            textvariable=self.search_var,
            bg="#1e2128",
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat",
            font=ui_font(10),
        )
        search.pack(fill="x", ipady=8, padx=1)
        search.bind("<KeyRelease>", lambda _event: self._filter())

        wrap = tk.Frame(container, bg=BG)
        wrap.pack(fill="both", expand=True, pady=(12, 12))

        self.listbox = tk.Listbox(
            wrap,
            bg="#171a20",
            fg=TEXT,
            selectbackground=ACCENT,
            selectforeground="#ffffff",
            activestyle="none",
            highlightthickness=0,
            bd=0,
            font=ui_font(10),
            exportselection=False,
        )
        scrollbar = ttk.Scrollbar(
            wrap,
            orient="vertical",
            command=self.listbox.yview,
            style="Mixer.Vertical.TScrollbar",
        )
        self.listbox.configure(yscrollcommand=scrollbar.set)
        self.listbox.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.listbox.bind("<Double-Button-1>", lambda _event: self._add_selected())
        self.listbox.bind("<Return>", lambda _event: self._add_selected())

        footer = tk.Frame(container, bg=BG)
        footer.pack(fill="x")
        self.count_label = tk.Label(
            footer, text="", bg=BG, fg=DIM, font=ui_font(8)
        )
        self.count_label.pack(side="left")
        PillButton(
            footer,
            tr("Épingler"),
            self._add_selected,
            bg=BG,
            fill="#2f6df6",
            hover="#4a80ff",
            fg="#ffffff",
            height=32,
            padx=18,
        ).pack(side="right")
        PillButton(
            footer,
            tr("Annuler"),
            self.destroy,
            bg=BG,
            fill="#242833",
            hover="#303646",
            fg=TEXT,
            height=32,
        ).pack(side="right", padx=(0, 8))

        self.bind("<Escape>", lambda _event: self.destroy())

        pinned = set(self.app.config.pinned_for(self.flow))
        hidden = self.app.config.hidden.get(self.flow, {})
        hidden_keys = set(hidden)
        apps: list[WindowApp] = []
        seen: set[str] = set()
        for key, entry in hidden.items():
            exe = str(entry.get("exe") or "")
            name = str(entry.get("name") or exe or key)
            apps.append(WindowApp(name=name, exe=exe or key, title=name, pid=0))
            seen.add((exe or key).lower())
        for item in visible_apps():
            low = item.exe.lower()
            if low in seen:
                continue
            if low in pinned and low not in hidden_keys:
                continue
            apps.append(item)
            seen.add(low)
        self._apps = apps
        self._filter()

        self.update_idletasks()
        x = self.app.root.winfo_rootx() + max(
            0, (self.app.root.winfo_width() - self.WIDTH) // 2
        )
        y = self.app.root.winfo_rooty() + 60
        self.geometry(f"{self.WIDTH}x{self.HEIGHT}+{x}+{y}")
        self.grab_set()
        apply_dark_titlebar(self)
        self.after(80, search.focus_set)

    def _filter(self) -> None:
        needle = self.search_var.get().strip().casefold()
        if needle:
            self._visible = [
                a
                for a in self._apps
                if needle in a.name.casefold()
                or needle in a.exe.casefold()
                or needle in app_display_name(a.exe).casefold()
            ]
        else:
            self._visible = list(self._apps)
        self.listbox.delete(0, "end")
        for item in self._visible:
            base = app_display_name(item.exe)
            if item.name.casefold() != base.casefold():
                label = f"{item.name}    ·    {base}"
            else:
                label = f"{item.name}    ·    {os.path.basename(item.exe)}"
            self.listbox.insert("end", label)
        if self._visible:
            self.listbox.selection_set(0)
        else:
            self.listbox.insert("end", tr("Aucune application trouvée"))
        self.count_label.configure(
            text=tr(
                "{count} application(s) ouverte(s)",
                count=len(self._visible),
            )
        )

    def _add_selected(self) -> None:
        if not self._visible:
            return
        selection = self.listbox.curselection()
        if not selection or selection[0] >= len(self._visible):
            return
        item = self._visible[selection[0]]
        self.app.pin_app(item.exe, item.name, self.flow)
        self.destroy()


class MixerApp:
    """Fenêtre et boucle de rafraîchissement."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.config = Config()
        set_language(self.config.language)
        self.backend = AudioBackend(self.config)
        self.session_watcher = SessionWatcher()
        self.session_watcher.start()
        self.flow = FLOW_RENDER
        self.filters = {
            FLOW_RENDER: self.config.device_id
            or self.backend.default_device_id(FLOW_RENDER)
            or ALL_DEVICES,
            FLOW_CAPTURE: self.config.capture_device_id
            or self.backend.default_device_id(FLOW_CAPTURE)
            or ALL_DEVICES,
        }
        self.device_filter = self.filters[FLOW_RENDER]
        self.icons: dict[str, tk.PhotoImage | None] = {}
        self.icon_pngs: dict[str, bytes | None] = {}
        self.rows: dict[str, ChannelRow] = {}
        self._signature = None
        self._device_labels: list[str] = []
        self._error = ""
        self._notice = ""
        self._notice_until = 0.0
        self._update_busy = False
        self._update_queue: queue.Queue = queue.Queue()
        self._update_poll_job = None
        self._startup_check_job = None
        self._startup_check_pending = False
        self._pending_update: dict | None = None
        self._refreshing = False
        self._save_job = None
        self._meter_job = None
        self._refresh_job = None
        self._activity_job = None
        self._window_icon = None
        self._window_icons: list = []
        self._logo_photo = None
        self._apps_signature = None
        self.tray = None
        self.mini = None
        self.always_on_top = self.config.always_on_top

        self._build_window()
        self._build_ui()
        self._apply_always_on_top()
        self._apply_mode()
        self.refresh()
        self._meter_job = self.root.after(90, self._meter_tick)
        self._refresh_job = self.root.after(1200, self._auto_refresh)
        self._activity_job = self.root.after(250, self._activity_tick)
        self._startup_check_job = self.root.after(
            1500, self._startup_update_check
        )
        self.root.protocol("WM_DELETE_WINDOW", self.hide_to_tray)
        self.root.report_callback_exception = self._on_tk_error
        try:
            self.tray = TrayIcon(
                self.root,
                on_open=self.restore_from_tray,
                on_quit=self.quit_app,
                on_mini=self.open_mini,
                icon_path=os.path.join(ASSETS_DIR, "logo.ico"),
            )
        except Exception:
            self.tray = None

    # ------------------------------------------------------------------ window
    def _build_window(self) -> None:
        self.root.title(window_title())
        self.root.configure(bg=BG)
        self.root.geometry("980x700")
        self.root.minsize(890, 540)
        default_font = "{%s} 9" % font_family()
        self.root.option_add("*Font", default_font)
        self.root.option_add("*TCombobox*Listbox.background", "#1c1f27")
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT)
        self.root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
        self.root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
        self.root.option_add("*TCombobox*Listbox.font", default_font)
        self._configure_style()
        self._set_window_icon()
        apply_dark_titlebar(self.root)

    def _configure_style(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "Mixer.TCombobox",
            fieldbackground=PANEL,
            background=PANEL,
            foreground=TEXT,
            arrowcolor=MUTED,
            bordercolor="#2c303a",
            lightcolor="#2c303a",
            darkcolor="#2c303a",
            padding=(8, 5),
            relief="flat",
        )
        style.map(
            "Mixer.TCombobox",
            fieldbackground=[("readonly", PANEL)],
            foreground=[("readonly", TEXT)],
            selectbackground=[("readonly", PANEL)],
            selectforeground=[("readonly", TEXT)],
            bordercolor=[("focus", "#3b4250")],
        )
        style.configure(
            "Mixer.Vertical.TScrollbar",
            background="#2a2e39",
            troughcolor=BG,
            bordercolor=BG,
            arrowcolor=MUTED,
            lightcolor="#2a2e39",
            darkcolor="#2a2e39",
            width=9,
        )
        style.map(
            "Mixer.Vertical.TScrollbar",
            background=[("active", "#3a3f4c")],
        )
        style.configure(
            "Mixer.Horizontal.TScrollbar",
            background="#2a2e39",
            troughcolor=BG,
            bordercolor=BG,
            arrowcolor=MUTED,
            lightcolor="#2a2e39",
            darkcolor="#2a2e39",
            width=9,
        )
        style.map(
            "Mixer.Horizontal.TScrollbar",
            background=[("active", "#3a3f4c")],
        )

    def _set_window_icon(self) -> None:
        logo = os.path.join(ASSETS_DIR, "logo.ico")
        if os.path.isfile(logo):
            try:
                self.root.iconbitmap(logo)
                self.root.iconbitmap(default=logo)
            except tk.TclError:
                pass
            try:
                hwnd = parent_window(self.root.winfo_id())
                self._window_icons = apply_app_icon(hwnd, logo)
                if self._window_icons:
                    return
            except Exception:
                pass
        system_root = os.environ.get("SystemRoot", r"C:\Windows")
        for candidate in (
            os.path.join(system_root, "System32", "AudioSrv.dll"),
            sys.executable,
        ):
            png = extract_icon_png(candidate)
            if not png:
                continue
            try:
                photo = tk.PhotoImage(
                    data=base64.b64encode(png).decode("ascii")
                )
                self.root.iconphoto(True, photo)
                self._window_icon = photo
                return
            except Exception:
                continue

    # ------------------------------------------------------------------ layout
    def _build_ui(self) -> None:
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=22, pady=(16, 0))

        top = tk.Frame(header, bg=BG)
        top.pack(fill="x")
        logo = os.path.join(ASSETS_DIR, "logo-36.png")
        if os.path.isfile(logo):
            try:
                self._logo_photo = tk.PhotoImage(file=logo)
                tk.Label(top, image=self._logo_photo, bg=BG).pack(
                    side="left", padx=(0, 11)
                )
            except tk.TclError:
                self._logo_photo = None
        tk.Label(
            top,
            text="OpenWinMixer",
            bg=BG,
            fg=TEXT,
            font=ui_font(19, bold=True),
        ).pack(side="left")
        tk.Label(
            top,
            text=f"v{__version__}",
            bg=BG,
            fg=DIM,
            font=ui_font(9),
        ).pack(side="left", padx=(8, 0), pady=(9, 0), anchor="s")

        tabs = tk.Frame(top, bg=BG)
        tabs.pack(side="left", padx=(18, 0))
        self.render_tab = PillButton(
            tabs,
            tr("Sorties"),
            lambda: self.switch_flow(FLOW_RENDER),
            bg=BG,
            fill="#20232b",
            hover="#2c313d",
            fg=TEXT,
            height=30,
            padx=14,
            active_fill="#2f6df6",
        )
        self.render_tab.pack(side="left", padx=(0, 6))
        self.capture_tab = PillButton(
            tabs,
            tr("Entrées"),
            lambda: self.switch_flow(FLOW_CAPTURE),
            bg=BG,
            fill="#20232b",
            hover="#2c313d",
            fg=TEXT,
            height=30,
            padx=14,
            active_fill="#2f6df6",
        )
        self.capture_tab.pack(side="left")

        self.add_button = PillButton(
            top,
            tr("+  Ajouter une application"),
            self.open_add_dialog,
            bg=BG,
            fill="#2f6df6",
            hover="#4a80ff",
            fg="#ffffff",
            height=34,
            padx=18,
        )
        self.add_button.pack(side="right")
        self.mini_button = PillButton(
            top,
            "Mini mixer",
            self.toggle_mini,
            bg=BG,
            fill=PANEL,
            hover="#2c313d",
            fg=TEXT,
            height=34,
            padx=16,
            active_fill="#2f6df6",
        )
        self.mini_button.pack(side="right", padx=(0, 8))
        self.subtitle = tk.Label(
            header,
            text=tr(
                "Toutes les applications qui font du son, sur toutes vos sorties audio"
            ),
            bg=BG,
            fg=MUTED,
            font=ui_font(9),
        )
        self.subtitle.pack(anchor="w", pady=(1, 14))

        controls = tk.Frame(header, bg=BG)
        controls.pack(fill="x")
        self.device_label = tk.Label(
            controls, text=tr("Sortie"), bg=BG, fg=MUTED, font=ui_font(9)
        )
        self.device_label.pack(side="left", padx=(0, 8))
        self.device_var = tk.StringVar()
        self.device_combo = ttk.Combobox(
            controls,
            textvariable=self.device_var,
            state="readonly",
            style="Mixer.TCombobox",
            width=32,
        )
        self.device_combo.pack(side="left")
        self.device_combo.bind(
            "<<ComboboxSelected>>", self._on_device_change
        )
        self.default_btn = PillButton(
            controls,
            tr("Définir par défaut"),
            self._set_default_output,
            bg=BG,
            fill=PANEL,
            hover="#2c313d",
            fg=TEXT,
            height=30,
            padx=12,
        )
        self.default_btn.pack(side="left", padx=(8, 0))

        PillButton(
            controls,
            tr("Actualiser"),
            self.refresh,
            bg=BG,
            fill=PANEL,
            hover="#2c313d",
            fg=TEXT,
        ).pack(side="right")

        self.master_mute = IconButton(
            controls, "mute", self._toggle_master_mute, bg=BG
        )
        self.master_mute.pack(side="right", padx=(6, 10))
        self.master_pct = tk.Label(
            controls,
            text="—",
            bg=BG,
            fg=TEXT,
            font=ui_font(10, bold=True),
            width=5,
            anchor="e",
        )
        self.master_pct.pack(side="right")
        self.master_slider = Slider(
            controls,
            value=1.0,
            width=140,
            bg=BG,
            on_change=self._master_volume,
            on_release=lambda _value: self._save_config(),
        )
        self.master_slider.pack(side="right", padx=(8, 4))
        tk.Label(
            controls, text=tr("Général"), bg=BG, fg=MUTED, font=ui_font(9)
        ).pack(side="right", padx=(14, 0))

        options = tk.Frame(header, bg=BG)
        options.pack(fill="x", pady=(10, 0))
        self.startup_btn = PillButton(
            options,
            tr("Démarrer avec Windows"),
            self.toggle_startup,
            bg=BG,
            fill=PANEL,
            hover="#2c313d",
            fg=TEXT,
            height=30,
            padx=12,
            active_fill="#2f6df6",
        )
        self.startup_btn.pack(side="left")
        self.startup_btn.set_active(startup.is_enabled())
        self.top_btn = PillButton(
            options,
            tr("Premier plan"),
            self.toggle_always_on_top,
            bg=BG,
            fill=PANEL,
            hover="#2c313d",
            fg=TEXT,
            height=30,
            padx=12,
            active_fill="#2f6df6",
        )
        self.top_btn.pack(side="left", padx=(8, 0))
        self.top_btn.set_active(self.always_on_top)
        self.lang_btn = PillButton(
            options,
            tr(
                "Langue : {language} ▾",
                language=language_label(self.config.language),
            ),
            self._open_language_menu,
            bg=BG,
            fill=PANEL,
            hover="#2c313d",
            fg=TEXT,
            height=30,
            padx=12,
        )
        self.lang_btn.pack(side="right")

        tk.Frame(self.root, bg="#23262e", height=1).pack(
            fill="x", padx=22, pady=(14, 0)
        )

        list_header = tk.Frame(self.root, bg=BG)
        list_header.pack(fill="x", padx=20, pady=(12, 6))
        self.section_label = tk.Label(
            list_header,
            text=tr("APPLICATIONS"),
            bg=BG,
            fg=MUTED,
            font=ui_font(8, bold=True),
        )
        self.section_label.pack(side="left")
        self.hint_label = tk.Label(
            list_header,
            text=tr("Épinglez une app pour la garder même sans son"),
            bg=BG,
            fg=DIM,
            font=ui_font(8),
        )
        self.hint_label.pack(side="right")

        status = tk.Frame(self.root, bg=BG)
        status.pack(side="bottom", fill="x", padx=22, pady=(0, 9))
        tk.Frame(self.root, bg="#23262e", height=1).pack(
            side="bottom", fill="x", padx=22
        )
        self.status_left = tk.Label(
            status,
            text="",
            bg=BG,
            fg=MUTED,
            font=ui_font(8),
            anchor="w",
        )
        self.status_left.pack(side="left")
        self.update_btn = PillButton(
            status,
            tr("Mise à jour"),
            self._check_update,
            bg=BG,
            fill=PANEL,
            hover="#2c313d",
            fg=MUTED,
            height=24,
            padx=10,
            font=ui_font(8, bold=True),
        )
        self.update_btn.pack(side="right", padx=(10, 0))
        self.coffee_button = PillButton(
            status,
            "☕  Buy me a coffee",
            self.open_donate,
            bg=BG,
            fill="#2f6df6",
            hover="#4a80ff",
            fg="#ffffff",
            height=24,
            padx=10,
            font=ui_font(8, bold=True),
        )
        self.coffee_button.pack(side="right", padx=(10, 0))
        self.status_right = tk.Label(
            status,
            text="",
            bg=BG,
            fg=DIM,
            font=ui_font(8),
            anchor="e",
        )
        self.status_right.pack(side="right", padx=(10, 0))

        self.list = ScrollFrame(self.root, BG)
        self.list.pack(fill="both", expand=True, padx=8, pady=(0, 2))

        self.empty = tk.Frame(self.list.inner, bg=BG)
        box = tk.Frame(self.empty, bg=BG)
        box.pack(pady=42)
        self.empty_title = tk.Label(
            box,
            text=tr("Aucune application audio détectée"),
            bg=BG,
            fg=TEXT,
            font=ui_font(13, bold=True),
        )
        self.empty_title.pack()
        self.empty_text = tk.Label(
            box,
            text=tr(
                "Lancez de la musique ou une conversation, ou épinglez une "
                "application ouverte pour la garder dans la table."
            ),
            bg=BG,
            fg=MUTED,
            font=ui_font(9),
            wraplength=520,
            justify="center",
        )
        self.empty_text.pack(pady=(6, 16))
        self.empty_add = PillButton(
            box,
            tr("+  Ajouter une application"),
            self.open_add_dialog,
            bg=BG,
            fill="#2f6df6",
            hover="#4a80ff",
            fg="#ffffff",
            height=34,
            padx=18,
        )
        self.empty_add.pack()
        self._bind_wheel_tree(self.empty)

    # ------------------------------------------------------------------ modes
    def switch_flow(self, flow: str) -> None:
        if flow == self.flow:
            return
        self.filters[self.flow] = self.device_filter
        self.flow = flow
        self.device_filter = self.filters.get(flow) or ALL_DEVICES
        self._device_labels = []
        self._signature = None
        self._error = ""
        self._apply_mode()
        self.refresh()
        self.list.canvas.yview_moveto(0.0)

    def _apply_mode(self) -> None:
        render = self.flow == FLOW_RENDER
        self.render_tab.set_active(render)
        self.capture_tab.set_active(not render)
        self.subtitle.configure(
            text=tr(
                "Toutes les applications qui font du son, sur toutes vos sorties audio"
            )
            if render
            else tr(
                "Micros et applications qui captent le son, avec leur volume"
            )
        )
        self.device_label.configure(
            text=tr("Sortie") if render else tr("Entrée")
        )
        self.hint_label.configure(
            text=tr("Épinglez une app pour la garder même sans son")
            if render
            else tr("Épinglez une app pour la garder même sans micro")
        )
        if not self.add_button.winfo_manager():
            self.add_button.pack(side="right", before=self.mini_button)
        if not self.empty_add.winfo_manager():
            self.empty_add.pack()
        if render:
            if not self.default_btn.winfo_manager():
                self.default_btn.pack(
                    side="left", padx=(8, 0), after=self.device_combo
                )
        else:
            self.default_btn.pack_forget()

    # ------------------------------------------------------------------ refresh
    def refresh(self) -> None:
        if self._refreshing:
            return
        self._refreshing = True
        try:
            try:
                self.backend.set_open_apps(visible_apps())
            except Exception:
                pass
            self.backend.refresh(self.device_filter, self.flow)
            self._error = self.backend.last_error
        except Exception as exc:
            self._error = tr("Erreur audio : {error}", error=exc)
        finally:
            self._refreshing = False
        self._sync_devices()
        self._sync_rows()
        self._update_master()
        self._update_status()

    def _sync_devices(self) -> None:
        all_label = (
            tr("Toutes les sorties")
            if self.flow == FLOW_RENDER
            else tr("Toutes les entrées")
        )
        labels = [all_label] + [
            device.FriendlyName for device in self.backend.devices
        ]
        if labels != self._device_labels:
            self._device_labels = labels
            self.device_combo["values"] = labels
        ids = [device.id for device in self.backend.devices]
        if self.device_filter != ALL_DEVICES and self.device_filter not in ids:
            self.device_filter = ALL_DEVICES
        index = (
            0
            if self.device_filter == ALL_DEVICES
            else ids.index(self.device_filter) + 1
        )
        self.device_combo.current(index)
        self.default_btn.set_enabled(
            self.flow == FLOW_RENDER and self.device_filter != ALL_DEVICES
        )

    def _sync_rows(self) -> None:
        channels = self.backend.channels()
        channels.sort(
            key=lambda channel: (
                0 if channel.pinned else 1,
                0 if channel.has_session else 1,
                channel.name.casefold(),
            )
        )
        signature = (
            self.flow,
            tuple(
                (
                    channel.key,
                    channel.has_session,
                    channel.active,
                    channel.pinned,
                    channel.muted,
                    channel.session_count,
                    channel.route_device_id,
                    channel.route_device_name,
                )
                for channel in channels
            ),
        )
        show_device = self.device_filter == ALL_DEVICES
        allow_pin = True
        if signature != self._signature:
            self._rebuild(channels, show_device, allow_pin)
            self._signature = signature
        else:
            for channel in channels:
                row = self.rows.get(channel.key)
                if row is not None:
                    row.update_channel(
                        channel,
                        show_device,
                        allow_pin,
                        self.flow,
                        self.backend.routing_available,
                    )
        if self.mini is not None:
            try:
                self.mini.sync(channels)
            except Exception:
                pass
        self.section_label.configure(
            text=f"{tr('APPLICATIONS')}  ·  {len(channels)}"
        )
        self._update_empty(bool(channels))

    def _rebuild(
        self, channels: list[Channel], show_device: bool, allow_pin: bool
    ) -> None:
        fraction = self.list.canvas.yview()[0]
        for row in self.rows.values():
            row.destroy()
        self.rows.clear()
        for channel in channels:
            photo = None if channel.is_system else self._icon_for(channel)
            row = ChannelRow(
                self.list.inner,
                channel.key,
                photo,
                self._volume_changed,
                self._volume_committed,
                self._mute_toggled,
                self._pin_toggled,
                self._open_route_menu,
                self._remove_channel,
            )
            row.update_channel(
                channel,
                show_device,
                allow_pin,
                self.flow,
                self.backend.routing_available,
            )
            row.pack(fill="x", padx=14, pady=(0, 6))
            row.bind_wheel(self._wheel)
            self.rows[channel.key] = row
        self.list.inner.update_idletasks()
        self.list.canvas.configure(
            scrollregion=self.list.canvas.bbox("all")
        )
        self.list.canvas.yview_moveto(fraction)

    def _update_empty(self, has_channels: bool) -> None:
        if has_channels:
            self.empty.pack_forget()
            return
        if self.flow == FLOW_CAPTURE:
            if self.backend.devices:
                title = tr("Aucune application n'utilise le micro")
                body = tr(
                    "Lance un appel, Discord ou un enregistrement : les "
                    "applications qui captent le son apparaîtront ici avec "
                    "leur propre volume. Tu peux aussi épingler une application "
                    "ouverte pour la garder dans la table."
                )
            else:
                title = tr("Aucune entrée audio détectée")
                body = tr(
                    "Branchez un micro ou une interface audio, puis relancez "
                    "OpenWinMixer."
                )
        else:
            title = tr("Aucune application audio détectée")
            body = tr(
                "Lancez de la musique ou une conversation, ou épinglez une "
                "application ouverte pour la garder dans la table."
            )
        self.empty_title.configure(text=title)
        self.empty_text.configure(text=body)
        if not self.empty.winfo_ismapped():
            self.empty.pack(fill="both", expand=True)

    def _icon_png_for(self, channel: Channel) -> bytes | None:
        name = channel.name or ""
        exe = channel.exe or ""
        if not name and not exe:
            return None
        key = f"{name.casefold()}|{exe.casefold()}"
        if key not in self.icon_pngs:
            self.icon_pngs[key] = bundled_icon_png(name) or extract_icon_png(
                exe
            )
        return self.icon_pngs[key]

    def _icon_for(self, channel: Channel):
        name = channel.name or ""
        exe = channel.exe or ""
        if not name and not exe:
            return None
        key = f"{name.casefold()}|{exe.casefold()}"
        if key in self.icons:
            return self.icons[key]
        photo = None
        png = self._icon_png_for(channel)
        if png:
            try:
                photo = tk.PhotoImage(
                    data=base64.b64encode(png).decode("ascii")
                )
                if photo.width() > 40:
                    factor = max(1, round(photo.width() / 34))
                    photo = photo.subsample(factor, factor)
            except Exception:
                photo = None
        self.icons[key] = photo
        return photo

    def _update_status(self) -> None:
        if self._error:
            self.status_left.configure(text=self._error, fg=RED)
        elif self._notice and time.monotonic() < self._notice_until:
            self.status_left.configure(text=self._notice, fg=ACCENT)
        else:
            apps = len(self.rows)
            sessions = self.backend.session_count
            active = self.backend.active_session_count
            self.status_left.configure(
                text=tr(
                    "{apps} applications  ·  {sessions} sessions audio  ·  "
                    "{active} en lecture",
                    apps=apps,
                    sessions=sessions,
                    active=active,
                ),
                fg=MUTED,
            )
        if self.device_filter == ALL_DEVICES:
            text = (
                tr("Toutes les sorties")
                if self.flow == FLOW_RENDER
                else tr("Toutes les entrées")
            )
        else:
            name = next(
                (
                    device.FriendlyName
                    for device in self.backend.devices
                    if device.id == self.device_filter
                ),
                "",
            )
            if self.flow == FLOW_RENDER:
                text = (
                    tr("Sortie : {name}", name=name)
                    if name
                    else tr("Sortie inconnue")
                )
            else:
                text = (
                    tr("Entrée : {name}", name=name)
                    if name
                    else tr("Entrée inconnue")
                )
        self.status_right.configure(text=text)

    # ------------------------------------------------------------------ actions
    def _on_device_change(self, _event=None) -> None:
        index = self.device_combo.current()
        ids = [device.id for device in self.backend.devices]
        if index <= 0:
            self.device_filter = ALL_DEVICES
        else:
            self.device_filter = ids[index - 1]
        self.filters[self.flow] = self.device_filter
        if self.flow == FLOW_RENDER:
            self.config.device_id = self.device_filter
        else:
            self.config.capture_device_id = self.device_filter
        self.config.save()
        self.refresh()

    def _set_default_output(self) -> None:
        if self.flow != FLOW_RENDER or self.device_filter == ALL_DEVICES:
            return
        problem = self.backend.set_default_device(self.device_filter)
        if problem:
            self._error = problem
            self._update_status()
            return
        name = self.backend.device_name(FLOW_RENDER, self.device_filter)
        self._error = ""
        self._notice = tr(
            "Sortie par défaut Windows : {name}",
            name=name or tr("périphérique sélectionné"),
        )
        self._notice_until = time.monotonic() + 4.0
        self.refresh()

    def _set_notice(self, text: str, seconds: float = 5.0) -> None:
        self._notice = text
        self._notice_until = time.monotonic() + seconds if text else 0.0
        self._update_status()

    def _set_update_busy(self, busy: bool) -> None:
        self._update_busy = busy
        self.update_btn.set_enabled(not busy)

    def _startup_update_check(self) -> None:
        """Vérification silencieuse au démarrage (aucune fenêtre si à jour)."""
        self._startup_check_job = None
        if self._update_busy or self._startup_check_pending:
            return
        self._startup_check_pending = True

        def worker() -> None:
            try:
                info = updater.fetch_latest_release(timeout=6.0)
                self._update_queue.put(("startup", info))
            except Exception:
                self._update_queue.put(("startup_error", ""))

        self._start_update_worker(worker)

    def _check_update(self) -> None:
        if self._update_busy:
            return
        if self._pending_update is not None:
            self._on_update_checked(self._pending_update)
            return
        self._set_update_busy(True)
        self._set_notice(tr("Recherche de mise à jour…"), 30.0)
        self._start_update_worker(self._update_check_worker)

    def _start_update_worker(self, worker) -> None:
        threading.Thread(target=worker, daemon=True).start()
        if self._update_poll_job is None:
            self._update_poll_job = self.root.after(100, self._poll_update)

    def _update_check_worker(self) -> None:
        try:
            info = updater.fetch_latest_release()
            self._update_queue.put(("checked", info))
        except Exception as exc:
            self._update_queue.put(
                (
                    "error",
                    tr("Vérification impossible : {error}", error=exc),
                )
            )

    def _poll_update(self) -> None:
        self._update_poll_job = None
        try:
            while True:
                kind, payload = self._update_queue.get_nowait()
                self._handle_update_event(kind, payload)
        except queue.Empty:
            pass
        except tk.TclError:
            return
        if self._update_busy or self._startup_check_pending:
            try:
                self._update_poll_job = self.root.after(
                    100, self._poll_update
                )
            except tk.TclError:
                pass

    def _handle_update_event(self, kind: str, payload) -> None:
        if kind == "startup_error":
            self._startup_check_pending = False
        elif kind == "startup":
            self._startup_check_pending = False
            self._on_startup_update(payload)
        elif kind == "error":
            self._set_update_busy(False)
            self._set_notice("")
            messagebox.showerror(
                tr("Mise à jour"), str(payload), parent=self.root
            )
        elif kind == "checked":
            self._on_update_checked(payload)
        elif kind == "downloaded":
            self._on_update_downloaded(payload)

    def _on_startup_update(self, info: dict) -> None:
        latest = str(info.get("version") or "")
        if not updater.is_newer(latest, __version__):
            return
        self._pending_update = info
        self.update_btn.set_text(tr("Mise à jour {version}", version=latest))
        self._set_notice(
            tr("Mise à jour disponible : {version}", version=latest), 12.0
        )

    def _on_update_checked(self, info: dict) -> None:
        self._set_update_busy(False)
        self._set_notice("")
        latest = str(info.get("version") or "")
        current = __version__
        if not updater.is_newer(latest, current):
            self._pending_update = None
            self.update_btn.set_text(tr("Mise à jour"))
            messagebox.showinfo(
                tr("Mise à jour"),
                tr(
                    "OpenWinMixer est à jour (version {version}).",
                    version=current,
                ),
                parent=self.root,
            )
            return
        self._pending_update = info
        self.update_btn.set_text(tr("Mise à jour {version}", version=latest))
        mode = updater.install_mode()
        page = str(info.get("html_url") or updater.RELEASES_PAGE)
        if mode == "source":
            if messagebox.askyesno(
                tr("Mise à jour"),
                tr(
                    "Une nouvelle version est disponible : {latest}.\n"
                    "Version actuelle : {current}.\n\n"
                    "La mise à jour automatique fonctionne avec l'installateur "
                    "ou l'exe portable.\nOuvrir la page GitHub Releases ?",
                    latest=latest,
                    current=current,
                ),
                parent=self.root,
            ):
                try:
                    webbrowser.open(page)
                except Exception:
                    pass
            return
        asset_kind = (
            updater.SETUP_ASSET
            if mode == "setup"
            else updater.PORTABLE_ASSET
        )
        assets = info.get("assets") or {}
        asset_name = updater.find_asset(assets, asset_kind, latest)
        asset = assets.get(asset_name) if asset_name else None
        if not asset or not asset.get("url"):
            wanted = f"{asset_kind}-{latest.lstrip('vV')}.exe"
            messagebox.showerror(
                tr("Mise à jour"),
                tr(
                    "Le fichier {wanted} est absent de cette version.",
                    wanted=wanted,
                ),
                parent=self.root,
            )
            return
        if mode == "setup":
            action = tr(
                "Télécharger et installer la mise à jour maintenant ?\n\n"
                "OpenWinMixer va se fermer, s'installer puis redémarrer."
            )
        else:
            action = tr(
                "Télécharger et remplacer ce fichier OpenWinMixer.exe ?\n\n"
                "L'application va se fermer, remplacer son exécutable "
                "puis redémarrer."
            )
        if not messagebox.askyesno(
            tr("Mise à jour"),
            tr(
                "Une nouvelle version est disponible : {latest}.\n"
                "Version actuelle : {current}.\n\n{action}",
                latest=latest,
                current=current,
                action=action,
            ),
            parent=self.root,
        ):
            return
        self._set_update_busy(True)
        self._set_notice(tr("Téléchargement de la mise à jour…"), 300.0)

        def worker() -> None:
            try:
                path = updater.download_asset(asset)
                self._update_queue.put(
                    ("downloaded", {"path": path, "mode": mode})
                )
            except Exception as exc:
                self._update_queue.put(
                    (
                        "error",
                        tr("Téléchargement impossible : {error}", error=exc),
                    )
                )

        self._start_update_worker(worker)

    def _on_update_downloaded(self, payload: dict) -> None:
        try:
            if payload.get("mode") == "setup":
                updater.launch_installer_update(str(payload.get("path")))
            else:
                updater.launch_portable_update(
                    str(payload.get("path")), sys.executable
                )
        except Exception as exc:
            self._set_update_busy(False)
            self._set_notice("")
            messagebox.showerror(
                tr("Mise à jour"),
                tr("Mise à jour impossible : {error}", error=exc),
                parent=self.root,
            )
            return
        self._set_notice(tr("Installation de la mise à jour…"), 30.0)
        try:
            self.root.update_idletasks()
        except tk.TclError:
            pass
        self.root.after(700, self.quit_app)

    def _volume_changed(self, key: str, value: float) -> None:
        self.backend.set_volume(key, value)
        self._schedule_save()

    def _volume_committed(self, _key: str, _value: float) -> None:
        self.config.save()

    def _mute_toggled(self, key: str, muted: bool) -> None:
        self.backend.set_mute(key, muted)
        self.config.save()

    def _pin_toggled(self, key: str) -> None:
        flow = self.flow
        pinned_map = self.config.pinned_for(flow)
        if key in pinned_map:
            self.config.unpin(key, flow)
        else:
            channel = self.backend.get_channel(key)
            if channel is None:
                return
            self.config.pin(
                key,
                channel.name,
                channel.exe,
                channel.volume,
                channel.muted,
                flow,
            )
        self.config.save()
        self.refresh()

    def _remove_channel(self, key: str) -> None:
        flow = self.flow
        channel = self.backend.get_channel(key)
        if channel is not None and channel.is_system:
            return
        entry = self.config.pinned_for(flow).get(key)
        name = (entry or {}).get("name") or (
            channel.name if channel is not None else key
        )
        exe = (entry or {}).get("exe") or (
            channel.exe if channel is not None else ""
        )
        self.config.hide(flow, key, str(name), str(exe))
        self.config.save()
        self.refresh()

    def _open_route_menu(self, key: str) -> None:
        row = self.rows.get(key)
        channel = self.backend.get_channel(key)
        current = channel.route_device_id if channel is not None else None
        flow = self.flow
        menu = tk.Menu(
            self.root,
            tearoff=0,
            bg="#1c1f27",
            fg=TEXT,
            activebackground=ACCENT,
            activeforeground="#ffffff",
            bd=0,
            font=ui_font(9),
        )
        default_name = self.backend.device_name(
            flow, self.backend.default_device_id(flow)
        )
        if default_name:
            default_label = tr(
                "Par défaut ({name})", name=short_device(default_name, 28)
            )
        else:
            default_label = tr("Par défaut")
        menu.add_command(
            label=("✓  " if current is None else "     ") + default_label,
            command=lambda: self._set_route(key, None, ""),
        )
        devices = list(self.backend.devices)
        if devices:
            menu.add_separator()
        for device in devices:
            mark = "✓  " if current == device.id else "     "
            menu.add_command(
                label=mark + device.FriendlyName,
                command=lambda d=device: self._set_route(
                    key, d.id, d.FriendlyName
                ),
            )
        if row is not None:
            x = row.route_btn.winfo_rootx()
            y = row.route_btn.winfo_rooty() + row.route_btn.winfo_height() + 2
        else:
            x = self.root.winfo_rootx() + 220
            y = self.root.winfo_rooty() + 240
        try:
            menu.tk_popup(x, y)
        finally:
            menu.grab_release()

    def _set_route(
        self, key: str, device_id: str | None, device_name: str = ""
    ) -> None:
        problem = self.backend.set_app_route(
            key, self.flow, device_id, device_name
        )
        self.refresh()
        if problem:
            self._error = problem
            self._update_status()

    def pin_app(self, exe: str, name: str, flow: str | None = None) -> None:
        flow = flow or self.flow
        key = exe.lower()
        self.config.unhide(flow, key)
        pinned_map = self.config.pinned_for(flow)
        existing = pinned_map.get(key)
        channel = (
            self.backend.get_channel(key) if flow == self.flow else None
        )
        if existing is not None:
            volume = float(existing.get("volume", 1.0))
            muted = bool(existing.get("muted", False))
            name = str(existing.get("name") or name)
        elif channel is not None:
            volume = channel.volume
            muted = channel.muted
        else:
            volume = 1.0
            muted = False
        self.config.pin(key, name, exe, volume, muted, flow)
        self.config.save()
        self.refresh()
        self.root.after(30, lambda: self.list.canvas.yview_moveto(0.0))

    def open_add_dialog(self) -> None:
        AddAppDialog(self)

    def open_donate(self) -> None:
        try:
            webbrowser.open(DONATE_URL)
        except Exception:
            pass

    def _master_target(self) -> str | None:
        """Périphérique réglé par « Général » : celui affiché, sinon le défaut."""
        if self.device_filter != ALL_DEVICES:
            return self.device_filter
        return self.backend.default_device_id(self.flow)

    def _sync_mini_master(self, state) -> None:
        """Reporte le volume Général dans le mini mixer s'il est ouvert."""
        if self.mini is None:
            return
        try:
            if state is None:
                self.mini.master_bar.update_state(0.0, False, False)
            else:
                self.mini.master_bar.update_state(state[0], state[1], True)
        except Exception:
            pass

    def _update_master(self) -> None:
        target = self._master_target()
        if target is None:
            self.master_slider.set_enabled(False)
            self.master_mute.set_enabled(False)
            self.master_pct.configure(text="—")
            self.master_mute.set_active(False)
            self._sync_mini_master(None)
            return
        state = self.backend.master(target)
        if state is None:
            self.master_slider.set_enabled(False)
            self.master_mute.set_enabled(False)
            self.master_pct.configure(text="—")
            self._sync_mini_master(None)
            return
        volume, muted = state
        self.master_slider.set_enabled(True)
        self.master_mute.set_enabled(True)
        if not self.master_slider.dragging:
            self.master_slider.set_value(volume)
        self.master_pct.configure(text=f"{int(round(volume * 100))} %")
        self.master_mute.set_active(muted)
        self._sync_mini_master(state)

    def _master_volume(self, value: float) -> None:
        target = self._master_target()
        if target is None:
            return
        self.backend.set_master(target, volume=value)
        self.master_slider.set_value(value)
        self.master_pct.configure(text=f"{int(round(value * 100))} %")

    def _toggle_master_mute(self) -> None:
        target = self._master_target()
        if target is None:
            return
        state = self.backend.master(target)
        if state is None:
            return
        muted = state[1]
        self.backend.set_master(target, muted=not muted)
        self.master_mute.set_active(not muted)
        self._sync_mini_master((state[0], not muted))

    # ------------------------------------------------------------------ loops
    def _meter_tick(self) -> None:
        if self.root.state() != "withdrawn":
            for key, row in self.rows.items():
                try:
                    row.set_peak(self.backend.peak(key))
                except Exception:
                    pass
        if self.mini is not None:
            for key, cell in list(self.mini.cells.items()):
                try:
                    cell.set_peak(self.backend.peak(key))
                except Exception:
                    pass
        self._meter_job = self.root.after(90, self._meter_tick)

    def _auto_refresh(self) -> None:
        self.refresh()
        self._refresh_job = self.root.after(1200, self._auto_refresh)

    def _activity_tick(self) -> None:
        """Réagit tout de suite à une nouvelle fenêtre ou session audio."""
        self._activity_job = None
        try:
            apps = visible_apps()
            signature = tuple(
                sorted((app.exe.lower(), app.title.casefold()) for app in apps)
            )
            changed = signature != self._apps_signature
            self._apps_signature = signature
            new_session = self.session_watcher.event.is_set()
            if new_session:
                self.session_watcher.event.clear()
            if changed or new_session:
                self.refresh()
        except Exception:
            pass
        try:
            self._activity_job = self.root.after(250, self._activity_tick)
        except tk.TclError:
            pass

    def _wheel(self, event) -> None:
        steps = -3 if event.delta > 0 else 3
        self.list.canvas.yview_scroll(steps, "units")

    def _bind_wheel_tree(self, widget) -> None:
        widget.bind("<MouseWheel>", self._wheel, add="+")
        for child in widget.winfo_children():
            self._bind_wheel_tree(child)

    def _schedule_save(self) -> None:
        if self._save_job is not None:
            self.root.after_cancel(self._save_job)
        self._save_job = self.root.after(600, self._save_config)

    def _save_config(self) -> None:
        self._save_job = None
        self.config.save()

    def _on_tk_error(self, exc_type, exc_value, tb) -> None:
        log_exception(exc_type, exc_value, tb)
        self._error = tr("Erreur interne (journal : %LOCALAPPDATA%\\OpenWinMixer)")
        self._update_status()

    def hide_to_tray(self) -> None:
        """Ferme la fenêtre mais laisse l'application active dans le tray."""
        if self.tray is None or not self.tray.available:
            self._on_close()
            return
        for child in self.root.winfo_children():
            if isinstance(child, tk.Toplevel) and not isinstance(
                child, MiniMixer
            ):
                try:
                    child.destroy()
                except tk.TclError:
                    pass
        self._save_config()
        self.root.withdraw()

    def _apply_always_on_top(self) -> None:
        try:
            self.root.attributes("-topmost", self.always_on_top)
        except tk.TclError:
            pass

    def toggle_always_on_top(self) -> None:
        self.always_on_top = not self.always_on_top
        self.config.always_on_top = self.always_on_top
        self._apply_always_on_top()
        self.top_btn.set_active(self.always_on_top)
        self._save_config()

    def toggle_startup(self) -> None:
        wanted = not startup.is_enabled()
        problem = startup.set_enabled(wanted)
        active = startup.is_enabled()
        self.startup_btn.set_active(active)
        if problem or active != wanted:
            messagebox.showerror(
                tr("Démarrage de Windows"),
                problem or tr("Le réglage n'a pas pu être appliqué."),
                parent=self.root,
            )
            return
        self._set_notice(
            tr("Démarrage automatique avec Windows activé")
            if active
            else tr("Démarrage automatique avec Windows désactivé"),
            4.0,
        )

    def _open_language_menu(self) -> None:
        menu = tk.Menu(
            self.root,
            tearoff=0,
            bg="#1c1f27",
            fg=TEXT,
            activebackground=ACCENT,
            activeforeground="#ffffff",
            bd=0,
            font=ui_font(9),
        )
        current = self.config.language
        for code, label in LANGUAGES:
            mark = "✓  " if code == current else "     "
            menu.add_command(
                label=mark + label,
                command=lambda value=code: self.set_language(value),
            )
        x = self.lang_btn.winfo_rootx()
        y = self.lang_btn.winfo_rooty() + self.lang_btn.winfo_height() + 2
        try:
            menu.tk_popup(x, y)
        finally:
            menu.grab_release()

    def set_language(self, code: str) -> None:
        if code == self.config.language:
            return
        self.config.language = code
        self.config.save()
        set_language(code)
        self._rebuild_ui()

    def _rebuild_ui(self) -> None:
        """Reconstruit toute l'interface dans la langue active."""
        try:
            geometry = self.root.geometry()
        except tk.TclError:
            geometry = ""
        for child in self.root.winfo_children():
            if isinstance(child, tk.Toplevel) and isinstance(child, MiniMixer):
                continue
            try:
                child.destroy()
            except tk.TclError:
                pass
        old_icons = self._window_icons
        self._window_icons = []
        self.rows.clear()
        self._device_labels = []
        self._signature = None
        self._apps_signature = None
        self._logo_photo = None
        self._build_window()
        if geometry:
            self.root.geometry(geometry)
        free_app_icons(old_icons)
        self._build_ui()
        self._apply_always_on_top()
        self._apply_mode()
        self._set_update_busy(self._update_busy)
        if self._pending_update is not None:
            latest = str(self._pending_update.get("version") or "")
            if latest:
                self.update_btn.set_text(
                    tr("Mise à jour {version}", version=latest)
                )
        self.refresh()
        if self.mini is not None:
            try:
                self.mini.retranslate()
            except tk.TclError:
                self.mini = None
        if self.tray is not None:
            try:
                self.tray.set_tooltip(tr("OpenWinMixer — table de mixage"))
            except Exception:
                pass

    def _drop_temp_topmost(self) -> None:
        if self.always_on_top:
            return
        try:
            self.root.attributes("-topmost", False)
        except tk.TclError:
            pass

    def restore_from_tray(self) -> None:
        self.root.deiconify()
        self.root.state("normal")
        self.root.lift()
        try:
            self.root.focus_force()
            if not self.always_on_top:
                self.root.attributes("-topmost", True)
                self.root.after(220, self._drop_temp_topmost)
        except tk.TclError:
            pass

    def quit_app(self) -> None:
        self._on_close()

    def open_mini(self) -> None:
        if self.mini is not None:
            try:
                self.mini.deiconify()
                self.mini.lift()
                return
            except tk.TclError:
                self.mini = None
        try:
            self.mini = MiniMixer(self)
        except Exception:
            self.mini = None
            return
        self.mini_button.set_active(True)
        self.refresh()

    def toggle_mini(self) -> None:
        if self.mini is not None:
            self.mini.close()
        else:
            self.open_mini()

    def _mini_closed(self, mini) -> None:
        if self.mini is not mini:
            return
        self.mini = None
        try:
            self.mini_button.set_active(False)
        except Exception:
            pass

    def _on_close(self) -> None:
        self.mini = None
        for job in (
            self._save_job,
            self._meter_job,
            self._refresh_job,
            self._activity_job,
            self._update_poll_job,
            self._startup_check_job,
        ):
            if job is not None:
                try:
                    self.root.after_cancel(job)
                except Exception:
                    pass
        self._save_job = self._meter_job = self._refresh_job = None
        self._activity_job = None
        self._update_poll_job = None
        self._startup_check_job = None
        try:
            self.session_watcher.stop()
        except Exception:
            pass
        self.config.save()
        if self.tray is not None:
            self.tray.destroy()
            self.tray = None
        self.root.destroy()
        free_app_icons(self._window_icons)


def run() -> None:
    if not acquire_single_instance():
        restore_existing_instance(window_title())
        return
    # L'exe gelé garde l'identité Windows de son chemin : il partage ainsi
    # l'icône de son raccourci épinglé. L'identité explicite ne sert qu'au
    # lancement depuis les sources (sinon l'icône serait celle de pythonw).
    if not getattr(sys, "frozen", False):
        set_app_user_model_id()
    root = tk.Tk()
    MixerApp(root)
    root.mainloop()
