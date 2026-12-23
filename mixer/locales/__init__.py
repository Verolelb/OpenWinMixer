"""Tables de traduction par langue (clés = textes français)."""

from . import de, en, es, it, ja, pl, pt, ru, zh

TRANSLATIONS = {
    "en": en.T,
    "es": es.T,
    "it": it.T,
    "de": de.T,
    "pt": pt.T,
    "pl": pl.T,
    "ru": ru.T,
    "zh": zh.T,
    "ja": ja.T,
}
