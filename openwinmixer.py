"""OpenWinMixer — table de mixage par application pour Windows.

Lancement : python openwinmixer.py  (ou double-clic sur OpenWinMixer.cmd)
"""

from __future__ import annotations

import os
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mixer.config import Config, log_path  # noqa: E402
from mixer.i18n import set_language, tr  # noqa: E402
from mixer.ui import enable_dpi_awareness, run  # noqa: E402


def _log_fatal() -> str:
    try:
        path = log_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as stream:
            stream.write(time.strftime("\n[%Y-%m-%d %H:%M:%S] démarrage\n"))
            traceback.print_exc(file=stream)
        return str(path)
    except Exception:
        return ""


def main() -> int:
    enable_dpi_awareness()
    try:
        set_language(Config().language)
    except Exception:
        pass
    try:
        run()
    except Exception:
        path = _log_fatal()
        try:
            import tkinter.messagebox as messagebox

            messagebox.showerror(
                "OpenWinMixer",
                tr("L'application n'a pas pu démarrer.\n\n")
                + (
                    tr("Détails dans :\n{path}", path=path)
                    if path
                    else tr("Aucun journal disponible.")
                ),
            )
        except Exception:
            pass
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
