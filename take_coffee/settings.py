"""Сохранение последних введённых значений между запусками."""
from __future__ import annotations

import json

from .paths import settings_dir


def settings_path():
    return settings_dir() / "settings.json"


def load_settings() -> dict:
    try:
        data = json.loads(settings_path().read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except (OSError, ValueError):
        pass
    return {}


def save_settings(cfg: dict) -> None:
    try:
        folder = settings_dir()
        folder.mkdir(parents=True, exist_ok=True)
        settings_path().write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except OSError:
        pass
