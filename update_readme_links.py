"""Met à jour les noms et liens de téléchargement versionnés du README."""

from __future__ import annotations

import re
from pathlib import Path

from mixer import __version__

ROOT = Path(__file__).resolve().parent


def main() -> int:
    path = ROOT / "README.md"
    text = path.read_text(encoding="utf-8")
    updated = re.sub(
        r"OpenWinMixer-Setup(?:-\d[\d.]*)?\.exe",
        f"OpenWinMixer-Setup-{__version__}.exe",
        text,
    )
    updated = re.sub(
        r"OpenWinMixer-Portable(?:-\d[\d.]*)?\.exe",
        f"OpenWinMixer-Portable-{__version__}.exe",
        updated,
    )
    if updated != text:
        path.write_text(updated, encoding="utf-8")
        print(f"README.md : liens mis à jour pour la version {__version__}.")
    else:
        print(f"README.md : liens déjà à jour ({__version__}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
