"""Платформенный слой: выбирает реализацию под текущую ОС.

У win.py, macos.py и linux.py одинаковый набор имён:
  KeepAwake, SingleInstance, create_tray, process_names, normalize_process_name,
  spawn_command, kill_command, play_sound, apply_window_style, after_root_ready,
  setup_dpi, set_window_icon + константы PLATFORM, TRAY_NATIVE, CLOSE_HIDES, OS_LABEL.
Тексты подсказок для конкретной ОС лежат в локалях под ключами hint.<PLATFORM>.*.
"""
from __future__ import annotations

import sys

if sys.platform == "win32":
    from . import win as impl
elif sys.platform == "darwin":
    from . import macos as impl
else:
    from . import linux as impl

PLATFORM: str = impl.PLATFORM
IS_WINDOWS: bool = impl.IS_WINDOWS
IS_MACOS: bool = impl.IS_MACOS
IS_LINUX: bool = impl.IS_LINUX
TRAY_NATIVE: bool = impl.TRAY_NATIVE
CLOSE_HIDES: bool = impl.CLOSE_HIDES
OS_LABEL: str = impl.OS_LABEL

KeepAwake = impl.KeepAwake
SingleInstance = impl.SingleInstance
TrayIcon = getattr(impl, "TrayIcon", None)
create_tray = impl.create_tray
process_names = impl.process_names
normalize_process_name = impl.normalize_process_name
spawn_command = impl.spawn_command
kill_command = impl.kill_command
play_sound = impl.play_sound
apply_window_style = impl.apply_window_style
after_root_ready = impl.after_root_ready
setup_dpi = impl.setup_dpi
set_window_icon = impl.set_window_icon
