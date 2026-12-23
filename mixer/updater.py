"""Mise à jour depuis GitHub Releases (installateur ou exécutable portable)."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import urllib.request

from . import __version__
from .i18n import tr

RELEASES_API = (
    "https://api.github.com/repos/Verolelb/OpenWinMixer/releases/latest"
)
RELEASES_PAGE = "https://github.com/Verolelb/OpenWinMixer/releases"
SETUP_ASSET = "OpenWinMixer-Setup"
PORTABLE_ASSET = "OpenWinMixer-Portable"
INSTALL_REG_KEY = (
    r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
    r"\{0941FCB4-C548-4E51-8BA8-3BC58DF62686}_is1"
)
USER_AGENT = f"OpenWinMixer/{__version__}"


def parse_version(text: str) -> tuple[int, ...]:
    value = str(text or "").strip().lstrip("vV")
    parts: list[int] = []
    for chunk in value.split("."):
        digits = ""
        for char in chunk:
            if char.isdigit():
                digits += char
            else:
                break
        parts.append(int(digits) if digits else 0)
    while len(parts) > 1 and parts[-1] == 0:
        parts.pop()
    return tuple(parts) or (0,)


def is_newer(latest: str, current: str = __version__) -> bool:
    return parse_version(latest) > parse_version(current)


def find_asset(assets: dict, kind: str, version: str) -> str | None:
    """Nom de l'asset à télécharger (versionné en priorité, sinon ancien nom)."""
    clean = str(version or "").strip().lstrip("vV")
    for name in (f"{kind}-{clean}.exe", f"{kind}.exe"):
        if name in assets:
            return name
    prefix = kind.lower()
    for name in assets:
        low = name.lower()
        if not (low.startswith(prefix) and low.endswith(".exe")):
            continue
        middle = low[len(prefix) : -4]
        if not middle or middle.startswith("-"):
            return name
    return None


def installed_location() -> str:
    """Dossier d'installation Inno Setup, ou chaîne vide."""
    try:
        import winreg
    except Exception:
        return ""
    for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(root, INSTALL_REG_KEY) as key:
                value, _kind = winreg.QueryValueEx(key, "InstallLocation")
                if value:
                    return str(value)
        except OSError:
            continue
    return ""


def install_mode() -> str:
    """« setup », « portable » ou « source » selon le lancement de l'app."""
    if not getattr(sys, "frozen", False):
        return "source"
    exe_dir = os.path.normcase(
        os.path.normpath(os.path.dirname(sys.executable))
    )
    location = installed_location()
    if location:
        install_dir = os.path.normcase(
            os.path.normpath(location.rstrip("\\/"))
        )
        if exe_dir == install_dir:
            return "setup"
    return "portable"


