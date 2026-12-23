"""Démarrage automatique d'OpenWinMixer avec Windows.

Utilise la clé « Run » de l'utilisateur courant (HKCU) : aucun droit
administrateur n'est demandé et rien n'est écrit ailleurs sur le système.
"""

from __future__ import annotations

import os
import sys

from .i18n import tr

try:
    import winreg
except ImportError:  # pragma: no cover - hors Windows
    winreg = None  # type: ignore[assignment]

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "OpenWinMixer"


def launch_command() -> str:
    """Commande Windows qui relance OpenWinMixer (exe gelé ou sources)."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    script = os.path.join(root, "openwinmixer.py")
    python = sys.executable
    windowed = os.path.join(os.path.dirname(python), "pythonw.exe")
    if os.path.isfile(windowed):
        python = windowed
    return f'"{python}" "{script}"'


def is_enabled() -> bool:
    """Vrai si la valeur de démarrage automatique existe pour ce compte."""
    if winreg is None:
        return False
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_READ
        ) as key:
            value, _kind = winreg.QueryValueEx(key, VALUE_NAME)
    except OSError:
        return False
    return bool(str(value).strip())


def enable() -> str:
    """Active le démarrage automatique. Retourne un message d'erreur, ou ''."""
    if winreg is None:
        return tr("Démarrage automatique indisponible sur ce système.")
    try:
        with winreg.CreateKeyEx(
            winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE
        ) as key:
            winreg.SetValueEx(
                key, VALUE_NAME, 0, winreg.REG_SZ, launch_command()
            )
    except OSError as exc:
        return tr(
            "Impossible d'activer le démarrage automatique : {error}", error=exc
        )
    return ""


def disable() -> str:
    """Désactive le démarrage automatique. Retourne un message d'erreur, ou ''."""
    if winreg is None:
        return ""
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE
        ) as key:
            winreg.DeleteValue(key, VALUE_NAME)
    except FileNotFoundError:
        return ""
    except OSError as exc:
        return tr(
            "Impossible de désactiver le démarrage automatique : {error}",
            error=exc,
        )
    return ""


def set_enabled(enabled: bool) -> str:
    """Active ou désactive le démarrage automatique ; relit l'état réel."""
    problem = enable() if enabled else disable()
    if problem:
        return problem
    if is_enabled() != enabled:
        return (
            tr("Le démarrage automatique n'a pas pu être enregistré.")
            if enabled
            else tr("Le démarrage automatique n'a pas pu être désactivé.")
        )
    return ""
