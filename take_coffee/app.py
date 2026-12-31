"""Окно Take Coffee (Tkinter): вкладки режимов, кольцо прогресса, статус, тосты, язык интерфейса."""
from __future__ import annotations

import os
import queue
import time
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import font as tkfont
from tkinter import ttk

from . import APP_NAME, platforms
from .core import (
    CommandGoal,
    FileGoal,
    FolderGoal,
    ProcessGoal,
    fmt_duration_words,
    fmt_hms,
    parse_date_fields,
    parse_timer_fields,
)
from .i18n import available_languages, detect_lang, get_lang, set_lang, t
from .paths import resource_path
from .settings import load_settings, save_settings
from .theme import (
    ACCENT,
    ACCENT_FG,
    BADGE_AWAKE_BG,
    BADGE_SLEEP_BG,
    BG,
    BTN,
    BTN_HOVER,
    BTN_TEXT,
    CARD,
    CARD_LINE,
    CONS,
    DIM,
    EMO,
    FAINT,
    GREEN,
    INPUT,
    PRIMARY,
    PRIMARY_HOVER,
    RED,
    SEG,
    STOP,
    STOP_FG,
    STOP_HOVER,
    TAB_ACTIVE,
    TAB_ACTIVE_DISABLED,
    TAB_ACTIVE_DISABLED_FG,
    TAB_IDLE,
    TEXT,
    TEXT_MUTED,
    TOAST_BG,
    TRACK,
)
from .widgets import RoundButton, fill_round_rect

MODE_KEYS = ("date", "timer", "goal", "forever")
GOAL_KEYS = ("file", "process", "command")


