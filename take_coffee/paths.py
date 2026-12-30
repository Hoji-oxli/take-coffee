"""Пути к ресурсам и настройкам (одинаково работают из исходников и из собранного файла)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

# Корень репозитория (или папка внутри PyInstaller --onefile, где лежит пакет).
BASE_DIR = Path(__file__).resolve().parent.parent


def resource_path(rel: str) -> str:
    """Путь к файлу из assets/ и в исходниках, и внутри PyInstaller-сборки."""
    base = getattr(sys, "_MEIPASS", None) or str(BASE_DIR)
    return os.path.join(base, rel)


def settings_dir() -> Path:
    """Папка с настройками, привычная для каждой ОС.

    Windows: %APPDATA%\\TakeCoffee
    macOS:   ~/Library/Application Support/TakeCoffee
    Linux:   $XDG_CONFIG_HOME/TakeCoffee (обычно ~/.config/TakeCoffee)
    Переменная окружения TAKE_COFFEE_CONFIG_DIR подменяет папку (удобно для тестов).
    """
    override = os.environ.get("TAKE_COFFEE_CONFIG_DIR")
    if override:
        return Path(override)
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA") or str(Path.home())) / "TakeCoffee"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "TakeCoffee"
    config_home = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(config_home) / "TakeCoffee"
