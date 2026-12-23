"""Traductions de l'interface OpenWinMixer (10 langues).

Les clés sont les textes français ; chaque langue fournit sa table dans
mixer/locales/. Une clé absente retombe sur le français.
"""

from __future__ import annotations

from .locales import TRANSLATIONS

LANGUAGES = [
    ("fr", "Français"),
    ("en", "English"),
    ("es", "Español"),
    ("it", "Italiano"),
    ("pl", "Polski"),
    ("ru", "Русский"),
    ("zh", "中文"),
    ("de", "Deutsch"),
    ("pt", "Português"),
    ("ja", "日本語"),
]

CODES = {code for code, _label in LANGUAGES}
FONT_FAMILIES = {"zh": "Microsoft YaHei UI", "ja": "Yu Gothic UI"}

_current = "fr"


def get_language() -> str:
    return _current


def set_language(code: str) -> None:
    global _current
    _current = code if code in CODES else "fr"


def language_label(code: str) -> str:
    for item, label in LANGUAGES:
        if item == code:
            return label
    return LANGUAGES[0][1]


def font_family() -> str:
    return FONT_FAMILIES.get(_current, "Segoe UI")


def ui_font(size: int, bold: bool = False) -> tuple:
    family = font_family()
    if bold:
        return (family, size, "bold")
    return (family, size)


def tr(text: str, **kwargs) -> str:
    """Traduit un texte français dans la langue active."""
    table = TRANSLATIONS.get(_current)
    value = table.get(text, text) if table else text
    if kwargs:
        try:
            return value.format(**kwargs)
        except Exception:
            return value
    return value
