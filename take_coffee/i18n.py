"""Переводы интерфейса: выбор языка, определение языка системы и функция t(key, **kwargs)."""
from __future__ import annotations

import os
import re
import sys

from .locales import de, en, es, fr, pt, ru, uz

# Порядок в меню выбора языка; названия языков пишем на них самих.
LANGUAGES: tuple[tuple[str, str], ...] = (
    ("ru", "Русский"),
    ("en", "English"),
    ("de", "Deutsch"),
    ("es", "Español"),
    ("fr", "Français"),
    ("pt", "Português"),
    ("uz", "O'zbekcha"),
)

TRANSLATIONS: dict[str, dict[str, str]] = {
    "ru": ru.STRINGS,
    "en": en.STRINGS,
    "de": de.STRINGS,
    "es": es.STRINGS,
    "fr": fr.STRINGS,
    "pt": pt.STRINGS,
    "uz": uz.STRINGS,
}

DEFAULT_LANG = "en"
_LANG = "ru"

# Коды языков Windows (LANGID & 0x3FF) -> наш код.
_WIN_LANG_IDS = {0x19: "ru", 0x22: "ru", 0x43: "uz", 0x07: "de", 0x0A: "es", 0x0C: "fr", 0x16: "pt", 0x09: "en"}


def available_languages() -> tuple[tuple[str, str], ...]:
    return LANGUAGES


def get_lang() -> str:
    return _LANG


def set_lang(code: str) -> str:
    global _LANG
    if code in TRANSLATIONS:
        _LANG = code
    return _LANG


def detect_lang() -> str:
    """Язык системы, если он поддерживается; иначе английский (или TAKE_COFFEE_LANG)."""
    override = os.environ.get("TAKE_COFFEE_LANG", "").strip().lower()
    if override in TRANSLATIONS:
        return override
    if sys.platform == "win32":
        try:
            import ctypes
            lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
            code = _WIN_LANG_IDS.get(lang_id)
            if code in TRANSLATIONS:
                return code
            return DEFAULT_LANG
        except Exception:
            pass
    for var in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
        value = os.environ.get(var, "").strip().lower()
        if not value:
            continue
        for part in value.split(":"):
            code = part.split(".")[0].split("@")[0].split("_")[0].split("-")[0]
            if code in TRANSLATIONS:
                return code
    if sys.platform == "darwin":
        # GUI-приложения из Finder не получают LANG — спрашиваем список языков у системы.
        try:
            import subprocess
            out = subprocess.run(["defaults", "read", "-g", "AppleLanguages"], capture_output=True, text=True,
                                 timeout=2).stdout
            for part in re.findall(r'"([^"]+)"', out):
                code = part.split("-")[0].split("_")[0].lower()
                if code in TRANSLATIONS:
                    return code
        except Exception:
            pass
    return DEFAULT_LANG


def t(key: str, **kwargs) -> str:
    """Строка перевода для текущего языка; при отсутствии ключа — русский вариант, затем сам ключ."""
    table = TRANSLATIONS.get(_LANG, {})
    text = table.get(key)
    if text is None:
        text = TRANSLATIONS["ru"].get(key, key)
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, IndexError, ValueError):
            return text
    return text