class TakeCoffeeApp:
    def __init__(self, root: tk.Tk, tray=None, guard=None):
        self.root = root
        self.tray = tray
        self.guard = guard
        self.cfg = load_settings()
        self.keep = platforms.KeepAwake()

        saved_lang = str(self.cfg.get("language", "")).strip().lower()
        set_lang(saved_lang if saved_lang in dict(available_languages()) else detect_lang())

        self.S = max(1.0, root.winfo_fpixels("1i") / 96.0)
        # не даём окну вылезти за экран на маленьких дисплеях с масштабированием (окно ≈ 786 px при S=1)
        fit = max(0.85, root.winfo_screenheight() * 0.95 / 820.0)
        self.S = min(self.S, fit)

        self.phase = "idle"  # idle | running | finished
        self.tab = str(self.cfg.get("mode", "timer"))
        if self.tab not in MODE_KEYS:
            self.tab = "timer"
        self.goal_type = str(self.cfg.get("goal_type", "file"))
        if self.goal_type not in GOAL_KEYS:
            self.goal_type = "file"
        self.mode = None
        self.deadline = 0.0
        self.duration = 0.0
        self.target_dt = None
        self.goal = None
        self.result = None
        self.spin = 0.0
        self.started_wall = 0.0
        self._ring_dirty = True
        self._last_keep_refresh = 0.0
        self._last_detail = None
        self._toast = None
        self._toast_after = None
        self._lang_menu = None
        self._after_tick = None
        self._after_events = None
        self._after_unpin = None
        self._closed = False

        self._build()
        self._apply_cfg(self.cfg)
        self._show_panel()
        self._render_status()
        self._update_primary()
        self._draw_ring()
        self._update_tray()

        self.root.bind("<Return>", lambda _e: self._primary())

    def px(self, value: float) -> int:
        return max(1, int(round(value * self.S)))

    def _measure(self, text: str, font) -> int:
        try:
            return tkfont.Font(root=self.root, font=font).measure(text)
        except Exception:
            return len(text) * self.px(7)

    def _platform_hint(self, name: str, **kw) -> str:
        return t(f"hint.{platforms.PLATFORM}.{name}", **kw)

    # ------------------------------------------------------------ сборка окна
    def _build(self):
        px = self.px
        root = self.root
        root.title(APP_NAME)
        root.configure(bg=BG)
        root.resizable(False, False)

        W = px(464)
        self.W = W
        wrap = tk.Frame(root, bg=BG, padx=px(24), pady=px(16))
        self.wrap = wrap
        wrap.pack(fill="both", expand=True)
        content_w = W - 2 * px(24)
        self.content_w = content_w

        # шапка: логотип, название, кнопка выбора языка
        head = tk.Frame(wrap, bg=BG)
        head.pack(fill="x")
        self._logo = None
        try:
            self._logo = tk.PhotoImage(file=resource_path("assets/logo_44.png"))
            tk.Label(head, image=self._logo, bg=BG).pack(side="left", padx=(0, px(11)))
        except Exception:
            pass
        tcol = tk.Frame(head, bg=BG)
        tcol.pack(side="left", fill="y")
        tk.Label(tcol, text=APP_NAME, bg=BG, fg=TEXT, font=(SEG, 19, "bold")).pack(anchor="w")
        tk.Label(tcol, text=t("app.subtitle"), bg=BG, fg=FAINT, font=(SEG, 9)).pack(anchor="w")
        lang_text = self._lang_button_text()
        lang_font = (SEG, 9, "bold")
        lang_w = max(px(74), self._measure(lang_text, lang_font) + px(24))
        self.lang_btn = RoundButton(head, lang_text, command=self._open_lang_menu, width=lang_w, height=px(30),
                                    radius=px(15), bg=BG, fill=BTN, hover=BTN_HOVER, fg=TEXT_MUTED, font=lang_font)
        self.lang_btn.pack(side="right", anchor="n", pady=(px(5), 0))

        # плашка статуса над кольцом
        self.badge = tk.Canvas(wrap, width=px(132), height=px(28), bg=BG, highlightthickness=0, bd=0)
        self.badge.pack(pady=(px(8), px(2)))

        # кольцо прогресса
        self.ring_size = px(184)
        self.ring = tk.Canvas(wrap, width=self.ring_size, height=self.ring_size, bg=BG, highlightthickness=0, bd=0)
        self.ring.pack(pady=(0, px(2)))
        self._cup_img = None
        try:
            self._cup_img = tk.PhotoImage(file=resource_path("assets/cup_plain.png"))
        except Exception:
            pass

        self.title_var = tk.StringVar()
        self.detail_var = tk.StringVar()
        self.msg_var = tk.StringVar()
        tk.Label(wrap, textvariable=self.title_var, bg=BG, fg=TEXT, font=(SEG, 13, "bold")).pack(pady=(px(4), 0))
        self.title_lbl = wrap.winfo_children()[-1]
        holder = tk.Frame(wrap, bg=BG, height=px(36))
        holder.pack(fill="x", pady=(px(1), 0))
        holder.pack_propagate(False)
        tk.Label(holder, textvariable=self.detail_var, bg=BG, fg=DIM, font=(SEG, 9),
                 wraplength=content_w - px(8), justify="center").pack(expand=True)

        # вкладки режимов (сегментированный переключатель)
        tabs = tk.Frame(wrap, bg=BG)
        tabs.pack(fill="x", pady=(px(10), px(8)))
        self.tabs = {}
        gap = px(6)
        base = (content_w - 3 * gap) // 4
        rest = content_w - 3 * gap - base * 4
        widths = [base + (1 if i < rest else 0) for i in range(4)]
        for i, key in enumerate(MODE_KEYS):
            btn = RoundButton(tabs, t(f"tab.{key}"), command=lambda k=key: self.select_tab(k), width=widths[i],
                              height=px(38), radius=px(13), bg=BG, fill=CARD, hover=BTN_HOVER, fg=TAB_IDLE,
                              font=(SEG, 9, "bold"))
            btn.pack(side="left", padx=(0 if i == 0 else gap, 0))
            self.tabs[key] = btn

        # карточка с панелями (скруглённая)
        card_h = px(178)
        card = tk.Canvas(wrap, width=content_w, height=card_h, bg=BG, highlightthickness=0, bd=0)
        card.pack()
        self.card = card
        radius = px(18)
        fill_round_rect(card, 0, 0, content_w - 1, card_h - 1, radius, CARD_LINE)
        fill_round_rect(card, px(1), px(1), content_w - 1 - px(1), card_h - 1 - px(1), radius - px(1), CARD)
        holder_frame = tk.Frame(card, bg=CARD)
        card.create_window(px(1), px(1), anchor="nw", width=content_w - 2 * px(1), height=card_h - 2 * px(1),
                           window=holder_frame)
        inner_w = content_w - 2 * px(1) - 2 * px(16)
        self.inner_w = inner_w
        self.panels = {}
        for key in MODE_KEYS:
            frame = tk.Frame(holder_frame, bg=CARD, padx=px(16), pady=px(12))
            frame.place(x=0, y=0, relwidth=1, relheight=1)
            self.panels[key] = frame
        self._build_date_panel(self.panels["date"], px, inner_w)
        self._build_timer_panel(self.panels["timer"], px, inner_w)
        self._build_goal_panel(self.panels["goal"], px, inner_w)
        self._build_forever_panel(self.panels["forever"], px, inner_w)

        # строка подсказки / ошибки
        mholder = tk.Frame(wrap, bg=BG, height=px(32))
        mholder.pack(fill="x", pady=(px(6), px(5)))
        mholder.pack_propagate(False)
        self.msg_lbl = tk.Label(mholder, textvariable=self.msg_var, bg=BG, fg=FAINT, font=(SEG, 9),
                                wraplength=content_w, justify="center")
        self.msg_lbl.pack(expand=True)

        # главная кнопка (с мягким градиентом)
        self.primary_btn = RoundButton(wrap, t("btn.wake"), command=self._primary, width=content_w, height=px(54),
                                       radius=px(18), bg=BG, fill=PRIMARY, hover=PRIMARY_HOVER, fg=ACCENT_FG,
                                       font=(SEG, 12, "bold"))
        self.primary_btn.pack()

        tk.Label(wrap, text=self._platform_hint("hide"), bg=BG, fg=FAINT,
                 font=(SEG, 8)).pack(pady=(px(10), 0))

        root.update_idletasks()
        h = root.winfo_reqheight()
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        x = max(0, (sw - W) // 2)
        y = max(0, (sh - h) // 2 - px(8))
        root.geometry(f"+{x}+{y}")

    # ------------------------------------------------------------ язык интерфейса
    @staticmethod
    def _lang_button_text() -> str:
        names = dict(available_languages())
        return f"{names.get(get_lang(), get_lang())} ▾"

    def _open_lang_menu(self):
        menu = tk.Menu(self.root, tearoff=0, bg=CARD, fg=TEXT, activebackground=BTN_HOVER,
                       activeforeground=ACCENT, bd=0, relief="flat", activeborderwidth=0, font=(SEG, 10))
        current = get_lang()
        for code, name in available_languages():
            label = ("✓  " if code == current else "     ") + name
            menu.add_command(label=label, command=lambda c=code: self.set_language(c))
        self._lang_menu = menu
        try:
            x = self.lang_btn.winfo_rootx()
            y = self.lang_btn.winfo_rooty() + self.lang_btn.winfo_height() + self.px(4)
            menu.tk_popup(x, y)
        finally:
            try:
                menu.grab_release()
            except tk.TclError:
                pass

    def set_language(self, code: str):
        """Меняет язык на лету: пересобирает окно, сохраняя режим и введённые значения."""
        if code not in dict(available_languages()) or code == get_lang():
            return
        form = self._collect_cfg()
        self._close_toast()
        set_lang(code)
        self._rebuild(form)

    def _rebuild(self, form: dict):
        try:
            self.wrap.destroy()
        except Exception:
            pass
        self._toast = None
        self._toast_after = None
        self._lang_menu = None
        self._build()
        self._apply_cfg(form, strict=True)
        self._show_panel()
        self._render_status()
        self._update_primary()
        self._ring_dirty = True
        self._draw_ring()
        self._update_tray()
        self.root.bind("<Return>", lambda _e: self._primary())
        save_settings(self._collect_cfg())

    # ------------------------------------------------------------ панели
    def _spin(self, parent, var, lo, hi, width, fmt="%02.0f"):
        return tk.Spinbox(parent, from_=lo, to=hi, width=width, textvariable=var, justify="center", wrap=True,
                          format=fmt, bg=INPUT, fg=TEXT, buttonbackground=BTN, insertbackground=TEXT, relief="flat",
                          bd=0, highlightthickness=self.px(1), highlightbackground=CARD_LINE, highlightcolor=CARD_LINE,
                          disabledbackground=INPUT, disabledforeground=FAINT, font=(CONS, 15, "bold"))

    def _entry(self, parent, var):
        # рамка поля не меняет цвет при фокусе/вводе (иначе при правке пути она вспыхивает светлым)
        return tk.Entry(parent, textvariable=var, bg=INPUT, fg=TEXT, insertbackground=ACCENT, relief="flat", bd=0,
                        highlightthickness=self.px(1), highlightbackground=CARD_LINE, highlightcolor=CARD_LINE,
                        selectbackground="#3E2B1C", selectforeground=TEXT, selectborderwidth=0,
                        disabledbackground=INPUT, disabledforeground=DIM, font=(SEG, 10))

    def _chip(self, parent, text, command, width):
        return RoundButton(parent, text, command=command, width=width, height=self.px(32), radius=self.px(11),
                           bg=CARD, fill=BTN, hover=BTN_HOVER, fg=BTN_TEXT, font=(SEG, 9, "bold"))

    def _chips_row(self, parent, specs, count):
        px = self.px
        row = tk.Frame(parent, bg=CARD)
        row.pack(fill="x", pady=(px(15), 0))
        gap = px(6)
        base = (self.inner_w - (count - 1) * gap) // count
        rest = self.inner_w - (count - 1) * gap - base * count
        buttons = {}
        for i, (text_key, value) in enumerate(specs):
            text = t(text_key)
            btn = self._chip(row, text, lambda v=value: self._chip_clicked(value=v), base + (1 if i < rest else 0))
            btn.pack(side="left", padx=(0 if i == 0 else gap, 0))
            buttons[text_key] = btn
        return buttons

    def _chip_clicked(self, value):
        # значение — ("shift", часы) или ("at", "HH:MM") или ("timer", минуты)
        kind, arg = value
        if kind == "shift":
            target = datetime.now() + timedelta(hours=arg)
            self._set_date_fields(target)
        elif kind == "at":
            hh, mm = (int(x) for x in arg.split(":"))
            now = datetime.now()
            target = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
            if target <= now:
                target += timedelta(days=1)
            self._set_date_fields(target)
        elif kind == "timer":
            self.v_th.set(str(arg // 60))
            self.v_tm.set(f"{arg % 60:02d}")
        self._set_msg(self._hint())

    def _set_date_fields(self, target: datetime):
        self.v_date["d"].set(f"{target.day:02d}")
        self.v_date["m"].set(f"{target.month:02d}")
        self.v_date["y"].set(f"{target.year:04d}")
        self.v_date["H"].set(f"{target.hour:02d}")
        self.v_date["M"].set(f"{target.minute:02d}")

    def _build_date_panel(self, f, px, inner_w):
        tk.Label(f, text=t("date.heading"), bg=CARD, fg=FAINT, font=(SEG, 8, "bold")).pack(anchor="w")
        row = tk.Frame(f, bg=CARD)
        row.pack(anchor="w", pady=(px(11), 0))
        now = datetime.now() + timedelta(hours=1)
        minute = (now.minute // 5) * 5
        if minute == 60:
            now += timedelta(hours=1)
            minute = 0
        self.v_date = {
            "d": tk.StringVar(value=f"{now.day:02d}"), "m": tk.StringVar(value=f"{now.month:02d}"),
            "y": tk.StringVar(value=f"{now.year:04d}"), "H": tk.StringVar(value=f"{now.hour:02d}"),
            "M": tk.StringVar(value=f"{minute:02d}"),
        }
        lbl_font = (CONS, 15, "bold")
        self._spin(row, self.v_date["d"], 1, 31, 2).pack(side="left", ipady=px(5))
        tk.Label(row, text=".", bg=CARD, fg=DIM, font=lbl_font).pack(side="left")
        self._spin(row, self.v_date["m"], 1, 12, 2).pack(side="left", ipady=px(5))
        tk.Label(row, text=".", bg=CARD, fg=DIM, font=lbl_font).pack(side="left")
        self._spin(row, self.v_date["y"], 2020, 2100, 4, fmt="%04.0f").pack(side="left", ipady=px(5))
        tk.Frame(row, bg=CARD, width=px(18), height=1).pack(side="left")
        self._spin(row, self.v_date["H"], 0, 23, 2).pack(side="left", ipady=px(5))
        tk.Label(row, text=":", bg=CARD, fg=DIM, font=lbl_font).pack(side="left")
        self._spin(row, self.v_date["M"], 0, 59, 2).pack(side="left", ipady=px(5))
        self._chips_row(f, [("chip.plus1h", ("shift", 1)), ("chip.plus3h", ("shift", 3)),
                            ("chip.until2200", ("at", "22:00")), ("chip.until0700", ("at", "07:00"))], 4)

    def _build_timer_panel(self, f, px, inner_w):
        tk.Label(f, text=t("timer.heading"), bg=CARD, fg=FAINT, font=(SEG, 8, "bold")).pack(anchor="w")
        row = tk.Frame(f, bg=CARD)
        row.pack(anchor="w", pady=(px(11), 0))
        self.v_th = tk.StringVar(value="0")
        self.v_tm = tk.StringVar(value="30")
        self._spin(row, self.v_th, 0, 99, 3).pack(side="left", ipady=px(5))
        tk.Label(row, text=t("unit.hours_suffix"), bg=CARD, fg=DIM, font=(SEG, 11)).pack(side="left")
        tk.Frame(row, bg=CARD, width=px(14), height=1).pack(side="left")
        self._spin(row, self.v_tm, 0, 59, 3).pack(side="left", ipady=px(5))
        tk.Label(row, text=t("unit.minutes_suffix"), bg=CARD, fg=DIM, font=(SEG, 11)).pack(side="left")
        self._chips_row(f, [("chip.min15", ("timer", 15)), ("chip.min30", ("timer", 30)),
                            ("chip.hour1", ("timer", 60)), ("chip.hours2", ("timer", 120)),
                            ("chip.hours4", ("timer", 240))], 5)

    def _build_goal_panel(self, f, px, inner_w):
        tk.Label(f, text=t("goal.heading"), bg=CARD, fg=FAINT, font=(SEG, 8, "bold")).pack(anchor="w")
        srow = tk.Frame(f, bg=CARD)
        srow.pack(fill="x", pady=(px(8), px(9)))
        gap = px(6)
        base = (inner_w - 2 * gap) // 3
        rest = inner_w - 2 * gap - base * 3
        self.goal_tabs = {}
        for i, key in enumerate(GOAL_KEYS):
            btn = RoundButton(srow, t(f"goal_tab.{key}"), command=lambda k=key: self._select_goal_type(k),
                              width=base + (1 if i < rest else 0), height=px(32), radius=px(11), bg=CARD,
                              fill=BTN, hover=BTN_HOVER, fg=TAB_IDLE, font=(SEG, 9, "bold"))
            btn.pack(side="left", padx=(0 if i == 0 else gap, 0))
            self.goal_tabs[key] = btn

        area = tk.Frame(f, bg=CARD, height=px(34))
        area.pack(fill="x")
        area.pack_propagate(False)
        self.goal_areas = {}
        for key in GOAL_KEYS:
            self.goal_areas[key] = tk.Frame(area, bg=CARD)
            self.goal_areas[key].place(x=0, y=0, relwidth=1, relheight=1)

        # файл / папка
        a = self.goal_areas["file"]
        self.v_gpath = tk.StringVar()
        self._entry(a, self.v_gpath).pack(side="left", fill="x", expand=True, ipady=px(6))
        small_font = (SEG, 9, "bold")
        small = dict(height=px(34), radius=px(11), bg=CARD, fill=BTN, hover=BTN_HOVER, fg=BTN_TEXT, font=small_font)
        for text_key, command in (("goal.pick_file", self._pick_file), ("goal.pick_folder", self._pick_folder)):
            label = t(text_key)
            btn_w = max(px(58), self._measure(label, small_font) + px(22))
            RoundButton(a, label, command=command, width=btn_w, **small).pack(side="left", padx=(px(6), 0))

        # процесс
        a = self.goal_areas["process"]
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("Coffee.TCombobox", fieldbackground=INPUT, background=BTN, foreground=TEXT, arrowcolor=TEXT,
                        bordercolor=CARD_LINE, lightcolor=CARD_LINE, darkcolor=CARD_LINE, selectbackground="#3E2B1C",
                        selectforeground=TEXT, padding=(px(8), px(5)), arrowsize=px(13))
        style.map("Coffee.TCombobox",
                  fieldbackground=[("disabled", INPUT), ("readonly", INPUT), ("focus", INPUT), ("!disabled", INPUT)],
                  foreground=[("disabled", FAINT), ("readonly", TEXT), ("!disabled", TEXT)],
                  background=[("disabled", BTN), ("pressed", BTN), ("active", BTN_HOVER), ("focus", BTN), ("!disabled", BTN)],
                  arrowcolor=[("disabled", FAINT), ("pressed", ACCENT), ("active", ACCENT), ("!disabled", TEXT)],
                  selectbackground=[("readonly", "#3E2B1C"), ("!disabled", "#3E2B1C")],
                  selectforeground=[("readonly", TEXT), ("!disabled", TEXT)],
                  bordercolor=[("focus", ACCENT), ("!disabled", CARD_LINE)], lightcolor=[("!disabled", CARD_LINE)],
                  darkcolor=[("!disabled", CARD_LINE)])
        self.root.option_add("*TCombobox*Listbox.background", INPUT)
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT)
        self.root.option_add("*TCombobox*Listbox.selectBackground", "#3E2B1C")
        self.root.option_add("*TCombobox*Listbox.selectForeground", ACCENT)
        self.root.option_add("*TCombobox*Listbox.font", (SEG, 10))
        self.v_gproc = tk.StringVar()
        self.proc_box = ttk.Combobox(
            a, textvariable=self.v_gproc, values=self._proc_values(), style="Coffee.TCombobox", font=(SEG, 10),
            width=30, state="normal")
        self.proc_box.pack(side="left", fill="x", expand=True, ipady=px(4))
        self.proc_box.bind("<Button-1>", lambda _e: self._refresh_procs(), add="+")

        # команда
        a = self.goal_areas["command"]
        self.v_gcmd = tk.StringVar()
        self._entry(a, self.v_gcmd).pack(side="left", fill="x", expand=True, ipady=px(6))

        self.goal_hint_var = tk.StringVar()
        tk.Label(f, textvariable=self.goal_hint_var, bg=CARD, fg=FAINT, font=(SEG, 9), wraplength=inner_w,
                 justify="left", anchor="w").pack(fill="x", pady=(px(8), 0))

    def _goal_hints(self) -> dict:
        return {
            "file": t("goal.hint.file"),
            "process": t("goal.hint.process", example=self._platform_hint("process_example")),
            "command": t("goal.hint.command", example=self._platform_hint("command_example")),
        }

    def _build_forever_panel(self, f, px, inner_w):
        tk.Label(f, text=t("forever.heading"), bg=CARD, fg=FAINT, font=(SEG, 8, "bold")).pack(anchor="w")
        tk.Label(f, text=t("forever.title"), bg=CARD, fg=TEXT, font=(SEG, 11, "bold"), wraplength=inner_w,
                 justify="left").pack(anchor="w", pady=(px(14), px(6)))
        tk.Label(f, text=self._platform_hint("stop"), bg=CARD, fg=DIM, font=(SEG, 9), wraplength=inner_w,
                 justify="left").pack(anchor="w")

    # ------------------------------------------------------------ данные форм
    def _proc_values(self):
        seen = {}
        for name in platforms.process_names():
            seen.setdefault(name.lower(), name)
        return tuple(sorted(seen.values(), key=str.lower))

    def _refresh_procs(self):
        try:
            self.proc_box.configure(values=self._proc_values())
        except tk.TclError:
            pass

    def _pick_file(self):
        from tkinter import filedialog
        path = filedialog.askopenfilename(parent=self.root, title=t("dialog.pick_file"))
        if path:
            self.v_gpath.set(os.path.normpath(path))
            self._set_msg(self._hint())

    def _pick_folder(self):
        from tkinter import filedialog
        path = filedialog.askdirectory(parent=self.root, title=t("dialog.pick_folder"), mustexist=True)
        if path:
            self.v_gpath.set(os.path.normpath(path))
            self._set_msg(self._hint())

    def _apply_cfg(self, c: dict, strict: bool = False):
        h, m = str(c.get("timer_h", "")), str(c.get("timer_m", ""))
        if h.isdigit() and int(h) <= 99:
            self.v_th.set(h)
        if m.isdigit() and int(m) <= 59:
            self.v_tm.set(m)
        d = c.get("date")
        if isinstance(d, dict):
            try:
                vals = {k: f"{int(d[k]):02d}" for k in ("d", "m", "H", "M")}
                vals["y"] = f"{int(d['y']):04d}"
                target = datetime(int(vals["y"]), int(vals["m"]), int(vals["d"]), int(vals["H"]), int(vals["M"]))
                if strict or target > datetime.now():
                    for k, v in vals.items():
                        self.v_date[k].set(v)
            except (KeyError, ValueError, TypeError):
                pass
        for key, var in (("goal_path", self.v_gpath), ("goal_process", self.v_gproc), ("goal_cmd", self.v_gcmd)):
            if isinstance(c.get(key), str):
                var.set(c[key])

    def _collect_cfg(self):
        return {
            "language": get_lang(),
            "mode": self.tab,
            "timer_h": self.v_th.get().strip(),
            "timer_m": self.v_tm.get().strip(),
            "date": {k: v.get().strip() for k, v in self.v_date.items()},
            "goal_type": self.goal_type,
            "goal_path": self.v_gpath.get().strip(),
            "goal_process": self.v_gproc.get().strip(),
            "goal_cmd": self.v_gcmd.get().strip(),
        }

    # ------------------------------------------------------------ переключение вкладок
    def _hint(self) -> str:
        if self.tab == "date":
            return t("hint.date")
        if self.tab == "timer":
            return t("hint.timer")
        return ""  # у «Всегда» и «Цели» подсказка своя, внутри карточки

    def _set_msg(self, text: str, error: bool = False):
        self.msg_var.set(text)
        self.msg_lbl.configure(fg=RED if error else FAINT)

    def _show_panel(self):
        self.panels[self.tab].lift()
        self.goal_areas[self.goal_type].lift()
        self.goal_hint_var.set(self._goal_hints()[self.goal_type])
        self._style_goal_tabs()
        self._set_msg(self._hint())
        self._set_tabs()

    def _style_goal_tabs(self):
        for key, btn in self.goal_tabs.items():
            if key == self.goal_type:
                btn.set(fill="#3B2A19", hover="#3B2A19", fg=ACCENT)
            else:
                btn.set(fill=BTN, hover=BTN_HOVER, fg="#8C7B6E" if self.phase == "running" else TAB_IDLE,
                        enabled=self.phase != "running")

    def _set_tabs(self):
        running = self.phase == "running"
        for key, btn in self.tabs.items():
            if key == self.tab:
                btn.set(fill=TAB_ACTIVE, hover=TAB_ACTIVE, fg=TAB_ACTIVE_DISABLED_FG if running else ACCENT_FG,
                        disabled_fill=TAB_ACTIVE_DISABLED, enabled=not running)
            else:
                btn.set(fill=CARD, hover=CARD if running else BTN_HOVER, fg="#7E6E62" if running else TAB_IDLE,
                        enabled=not running)
        self._style_goal_tabs()

    def select_tab(self, key: str):
        if self.phase == "running" or key not in self.tabs or key == self.tab:
            return
        self.tab = key
        save_settings(self._collect_cfg())
        if key == "goal":
            self._refresh_procs()
        self._show_panel()

    def _select_goal_type(self, key: str):
        if self.phase == "running" or key not in self.goal_tabs or key == self.goal_type:
            return
        self.goal_type = key
        save_settings(self._collect_cfg())
        self.goal_areas[key].lift()
        self.goal_hint_var.set(self._goal_hints()[key])
        self._style_goal_tabs()
        self._set_msg(self._hint())
        if key == "process":
            self._refresh_procs()

    # ------------------------------------------------------------ запуск и остановка
    def _primary(self):
        if self.phase == "running":
            self._stop_manual()
        else:
            self._start_from_form()

    def _build_spec(self, mode: str) -> dict:
        if mode == "forever":
            return {}
        if mode == "timer":
            total = parse_timer_fields(self.v_th.get(), self.v_tm.get())
            now = time.time()
            return {"deadline": now + total, "duration": float(total)}
        if mode == "date":
            return parse_date_fields(*(self.v_date[k].get() for k in ("d", "m", "y", "H", "M")))
        if self.goal_type == "file":
            path = self.v_gpath.get().strip().strip('"').strip()
            if not path:
                raise ValueError(t("err.path_empty"))
            path = os.path.expandvars(os.path.expanduser(path))
            if os.path.isdir(path):
                return {"goal": FolderGoal(path)}
            if not os.path.isdir(os.path.dirname(os.path.abspath(path))):
                raise ValueError(t("err.path_no_folder"))
            return {"goal": FileGoal(path)}
        if self.goal_type == "process":
            name = self.v_gproc.get().strip().strip('"').strip()
            if not name:
                raise ValueError(t("err.process_empty", example=self._platform_hint("process_input")))
            return {"goal": ProcessGoal(platforms.normalize_process_name(name))}
        cmd = self.v_gcmd.get().strip()
        if not cmd:
            raise ValueError(t("err.command_empty", example=self._platform_hint("command_example")))
        try:
            return {"goal": CommandGoal(cmd)}
        except OSError:
            raise ValueError(t("err.command_start"))

    def _start_from_form(self):
        try:
            spec = self._build_spec(self.tab)
        except ValueError as exc:
            self._set_msg(str(exc), error=True)
            return
        self._start(self.tab, spec)

    def _start(self, mode: str, spec: dict):
        now = time.time()
        self.mode = mode
        self.phase = "running"
        self.result = None
        self.goal = None
        self.spin = 0.0
        self.started_wall = now
        self._last_detail = None
        self.deadline = spec.get("deadline", 0.0)
        self.duration = spec.get("duration", 0.0)
        self.target_dt = spec.get("target")
        if mode == "goal":
            self.goal = spec["goal"]
        self._last_keep_refresh = now
        self.keep.enable()
        self._ring_dirty = True
        save_settings(self._collect_cfg())
        self._set_msg(self._hint())
        if not getattr(self.keep, "active", True):
            reason = getattr(self.keep, "reason", "") or t("keep.unsupported")
            self._set_msg(t("msg.keep_unavailable", reason=reason), error=True)
        self._update_primary()
        self._render_status()
        self._draw_ring()
        self._update_tray()
        if mode == "goal":
            self._poll_goal(now)

    def _update_primary(self):
        if self.phase == "running":
            self.primary_btn.set(text=t("btn.stop"), fill=STOP, hover=STOP_HOVER, fg=STOP_FG, enabled=True,
                                 command=self._primary)
        else:
            self.primary_btn.set(text=t("btn.wake"), fill=PRIMARY, hover=PRIMARY_HOVER, fg=ACCENT_FG, enabled=True,
                                 command=self._primary)

    def _poll_goal(self, now: float):
        goal = self.goal
        if goal is None:
            return
        try:
            done, detail = goal.poll(now)
        except Exception as exc:
            self._finish(False, "status.goal_failed.title", "status.goal_failed.detail", {"error": exc})
            return
        if self.phase != "running":
            return
        if done:
            self._finish(True, "status.goal.title", "status.goal.detail", {"detail": detail})
        elif detail != self._last_detail:
            self._last_detail = detail
            self.detail_var.set(detail)

    def _finish(self, ok, title_key: str, detail_key: str, detail_kwargs: dict | None = None,
                notify: bool = True, sound: bool = True):
        mode = self.mode
        goal, self.goal = self.goal, None
        self.keep.disable()
        if goal is not None:
            try:
                goal.cancel()
            except Exception:
                pass
        self.phase = "finished"
        kwargs = dict(detail_kwargs or {})
        title = t(title_key)
        detail = t(detail_key, **kwargs)
        self.result = {"ok": ok, "title": title, "detail": detail, "title_key": title_key,
                       "detail_key": detail_key, "detail_kwargs": kwargs, "mode": mode}
        self._ring_dirty = True
        self._update_primary()
        self._render_status()
        self._draw_ring()
        self._update_tray()
        self._set_msg(self._hint())
        if notify:
            self._notify(title, detail, sound=sound)

    def _stop_manual(self):
        if self.phase != "running":
            return
        visible = bool(self.root.winfo_viewable())
        self._finish(None, "status.stopped.title", "status.stopped.detail", {"os": platforms.OS_LABEL},
                     notify=not visible, sound=False)

    def _finish_expiry(self):
        if self.mode == "timer":
            self._finish(True, "status.expired.title", "status.expired.timer",
                         {"duration": fmt_duration_words(self.duration)})
        else:
            self._finish(True, "status.expired.title", "status.expired.date",
                         {"date": f"{self.target_dt:%d.%m.%Y %H:%M}"})

    # ------------------------------------------------------------ отрисовка состояния
    def _clock(self, timestamp: float) -> str:
        moment = datetime.fromtimestamp(timestamp)
        if moment.date() == datetime.now().date():
            return moment.strftime("%H:%M")
        return moment.strftime("%d.%m %H:%M")

    def _render_status(self):
        if self.phase == "running":
            self.title_var.set(t("status.running.title"))
            self.title_lbl.configure(fg=ACCENT)
            if self.mode == "timer":
                detail = t("status.running.timer", time=self._clock(self.deadline))
            elif self.mode == "date":
                detail = t("status.running.date", date=f"{self.target_dt:%d.%m.%Y %H:%M}")
            elif self.mode == "forever":
                detail = t("status.running.forever")
            else:
                detail = self._last_detail or ""
            self.detail_var.set(detail)
        elif self.phase == "finished" and self.result:
            res = self.result
            ok = res.get("ok")
            title = t(res["title_key"]) if res.get("title_key") else res.get("title", "")
            if res.get("detail_key"):
                detail = t(res["detail_key"], **res.get("detail_kwargs", {}))
            else:
                detail = res.get("detail", "")
            self.title_var.set(title)
            self.title_lbl.configure(fg=GREEN if ok is True else RED if ok is False else TEXT_MUTED)
            self.detail_var.set(detail)
        else:
            self.title_var.set(t("status.idle.title"))
            self.title_lbl.configure(fg=TEXT)
            self.detail_var.set(t("status.idle.detail"))
        self._set_tabs()
        self._draw_badge()

    def _draw_badge(self):
        px = self.px
        c = self.badge
        h = px(28)
        if self.phase == "running":
            bg, dot, fg, text = BADGE_AWAKE_BG, ACCENT, ACCENT, t("badge.awake")
        else:
            bg, dot, fg, text = BADGE_SLEEP_BG, FAINT, DIM, t("badge.sleeping")
        r = px(3.5)
        font = (SEG, 9, "bold")
        x_dot = px(13) + r
        x_text = x_dot + r + px(7)
        w = x_text + self._measure(text, font) + px(14)  # ширина по тексту, чтобы плашка не была кривой
        try:
            if int(c.cget("width")) != w:
                c.configure(width=w)
        except (tk.TclError, ValueError):
            pass
        c.delete("all")
        fill_round_rect(c, 0, 0, w - 1, h - 1, h / 2, bg)
        c.create_oval(x_dot - r, h / 2 - r, x_dot + r, h / 2 + r, fill=dot, outline=dot)
        c.create_text(x_text, h / 2, text=text, fill=fg, font=font, anchor="w")

    def _draw_ring(self):
        c = self.ring
        S = self.ring_size
        px = self.px
        c.delete("all")
        cx = S / 2.0
        width = px(11)
        radius = S / 2.0 - width / 2.0 - px(2)
        bbox = (cx - radius, cx - radius, cx + radius, cx + radius)
        c.create_oval(*bbox, outline=TRACK, width=width)

        def cup():
            if self._cup_img is not None:
                c.create_image(cx, cx, image=self._cup_img)
            else:
                c.create_text(cx, cx, text="☕", fill=TEXT, font=(EMO, 40))

        if self.phase == "idle":
            cup()
            return
        if self.phase == "running":
            if self.mode in ("timer", "date"):
                rem = max(0.0, self.deadline - time.time())
                progress = rem / self.duration if self.duration > 0 else 0.0
                extent = -359.9 * min(1.0, max(0.0, progress))
                if extent < -1.0:
                    c.create_arc(*bbox, start=90, extent=extent, style="arc", outline=ACCENT, width=width)
                main, sub = fmt_hms(rem), t("ring.left")
            elif self.mode == "forever":
                c.create_arc(*bbox, start=90 - self.spin, extent=-110, style="arc", outline=ACCENT, width=width)
                main, sub = "∞", t("ring.unlimited")
            else:
                c.create_arc(*bbox, start=90 - self.spin, extent=-110, style="arc", outline=ACCENT, width=width)
                main, sub = fmt_hms(time.time() - self.started_wall, up=False), t("ring.running")
            size = 33 if len(main) <= 5 else 24
            c.create_text(cx, cx - px(9), text=main, fill=TEXT, font=(SEG, size, "bold"))
            c.create_text(cx, cx + px(23), text=sub, fill=DIM, font=(SEG, 9))
            return

        res = self.result or {}
        ok = res.get("ok")
        if ok is True:
            c.create_oval(*bbox, outline=GREEN, width=width)
            if res.get("mode") in ("timer", "date"):
                main, sub = "0:00", t("ring.time_up")
            else:
                main, sub = "✓", t("ring.done")
            c.create_text(cx, cx - px(8), text=main, fill=GREEN, font=(SEG, 34, "bold"))
            c.create_text(cx, cx + px(24), text=sub, fill=DIM, font=(SEG, 9))
        elif ok is False:
            c.create_oval(*bbox, outline=RED, width=width)
            c.create_text(cx, cx - px(6), text="!", fill=RED, font=(SEG, 38, "bold"))
            c.create_text(cx, cx + px(26), text=t("ring.error"), fill=DIM, font=(SEG, 9))
        else:
            cup()

    def _update_tray(self):
        if self.tray is None:
            return
        active = self.phase == "running"
        tip = t("tray.tip.active") if active else t("tray.tip.idle")
        self.tray.set_state(active, tip)

    # ------------------------------------------------------------ таймер и опрос
    def _tick(self):
        self._after_tick = None
        if self._closed:
            return
        now = time.time()
        if self.phase == "running":
            if now - self._last_keep_refresh >= 30.0:
                self._last_keep_refresh = now
                self.keep.refresh()
            if self.mode in ("timer", "date"):
                if now >= self.deadline:
                    self._finish_expiry()
            elif self.mode == "goal":
                self._poll_goal(now)
            if self.phase == "running" and self.mode in ("forever", "goal"):
                self.spin = (self.spin + 6.0) % 360.0
        if self.phase == "running" or self._ring_dirty:
            self._draw_ring()
            self._ring_dirty = False
        self._after_tick = self.root.after(100, self._tick)

    def _poll_events(self):
        self._after_events = None
        if self._closed:
            return
        try:
            while True:
                action = self.tray.commands.get_nowait() if self.tray else None
                if action is None:
                    break
                if action == "show":
                    self.show_window()
                elif action == "stop":
                    self._stop_manual()
                elif action == "quit":
                    self.quit()
                    return
        except queue.Empty:
            pass
        if self.guard is not None:
            try:
                self.guard.poll(self.show_window)
            except Exception:
                pass
        self._after_events = self.root.after(150, self._poll_events)

    # ------------------------------------------------------------ окно, тосты, звук
    def show_window(self):
        try:
            self.root.deiconify()
            self.root.lift()
            self.root.attributes("-topmost", True)
            self._after_unpin = self.root.after(200, self._unpin)
            self.root.focus_force()
            platforms.apply_window_style(self.root)
        except tk.TclError:
            pass

    def _unpin(self):
        self._after_unpin = None
        try:
            self.root.attributes("-topmost", False)
        except tk.TclError:
            pass

    def on_close(self):
        """Крестик окна: в Windows/macOS — спрятаться, в Linux — остановить режим и выйти."""
        if platforms.CLOSE_HIDES:
            self.hide_to_tray()
            return
        if self.phase == "running":
            from tkinter import messagebox
            if not messagebox.askyesno(APP_NAME, t("dialog.close_confirm"), parent=self.root):
                return
        self.quit()

    def hide_to_tray(self):
        save_settings(self._collect_cfg())
        self.root.withdraw()
        platform = platforms.PLATFORM
        if self.phase == "running":
            until = t("toast.hidden_running.until", time=self._clock(self.deadline)) \
                if self.mode in ("timer", "date") else ""
            detail = t(f"toast.hidden_running.{platform}", until=until)
            title = t("toast.hidden_running.title")
        else:
            detail = t(f"toast.hidden.detail.{platform}")
            title = t(f"toast.hidden.title.{platform}")
        self._notify(title, detail, sound=False)

    def _play_sound(self):
        platforms.play_sound(self.root)

    def _notify(self, title: str, detail: str, sound: bool = True):
        if sound:
            self._play_sound()
        self._show_toast(title, detail)

    def _show_toast(self, title: str, detail: str):
        self._close_toast()
        px = self.px
        try:
            top = tk.Toplevel(self.root)
            top.overrideredirect(True)
            top.attributes("-topmost", True)
            try:
                top.attributes("-alpha", 0.98)
            except tk.TclError:
                pass
            top.configure(bg=BG)
            w = px(360)
            outer = tk.Frame(top, bg=ACCENT, padx=px(3))
            outer.pack(fill="both", expand=True)
            inner = tk.Frame(outer, bg=TOAST_BG, padx=px(15), pady=px(11))
            inner.pack(fill="both", expand=True)
            t1 = tk.Label(inner, text=title, bg=TOAST_BG, fg=ACCENT, font=(SEG, 10, "bold"), anchor="w")
            t1.pack(fill="x")
            t2 = tk.Label(inner, text=detail, bg=TOAST_BG, fg=TEXT, font=(SEG, 9), anchor="w", justify="left",
                          wraplength=w - px(48))
            t2.pack(fill="x", pady=(px(3), 0))
            top.update_idletasks()
            h = top.winfo_reqheight()
            sw, sh = top.winfo_screenwidth(), top.winfo_screenheight()
            x = max(0, sw - w - px(20))
            y = max(0, sh - h - px(70))
            top.geometry(f"{w}x{h}+{x}+{y}")
            for widget in (top, outer, inner, t1, t2):
                widget.bind("<Button-1>", lambda _e: self._on_toast_click())
            self._toast = top
            self._toast_after = self.root.after(10000, self._close_toast)
        except Exception:
            self._toast = None

    def _on_toast_click(self):
        self._close_toast()
        self.show_window()

    def _close_toast(self):
        if self._toast_after is not None:
            try:
                self.root.after_cancel(self._toast_after)
            except Exception:
                pass
            self._toast_after = None
        if self._toast is not None:
            try:
                self._toast.destroy()
            except Exception:
                pass
            self._toast = None

    # ------------------------------------------------------------ выход
    def _cleanup(self):
        if self.phase == "running":
            self.phase = "idle"
            goal, self.goal = self.goal, None
            if goal is not None:
                try:
                    goal.cancel()
                except Exception:
                    pass
        self.keep.close()
        if self.tray is not None:
            self.tray.stop()

    def quit(self):
        if self._closed:
            return
        self._closed = True
        save_settings(self._collect_cfg())
        self._close_toast()
        for attr in ("_after_tick", "_after_events", "_after_unpin"):
            after_id = getattr(self, attr)
            setattr(self, attr, None)
            if after_id is not None:
                try:
                    self.root.after_cancel(after_id)
                except Exception:
                    pass
        self._cleanup()
        try:
            self.root.destroy()
        except tk.TclError:
            pass
