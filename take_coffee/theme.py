"""Палитра, шрифты и подписи вкладок. Цвета общие для всех ОС, шрифты — по платформе."""
from __future__ import annotations

import sys

# ---------------------------------------------------------------- палитра «кофе»
BG = "#16100C"
CARD = "#231912"
CARD_LINE = "#34251B"
INPUT = "#1A110C"
BTN = "#30221A"
BTN_HOVER = "#3D2B20"
ACCENT = "#E8A257"
ACCENT_HOVER = "#F2B06A"
ACCENT_FG = "#1E140D"
TEXT = "#F3E7D9"
TEXT_MUTED = "#D6C5B5"
DIM = "#AC9B8E"
FAINT = "#86756A"
GREEN = "#8FCE8E"
RED = "#E38972"
TRACK = "#2E2119"
STOP = "#DD7B5F"
STOP_HOVER = "#EA8F73"
STOP_FG = "#20130E"

# Шрифты, которые есть на соответствующей ОС «из коробки».
if sys.platform == "win32":
    SEG, CONS, EMO = "Segoe UI", "Consolas", "Segoe UI Emoji"
elif sys.platform == "darwin":
    SEG, CONS, EMO = "Helvetica Neue", "Menlo", "Apple Color Emoji"
else:
    SEG, CONS, EMO = "DejaVu Sans", "DejaVu Sans Mono", "Noto Color Emoji"

MODE_TABS = (("date", "До даты"), ("timer", "Таймер"), ("goal", "Цель"), ("forever", "Всегда"))
GOAL_TABS = (("file", "Файл / папка"), ("process", "Процесс"), ("command", "Команда"))
