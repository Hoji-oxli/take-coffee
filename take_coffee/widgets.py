"""Виджеты Take Coffee: сглаженные скруглённые формы, кнопки, поля, степперы и кольцо прогресса.

Всё рисуется средствами стандартной библиотеки (Tkinter + PhotoImage): углы и кольцо
получают аналитическое сглаживание (pre-multiplied blend с фоном), поэтому на экране
нет «лесенок», как у обычных Canvas-овалов.
"""
from __future__ import annotations

import math
import tkinter as tk

from .theme import ACCENT, BG, BTN, CARD_LINE, DIM, FAINT, INPUT, SEG, TEXT, TRACK


def _rgb(color) -> tuple[int, int, int]:
    if isinstance(color, (tuple, list)):
        return (int(color[0]), int(color[1]), int(color[2]))
    c = str(color).strip().lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))


def _hex(rgb) -> str:
    return "#%02x%02x%02x" % (
        max(0, min(255, int(round(rgb[0])))),
        max(0, min(255, int(round(rgb[1])))),
        max(0, min(255, int(round(rgb[2])))),
    )


def _mix(c1, c2, t: float) -> tuple[float, float, float]:
    return (c1[0] + (c2[0] - c1[0]) * t, c1[1] + (c2[1] - c1[1]) * t, c1[2] + (c2[2] - c1[2]) * t)


def _clamp(v: float) -> float:
    return 0.0 if v < 0.0 else 1.0 if v > 1.0 else v


def _tk_root(master):
    fn = getattr(master, "_root", None)
    if callable(fn):
        try:
            return fn()
        except Exception:
            pass
    root = getattr(master, "root", None)
    if root is not None and hasattr(root, "tk"):
        return root
    return master


def _cache(master) -> dict:
    """Кэш картинок живёт на корневом окне: переживает пересборку интерфейса при смене языка."""
    root = _tk_root(master)
    cache = getattr(root, "_tc_img_cache", None)
    if cache is None:
        cache = {}
        try:
            root._tc_img_cache = cache
        except Exception:
            pass
    return cache


