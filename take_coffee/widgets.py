"""Небольшие виджеты Tkinter в стиле приложения: скруглённые кнопки, градиенты, карточки."""
from __future__ import annotations

import math
import tkinter as tk

from .theme import BG, BTN, SEG, TEXT


def fill_round_rect(cv: tk.Canvas, x1: float, y1: float, x2: float, y2: float, r: float, fill: str) -> None:
    r = max(0.0, min(r, (x2 - x1) / 2.0, (y2 - y1) / 2.0))
    d = 2 * r
    cv.create_rectangle(x1 + r, y1, x2 - r, y2, fill=fill, outline=fill, width=0)
    cv.create_rectangle(x1, y1 + r, x2, y2 - r, fill=fill, outline=fill, width=0)
    if r > 0:
        for ax, ay in ((x1, y1), (x2 - d, y1), (x1, y2 - d), (x2 - d, y2 - d)):
            cv.create_oval(ax, ay, ax + d, ay + d, fill=fill, outline=fill, width=0)


def _blend(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> str:
    return "#%02x%02x%02x" % tuple(int(round(a + (b - a) * t)) for a, b in zip(c1, c2))


def fill_gradient_round_rect(cv: tk.Canvas, x1: float, y1: float, x2: float, y2: float, r: float,
                             top: str, bottom: str) -> None:
    """Скруглённый прямоугольник с вертикальным градиентом (рисуется построчно, без внешних библиотек)."""
    fill_round_rect(cv, x1, y1, x2, y2, r, bottom)  # подложка, чтобы не было щелей между строками
    w, h = x2 - x1, y2 - y1
    r = max(0.0, min(r, w / 2.0, h / 2.0))
    c1 = tuple(v >> 8 for v in cv.winfo_rgb(top))
    c2 = tuple(v >> 8 for v in cv.winfo_rgb(bottom))
    steps = max(2, int(round(h)))
    for i in range(steps):
        t = i / (steps - 1)
        y = y1 + t * h
        dy = 0.0
        if y < y1 + r:
            dy = (y1 + r) - y
        elif y > y2 - r:
            dy = y - (y2 - r)
        inset = r - math.sqrt(max(0.0, r * r - dy * dy)) if (r > 0 and dy > 0) else 0.0
        cv.create_line(x1 + inset, y, x2 - inset, y, fill=_blend(c1, c2, t), width=1)


def paint_round(cv: tk.Canvas, x1: float, y1: float, x2: float, y2: float, r: float, fill) -> None:
    """Заливка скруглённой фигуры: однотонной или градиентом (кортеж из двух цветов)."""
    if isinstance(fill, (tuple, list)):
        fill_gradient_round_rect(cv, x1, y1, x2, y2, r, fill[0], fill[1])
    else:
        fill_round_rect(cv, x1, y1, x2, y2, r, fill)


class RoundButton(tk.Canvas):
    """Кнопка со скруглёнными углами (Canvas рисует фон и текст сам)."""

    def __init__(self, parent, text, command=None, width=100, height=36, radius=12, bg=BG,
                 fill=BTN, hover=None, fg=TEXT, font=None, disabled_fill=None):
        super().__init__(parent, width=width, height=height, bg=bg, highlightthickness=0, bd=0, cursor="hand2")
        self._bw, self._bh, self._r = width, height, radius
        self._cmd = command
        self._fill, self._hover, self._fg = fill, hover or fill, fg
        self._disabled_fill = disabled_fill
        self._font = font or (SEG, 10)
        self._text = text
        self._enabled = True
        self._hovering = False
        self._draw()
        self.bind("<Button-1>", self._on_click)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def _draw(self):
        self.delete("all")
        if not self._enabled:
            paint = self._disabled_fill if self._disabled_fill is not None else self._fill
        elif self._hovering:
            paint = self._hover
        else:
            paint = self._fill
        paint_round(self, 0, 0, self._bw - 1, self._bh - 1, self._r, paint)
        self.create_text(self._bw / 2, self._bh / 2, text=self._text, fill=self._fg, font=self._font)

    def set(self, **kw):
        for key, val in kw.items():
            if key == "command":
                self._cmd = val
            else:
                setattr(self, "_" + key, val)
        try:
            self.configure(cursor="hand2" if self._enabled else "arrow")
        except tk.TclError:
            pass
        self._draw()

    def _on_click(self, _event):
        if self._enabled and self._cmd:
            self._cmd()

    def _on_enter(self, _event):
        self._hovering = True
        self._draw()

    def _on_leave(self, _event):
        self._hovering = False
        self._draw()