def fetch_latest_release(timeout: float = 12.0) -> dict:
    request = urllib.request.Request(
        RELEASES_API,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/vnd.github+json",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = json.load(response)
    assets: dict[str, dict] = {}
    for asset in data.get("assets", []) or []:
        name = str(asset.get("name") or "")
        if not name:
            continue
        assets[name] = {
            "url": str(asset.get("browser_download_url") or ""),
            "size": int(asset.get("size") or 0),
            "digest": str(asset.get("digest") or ""),
        }
    return {
        "version": str(data.get("tag_name") or ""),
        "html_url": str(data.get("html_url") or RELEASES_PAGE),
        "assets": assets,
    }


def download_asset(asset: dict, timeout: float = 90.0) -> str:
    url = str(asset.get("url") or "")
    if not url:
        raise RuntimeError(tr("Fichier de mise à jour introuvable."))
    handle, path = tempfile.mkstemp(
        prefix="OpenWinMixer-update-", suffix=".exe"
    )
    os.close(handle)
    hasher = hashlib.sha256()
    try:
        request = urllib.request.Request(
            url, headers={"User-Agent": USER_AGENT}
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:
            with open(path, "wb") as stream:
                while True:
                    chunk = response.read(65536)
                    if not chunk:
                        break
                    stream.write(chunk)
                    hasher.update(chunk)
        size = os.path.getsize(path)
        expected_size = int(asset.get("size") or 0)
        if expected_size and size != expected_size:
            raise RuntimeError(tr("Téléchargement incomplet."))
        digest = str(asset.get("digest") or "")
        if digest.lower().startswith("sha256:"):
            expected = digest.split(":", 1)[1].strip().lower()
            if hasher.hexdigest().lower() != expected:
                raise RuntimeError(tr("Fichier de mise à jour corrompu."))
        return path
    except Exception:
        try:
            os.remove(path)
        except OSError:
            pass
        raise


def _write_script(lines: list[str]) -> str:
    handle, path = tempfile.mkstemp(
        prefix="OpenWinMixer-update-", suffix=".cmd"
    )
    os.close(handle)
    with open(path, "w", encoding="mbcs", errors="replace", newline="") as stream:
        stream.write("\r\n".join(lines) + "\r\n")
    return path


def _spawn(script_path: str) -> None:
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
        subprocess, "CREATE_NEW_PROCESS_GROUP", 0
    )
    subprocess.Popen(
        ["cmd.exe", "/c", script_path],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        close_fds=True,
        creationflags=flags,
    )


def _wait_for_exit(pid: int, tries: int = 40) -> list[str]:
    """Lignes batch qui attendent la fin du processus `pid`.

    Pas de pipe « tasklist | findstr » : dans un cmd.exe sans console
    (DETACHED_PROCESS), findstr reste bloqué et le script n'avance jamais.
    La sortie de tasklist passe par un fichier temporaire.
    """
    return [
        "@echo off",
        'set "OWM_LOG=%~dpn0.log"',
        f'set "OWM_PID={pid}"',
        "set /a OWM_WAIT=0",
        ":wait",
        'tasklist /FI "PID eq %OWM_PID%" /NH > "%OWM_LOG%" 2>&1',
        'findstr /C:"%OWM_PID%" "%OWM_LOG%" >nul 2>&1',
        "if errorlevel 1 goto gone",
        "set /a OWM_WAIT+=1",
        f"if %OWM_WAIT% GEQ {tries} goto gone",
        "ping -n 2 127.0.0.1 >nul",
        "goto wait",
        ":gone",
        'del "%OWM_LOG%" >nul 2>&1',
    ]


def _quote(path: str) -> str:
    return path.replace('"', '""')


def launch_installer_update(downloaded: str, install_dir: str = "") -> None:
    """Ferme l'app, installe le setup en silence et la relance."""
    location = (
        install_dir
        or installed_location()
        or os.path.join(
            os.environ.get("LOCALAPPDATA", ""), "Programs", "OpenWinMixer"
        )
    )
    app_exe = os.path.join(location, "OpenWinMixer.exe")
    exe_name = _quote(os.path.basename(app_exe))
    setup = _quote(downloaded)
    exe = _quote(app_exe)
    lines = _wait_for_exit(os.getpid()) + [
        "set /a OWM_TRIES=0",
        ":install",
        # Sans /T : le script est lui-même un enfant de l'application, /T le
        # tuerait avec elle s'il restait un processus au bout de l'attente.
        f'taskkill /F /IM "{exe_name}" >nul 2>&1',
        "ping -n 1 127.0.0.1 >nul",
        f'start "" /wait "{setup}" /VERYSILENT /SUPPRESSMSGBOXES '
        "/NORESTART /FORCECLOSEAPPLICATIONS",
        "if not errorlevel 1 goto installed",
        "set /a OWM_TRIES+=1",
        "if %OWM_TRIES% GEQ 3 goto installed",
        "ping -n 2 127.0.0.1 >nul",
        "goto install",
        ":installed",
        f'start "" "{exe}"',
        f'del "{setup}" >nul 2>&1',
        '(goto) 2>nul & del "%~f0"',
    ]
    _spawn(_write_script(lines))


def launch_portable_update(downloaded: str, target_exe: str = "") -> None:
    """Après la fermeture de l'app, remplace l'exe portable et le relance."""
    target = _quote(target_exe or sys.executable)
    source = _quote(downloaded)
    lines = _wait_for_exit(os.getpid()) + [
        "set /a OWM_TRIES=0",
        ":copy",
        f'copy /Y "{source}" "{target}" >nul 2>&1',
        "if not errorlevel 1 goto copied",
        "set /a OWM_TRIES+=1",
        "if %OWM_TRIES% GEQ 10 goto relaunch",
        "ping -n 2 127.0.0.1 >nul",
        "goto copy",
        ":copied",
        f'start "" "{target}"',
        f'del "{source}" >nul 2>&1',
        '(goto) 2>nul & del "%~f0"',
        ":relaunch",
        f'del "{source}" >nul 2>&1',
        f'start "" "{target}"',
        '(goto) 2>nul & del "%~f0"',
    ]
    _spawn(_write_script(lines))