# ---------------------------------------------------------------- скруглённые картинки
def _build_rounded(root, w: int, h: int, r: int, fill, bg, border, border_w: int) -> tk.PhotoImage:
    bgc = _rgb(bg)
    grad = isinstance(fill, (tuple, list))
    top = _rgb(fill[0]) if grad else _rgb(fill)
    bot = _rgb(fill[1]) if grad else top
    line = _rgb(border) if border else None
    bw = max(0, int(border_w)) if line is not None else 0
    if bw <= 0:
        line = None
    r = int(max(0, min(r, w // 2, h // 2)))
    img = tk.PhotoImage(width=w, height=h, master=root)

    def pixel(cov_o: float, cov_i: float, f) -> str:
        if cov_o <= 0.0:
            return _hex(bgc)
        if line is not None:
            if cov_i <= 0.0:
                return _hex(_mix(bgc, line, cov_o))
            return _hex(tuple(bgc[k] + (line[k] - bgc[k]) * cov_o + (f[k] - line[k]) * cov_i for k in range(3)))
        if cov_o >= 1.0:
            return _hex(f)
        return _hex(_mix(bgc, f, cov_o))

    if not grad:
        img.put(_hex(top), to=(0, 0, w, h))
        if r > 0:
            for swap_x in (False, True):
                for swap_y in (False, True):
                    rows = []
                    for j in range(r):
                        jj = r - 1 - j if swap_y else j
                        toks = []
                        for i in range(r):
                            ii = r - 1 - i if swap_x else i
                            d = math.hypot(r - ii - 0.5, r - jj - 0.5)
                            co = _clamp(r + 0.5 - d)
                            ci = _clamp((r - bw) + 0.5 - d) if bw else co
                            toks.append(pixel(co, ci, top))
                        rows.append("{" + " ".join(toks) + "}")
                    img.put(" ".join(rows), to=(w - r if swap_x else 0, h - r if swap_y else 0))
        if line is not None and bw > 0:
            lt = _hex(line)
            if r > 0:
                if w - 2 * r > 0:
                    img.put(lt, to=(r, 0, w - r, bw))
                    img.put(lt, to=(r, h - bw, w - r, h))
                if h - 2 * r > 0:
                    img.put(lt, to=(0, r, bw, h - r))
                    img.put(lt, to=(w - bw, r, w, h - r))
            else:
                img.put(lt, to=(0, 0, w, bw))
                img.put(lt, to=(0, h - bw, w, h))
                if h - 2 * bw > 0:
                    img.put(lt, to=(0, bw, bw, h - bw))
                    img.put(lt, to=(w - bw, bw, w, h - bw))
        return img

    rows = []
    for y in range(h):
        t = y / (h - 1) if h > 1 else 0.0
        f = (top[0] + (bot[0] - top[0]) * t, top[1] + (bot[1] - top[1]) * t, top[2] + (bot[2] - top[2]) * t)
        if r > 0 and (y < r or y >= h - r):
            cy = y if y < r else h - 1 - y
            left = []
            for i in range(r):
                d = math.hypot(r - i - 0.5, r - cy - 0.5)
                co = _clamp(r + 0.5 - d)
                ci = _clamp((r - bw) + 0.5 - d) if bw else co
                left.append(pixel(co, ci, f))
            toks = left + [_hex(f)] * (w - 2 * r) + left[::-1]
        elif line is not None and bw and (y < bw or y >= h - bw):
            toks = [_hex(line)] * bw + [_hex(f)] * max(0, w - 2 * bw) + [_hex(line)] * bw
        else:
            toks = [_hex(f)] * w
        rows.append("{" + " ".join(toks) + "}")
    img.put(" ".join(rows))
    return img


def rounded_image(master, w: int, h: int, r: int, fill, bg, border=None, border_w: int = 1) -> tk.PhotoImage:
    """Скруглённый прямоугольник со сглаженными углами (fill — цвет или пара цветов градиента)."""
    w, h = max(1, int(w)), max(1, int(h))
    r = max(0, int(r))
    fill_key = tuple(fill) if isinstance(fill, (tuple, list)) else fill
    key = ("rr", w, h, r, fill_key, bg, border, border_w if border else 0)
    cache = _cache(master)
    img = cache.get(key)
    if img is None:
        img = _build_rounded(_tk_root(master), w, h, r, fill, bg, border, border_w)
        cache[key] = img
    return img


def triangle_image(master, w: int, h: int, up: bool, color, bg) -> tk.PhotoImage:
    """Маленький сглаженный треугольник ▴/▾ (стрелки степпера рисуются, а не берутся из шрифта)."""
    w, h = max(2, int(w)), max(2, int(h))
    key = ("tri", w, h, bool(up), color, bg)
    cache = _cache(master)
    img = cache.get(key)
    if img is not None:
        return img
    bgc, fgc = _rgb(bg), _rgb(color)
    if up:
        ax, ay, bx, by, cx, cy = w / 2.0, 0.0, float(w), float(h), 0.0, float(h)
    else:
        ax, ay, bx, by, cx, cy = 0.0, 0.0, float(w), 0.0, w / 2.0, float(h)
    # полуплоскости: точка внутри, если она с одной стороны от всех трёх рёбер
    edges = []
    for (x1, y1), (x2, y2) in (((ax, ay), (bx, by)), ((bx, by), (cx, cy)), ((cx, cy), (ax, ay))):
        edges.append((x1, y1, -(y2 - y1), x2 - x1))  # (x0, y0, nx, ny) — нормаль внутрь

    def inside(px_: float, py_: float) -> bool:
        for x0, y0, nx, ny in edges:
            if (px_ - x0) * nx + (py_ - y0) * ny < 0.0:
                return False
        return True

    n = 4
    rows = []
    for y in range(h):
        toks = []
        for x in range(w):
            hits = 0
            for sy in range(n):
                py_ = y + (sy + 0.5) / n
                for sx in range(n):
                    if inside(x + (sx + 0.5) / n, py_):
                        hits += 1
            cov = hits / float(n * n)
            toks.append(_hex(bgc) if cov <= 0.0 else _hex(fgc) if cov >= 1.0 else _hex(_mix(bgc, fgc, cov)))
        rows.append("{" + " ".join(toks) + "}")
    img = tk.PhotoImage(width=w, height=h, master=_tk_root(master))
    img.put(" ".join(rows))
    cache[key] = img
    return img


# ---------------------------------------------------------------- кнопка
class RoundButton(tk.Canvas):
    """Кнопка со скруглёнными углами и сглаженными краями (фон, заливка и текст рисуются на Canvas)."""

    def __init__(self, parent, text, command=None, width=100, height=36, radius=12, bg=BG,
                 fill=BTN, hover=None, fg=TEXT, font=None, disabled_fill=None, border=None, border_w=1):
        super().__init__(parent, width=width, height=height, bg=bg, highlightthickness=0, bd=0, cursor="hand2")
        self._bw, self._bh, self._r = int(width), int(height), int(radius)
        self._bg = bg
        self._cmd = command
        self._fill, self._hover, self._fg = fill, hover or fill, fg
        self._disabled_fill = disabled_fill
        self._border, self._border_w = border, border_w
        self._font = font or (SEG, 10)
        self._text = text
        self._enabled = True
        self._hovering = False
        self._img_item = None
        self._txt_item = None
        self._draw()
        self.bind("<Button-1>", self._on_click)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def _draw(self):
        if not self._enabled:
            paint = self._disabled_fill if self._disabled_fill is not None else self._fill
        elif self._hovering:
            paint = self._hover
        else:
            paint = self._fill
        img = rounded_image(self, self._bw, self._bh, self._r, paint, self._bg, self._border, self._border_w)
        if self._img_item is None:
            self._img_item = self.create_image(0, 0, anchor="nw", image=img)
            self._txt_item = self.create_text(self._bw / 2.0, self._bh / 2.0, text=self._text, fill=self._fg,
                                              font=self._font)
        else:
            self.itemconfigure(self._img_item, image=img)
            self.itemconfigure(self._txt_item, text=self._text, fill=self._fg, font=self._font)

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


# ---------------------------------------------------------------- поля ввода
def _style_entry(entry: tk.Entry, fill: str, fg: str, muted: str, border: str, font, insert: str = ACCENT,
                 justify: str = "left", extra: dict | None = None) -> None:
    opts = dict(textvariable=None, bg=fill, fg=fg, insertbackground=insert, relief="flat", bd=0,
                highlightthickness=0, highlightbackground=border, highlightcolor=border,
                selectbackground="#3E2B1C", selectforeground=fg, selectborderwidth=0,
                disabledbackground=fill, disabledforeground=muted, font=font, justify=justify)
    if extra:
        opts.update(extra)
    entry.configure(**{k: v for k, v in opts.items() if v is not None})


class EntryBox(tk.Canvas):
    """Скруглённое поле ввода: рамка рисуется картинкой и никогда не меняет цвет при фокусе."""

    def __init__(self, parent, textvariable, *, bg=BG, fill=INPUT, border=CARD_LINE, radius=11, height=40,
                 width=160, padx=11, font=None, fg=TEXT, muted=DIM):
        super().__init__(parent, width=width, height=height, bg=bg, highlightthickness=0, bd=0)
        self._bg, self._fill, self._border = bg, fill, border
        self._radius, self._padx = int(radius), int(padx)
        self._img_item = None
        self.entry = tk.Entry(self)
        _style_entry(self.entry, fill, fg, muted, border, font or (SEG, 10),
                     extra={"textvariable": textvariable})
        self._win = self.create_window(self._padx, 0, anchor="nw", window=self.entry)
        self.bind("<Configure>", self._on_configure)
        self.bind("<Button-1>", self._focus_entry)

    def _focus_entry(self, _event):
        try:
            self.entry.focus_set()
        except tk.TclError:
            pass

    def _on_configure(self, event):
        w, h = int(event.width), int(event.height)
        if w < 8 or h < 8:
            return
        img = rounded_image(self, w, h, self._radius, self._fill, self._bg, self._border, 1)
        if self._img_item is None:
            self._img_item = self.create_image(0, 0, anchor="nw", image=img)
            self.tag_lower(self._img_item)
        else:
            self.itemconfigure(self._img_item, image=img)
        try:
            eh = max(16, self.entry.winfo_reqheight())
        except tk.TclError:
            eh = h - 2
        eh = min(eh, max(8, h - 2))
        self.coords(self._win, self._padx, max(1, (h - eh) // 2))
        self.itemconfigure(self._win, width=max(10, w - 2 * self._padx), height=eh)


class Stepper(tk.Canvas):
    """Поле с числом и двумя стрелками ▴/▾ (замена системному Spinbox, целиком в стиле приложения)."""

    def __init__(self, parent, var, lo: int, hi: int, *, bg=BG, fill=INPUT, border=CARD_LINE, radius=10,
                 width=52, height=40, left=9, zone=18, right=2, pad=2, font=None, arrow_font=None,
                 fg=TEXT, muted=FAINT, accent=ACCENT):
        super().__init__(parent, width=width, height=height, bg=bg, highlightthickness=0, bd=0)
        self._bw, self._bh = int(width), int(height)
        self._bg = bg
        self.var = var
        self._lo, self._hi, self._pad = int(lo), int(hi), int(pad)
        self._muted, self._accent, self._fill = muted, accent, fill
        self._zone = int(zone)
        self._hover = 0
        self._img = rounded_image(self, self._bw, self._bh, radius, fill, bg, border, 1)
        self._img_item = self.create_image(0, 0, anchor="nw", image=self._img)
        self._vcmd = (self.register(self._validate), "%P")
        self.entry = tk.Entry(self)
        _style_entry(self.entry, fill, fg, muted, border, font or (SEG, 10),
                     extra={"textvariable": var, "justify": "center", "validate": "key",
                            "validatecommand": self._vcmd})
        ew = max(8, self._bw - int(left) - self._zone - int(right))
        self._win = self.create_window(int(left), 0, anchor="nw", window=self.entry)
        try:
            eh = max(16, self.entry.winfo_reqheight())
        except tk.TclError:
            eh = self._bh - 4
        eh = min(eh, max(8, self._bh - 4))
        self.coords(self._win, int(left), (self._bh - eh) // 2)
        self.itemconfigure(self._win, width=ew, height=eh)
        self._ax = self._bw - self._zone / 2.0 - int(right)
        self._ay_up = self._bh * 0.32
        self._ay_down = self._bh * 0.68
        self._aw = max(6, int(round(self._bh * 0.20)))
        self._ah = max(4, int(round(self._aw * 0.58)))
        self._tri = {
            (up, col): triangle_image(self, self._aw, self._ah, up, col, fill)
            for up in (True, False) for col in (muted, accent)
        }
        self._up_item = self.create_image(self._ax, self._ay_up, image=self._tri[(True, muted)])
        self._down_item = self.create_image(self._ax, self._ay_down, image=self._tri[(False, muted)])
        self._arrow_font = arrow_font  # оставлено для совместимости сигнатуры
        self.bind("<Button-1>", self._click)
        self.bind("<Motion>", self._motion)
        self.bind("<Leave>", self._leave)
        self.bind("<MouseWheel>", self._wheel)
        self.entry.bind("<MouseWheel>", self._wheel)
        for target in (self, self.entry):
            target.bind("<Button-4>", self._wheel_up)
            target.bind("<Button-5>", self._wheel_down)
        self.entry.bind("<FocusOut>", self._normalize)

    def _validate(self, proposed: str) -> bool:
        return proposed == "" or (len(proposed) <= self._pad and proposed.isascii() and proposed.isdigit())

    def _normalize(self, _event=None):
        text = str(self.var.get()).strip()
        if text.isascii() and text.isdigit():
            v = int(text)
            if self._lo <= v <= self._hi:
                self.var.set(f"{v:0{self._pad}d}")

    def _nudge(self, direction: int):
        text = str(self.var.get()).strip()
        try:
            cur = int(text)
        except ValueError:
            cur = self._lo if direction > 0 else self._hi
        if direction > 0:
            v = cur + 1
            if v > self._hi:
                v = self._lo
        else:
            v = cur - 1
            if v < self._lo:
                v = self._hi
        self.var.set(f"{v:0{self._pad}d}")

    def _in_zone(self, event) -> int:
        if event.x >= self._bw - self._zone:
            return 1 if event.y < self._bh / 2.0 else -1
        return 0

    def _click(self, event):
        if self._in_zone(event):
            self._nudge(self._in_zone(event))
            return "break"
        try:
            self.entry.focus_set()
        except tk.TclError:
            pass
        return None

    def _hover_set(self, value: int):
        if value == self._hover:
            return
        self._hover = value
        self.itemconfigure(self._up_item, image=self._tri[(True, self._accent if value == 1 else self._muted)])
        self.itemconfigure(self._down_item, image=self._tri[(False, self._accent if value == -1 else self._muted)])

    def _motion(self, event):
        self._hover_set(self._in_zone(event))

    def _leave(self, _event):
        self._hover_set(0)

    def _wheel(self, event):
        delta = getattr(event, "delta", 0)
        if delta > 0:
            self._nudge(1)
        elif delta < 0:
            self._nudge(-1)
        return "break"

    def _wheel_up(self, _event):
        self._nudge(1)
        return "break"

    def _wheel_down(self, _event):
        self._nudge(-1)
        return "break"


# ---------------------------------------------------------------- кольцо прогресса
class AARing(tk.Canvas):
    """Кольцо прогресса со сглаженными краями.

    Фон — толстое кольцо-дорожка; дуга прогресса/спиннер перерисовывается только в затронутых
    строках PhotoImage. Полное кольцо берётся из кэша готовых картинок.
    """

    def __init__(self, parent, size: int, width: int, bg=BG, track=TRACK, margin: int = 2):
        super().__init__(parent, width=size, height=size, bg=bg, highlightthickness=0, bd=0)
        self._size = int(size)
        self._wd = float(width)
        self._bgc = _rgb(bg)
        self._trackc = _rgb(track)
        self._cache = _cache(self)
        gkey = ("ring_geom", self._size, round(self._wd, 2), int(margin), bg, track)
        geom = self._cache.get(gkey)
        if geom is None:
            geom = self._build_geom(int(margin))
            self._cache[gkey] = geom
        self._geom = geom
        self._runs = geom["runs"]
        self._bounds = geom["bounds"]
        img = tk.PhotoImage(width=self._size, height=self._size, master=self._root())
        img.put(geom["bg_tok"], to=(0, 0, self._size, self._size))
        for x0, y, _toks, data, _entries in self._runs.values():
            img.put(data, to=(x0, y))
        self._img = img
        self._bg_item = self.create_image(0, 0, anchor="nw", image=img)
        self.tag_lower(self._bg_item)
        self._dirty: set = set()
        self._mode = "track"

    def _build_geom(self, margin: int) -> dict:
        S = self._size
        cx = cy = S / 2.0
        outer = S / 2.0 - float(margin)
        inner = outer - self._wd
        bg_tok, track_tok = _hex(self._bgc), _hex(self._trackc)
        out: dict = {}
        bounds: dict = {}
        for y in range(S):
            dy = y + 0.5 - cy
            entries: list[tuple] = []
            for x in range(S):
                dx = x + 0.5 - cx
                d = math.hypot(dx, dy)
                if d < inner - 1.0 or d > outer + 1.5:
                    continue
                cr = _clamp(outer + 0.5 - d) * _clamp(d - inner + 0.5)
                if cr <= 0.0:
                    continue
                phi = math.degrees(math.atan2(dx, -dy)) % 360.0
                half = math.degrees(math.atan2(0.5, max(d, 1.0)))
                entries.append((x, cr, phi, half))
            if not entries:
                continue
            # одна строка кольца = одна картинка-полоса от левого до правого края кольца:
            # так на кадр уходит вдвое меньше вызовов put (они дорогие), а середина просто остаётся фоном
            x0, x1 = entries[0][0], entries[-1][0]
            toks = [bg_tok] * (x1 - x0 + 1)
            for x, cr, _phi, _half in entries:
                toks[x - x0] = track_tok if cr >= 1.0 else _hex(_mix(self._bgc, self._trackc, cr))
            out[y] = (x0, y, toks, "{" + " ".join(toks) + "}", entries)
            phis = [e[2] for e in entries]
            half_max = max(e[3] for e in entries)
            lo, hi = min(phis) - half_max, max(phis) + half_max
            bounds[y] = (lo, hi - lo)  # начало сектора и его ширина, которые задевают пиксели строки
        return {"runs": out, "bounds": bounds, "bg_tok": bg_tok, "track_tok": track_tok,
                "outer": outer, "inner": inner}

    def _full_image(self, color_hex: str) -> tk.PhotoImage:
        key = ("ring_full", self._size, round(self._wd, 2), round(self._geom["outer"], 3),
               round(self._geom["inner"], 3), color_hex, self._geom["bg_tok"], self._geom["track_tok"])
        img = self._cache.get(key)
        if img is not None:
            return img
        acc = _rgb(color_hex)
        bg = self._bgc
        img = tk.PhotoImage(width=self._size, height=self._size, master=self._root())
        img.put(self._geom["bg_tok"], to=(0, 0, self._size, self._size))
        for x0, y, base_toks, _data, entries in self._runs.values():
            row = list(base_toks)
            for x, cr, _phi, _half in entries:
                row[x - x0] = color_hex if cr >= 1.0 else _hex(_mix(bg, acc, cr))
            img.put("{" + " ".join(row) + "}", to=(x0, y))
        self._cache[key] = img
        return img

    def show_track(self):
        if self._dirty:
            for key in self._dirty:
                x0, y, _toks, data, _entries = self._runs[key]
                self._img.put(data, to=(x0, y))
            self._dirty.clear()
        self.itemconfigure(self._bg_item, image=self._img)
        self._mode = "track"

    def show_full(self, color):
        self.itemconfigure(self._bg_item, image=self._full_image(_hex(_rgb(color))))
        self._mode = "full"

    def show_progress(self, fraction: float, color):
        frac = _clamp(float(fraction))
        sweep = 360.0 * frac
        if sweep >= 359.5:
            self.show_full(color)
        elif sweep <= 0.05:
            self.show_track()
        else:
            self.show_arc(0.0, sweep, color)

    def show_arc(self, start: float, sweep: float, color):
        if sweep >= 359.5:
            self.show_full(color)
            return
        if sweep <= 0.05:
            self.show_track()
            return
        acc = _rgb(color)
        acc_tok = _hex(acc)
        bg, track = self._bgc, self._trackc
        start = float(start) % 360.0
        new_dirty: set = set()
        for key, (x0, y, base_toks, _data, entries) in self._runs.items():
            lo, span = self._bounds[key]
            if span < 360.0:
                rel0 = (lo - start) % 360.0
                if rel0 > sweep and rel0 + span < 360.0:
                    continue
            toks = None
            for x, cr, phi, half in entries:
                rel = (phi - start) % 360.0
                if rel > sweep + half:
                    continue
                ca = (rel + half * 0.5) / half
                ce = (sweep - rel + half * 0.5) / half
                if ce < ca:
                    ca = ce
                if ca > 1.0:
                    ca = 1.0
                if ca <= 0.0:
                    continue
                if toks is None:
                    toks = list(base_toks)
                if cr >= 1.0:
                    if ca >= 1.0:
                        toks[x - x0] = acc_tok
                    else:
                        t = 1.0 - ca
                        toks[x - x0] = "#%02x%02x%02x" % (
                            int(bg[0] * t + acc[0] * ca + 0.5),
                            int(bg[1] * t + acc[1] * ca + 0.5),
                            int(bg[2] * t + acc[2] * ca + 0.5),
                        )
                else:
                    cc = cr * ca
                    c1 = cr - cc
                    toks[x - x0] = "#%02x%02x%02x" % (
                        int(bg[0] * (1.0 - cr) + track[0] * c1 + acc[0] * cc + 0.5),
                        int(bg[1] * (1.0 - cr) + track[1] * c1 + acc[1] * cc + 0.5),
                        int(bg[2] * (1.0 - cr) + track[2] * c1 + acc[2] * cc + 0.5),
                    )
            if toks is not None:
                self._img.put("{" + " ".join(toks) + "}", to=(x0, y))
                new_dirty.add(key)
        for key in self._dirty - new_dirty:
            x0, y, _toks, data, _entries = self._runs[key]
            self._img.put(data, to=(x0, y))
        self._dirty = new_dirty
        self.itemconfigure(self._bg_item, image=self._img)
        self._mode = "arc"
