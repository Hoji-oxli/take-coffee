"""Палитра и шрифты. Цвета общие для всех ОС, шрифты — по платформе."""
from __future__ import annotations

import sys

# ---------------------------------------------------------------- палитра «тёмный эспрессо»
BG = "#0F0C0A"              # фон окна
CARD = "#191411"            # карточка с настройками
CARD_LINE = "#2B231D"       # тонкая обводка карточки
INPUT = "#120E0B"           # поля ввода
BTN = "#261E18"             # обычные кнопки и чипы
BTN_HOVER = "#352920"
BTN_LINE = "#3A2E25"        # тонкая обводка кнопок и чипов
BTN_TEXT = "#EFE3D8"
TAB_IDLE = "#B9A99C"        # текст неактивной вкладки
ACCENT = "#F0A85A"          # янтарный акцент
ACCENT_HOVER = "#F7B871"
ACCENT_FG = "#1B120A"       # текст на акценте
TEXT = "#F6EEE6"
TEXT_MUTED = "#D9CCC0"
DIM = "#AFA096"
FAINT = "#85766C"
GREEN = "#8FD19A"
RED = "#EE8B72"
TRACK = "#2A211B"           # кольцо прогресса: фон
STOP = "#E07E63"
STOP_HOVER = "#EE9178"
STOP_FG = "#1E120C"

# Градиенты (верх, низ) для главной кнопки и активных вкладок.
PRIMARY = ("#F6B368", "#E28F4A")
PRIMARY_HOVER = ("#FDC180", "#EFA25D")
TAB_ACTIVE = ("#F3AE60", "#E3924C")
TAB_ACTIVE_DISABLED = ("#6E4D2D", "#5C3F24")
TAB_ACTIVE_DISABLED_FG = "#E4D2BF"

# Плашки статуса, сегменты целей и всплывающие карточки.
BADGE_AWAKE_BG = "#3B2A18"
BADGE_AWAKE_LINE = "#5C4124"
BADGE_SLEEP_BG = "#221B16"
BADGE_SLEEP_LINE = "#30261F"
GOAL_SEG_ACTIVE = "#3B2A19"
TOAST_BG = "#221913"
TOAST_LINE = "#3A2B1F"

# Шрифты, которые есть на соответствующей ОС «из коробки».
if sys.platform == "win32":
    SEG, CONS, EMO = "Segoe UI", "Consolas", "Segoe UI Emoji"
elif sys.platform == "darwin":
    SEG, CONS, EMO = "Helvetica Neue", "Menlo", "Apple Color Emoji"
else:
    SEG, CONS, EMO = "DejaVu Sans", "DejaVu Sans Mono", "Noto Color Emoji"
