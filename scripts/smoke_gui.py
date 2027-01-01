"""Короткая проверка настоящего окна Take Coffee (для CI под Linux/Xvfb и для ручного запуска).

Запуск:  python scripts/smoke_gui.py
На Linux без графической сессии:  xvfb-run -a python3 scripts/smoke_gui.py
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

tmp = tempfile.mkdtemp(prefix="tc_smoke_")
os.environ["TAKE_COFFEE_CONFIG_DIR"] = tmp
os.environ["TAKE_COFFEE_LANG"] = "ru"

import tkinter as tk  # noqa: E402

from take_coffee import APP_NAME, platforms  # noqa: E402
from take_coffee.app import TakeCoffeeApp  # noqa: E402
from take_coffee.i18n import get_lang, t  # noqa: E402
from take_coffee.settings import load_settings  # noqa: E402
from take_coffee.widgets import Stepper  # noqa: E402


def walk(widget):
    for child in widget.winfo_children():
        yield child
        yield from walk(child)


def pump(root: tk.Tk, sec: float) -> None:
    end = time.time() + sec
    while time.time() < end:
        root.update()
        time.sleep(0.01)


def main() -> int:
    root = tk.Tk()
    app = TakeCoffeeApp(root, tray=None, guard=None)
    pump(root, 0.5)
    assert root.title() == APP_NAME
    assert app.phase == "idle" and app.tab == "timer", (app.phase, app.tab)
    assert set(app.tabs) == {"date", "timer", "goal", "forever"}

    # все вкладки и подвкладки цели открываются без ошибок
    for key in ("date", "goal", "forever", "timer"):
        app.select_tab(key)
        pump(root, 0.1)
        assert app.tab == key
    for key in ("file", "process", "command"):
        app.select_tab("goal")
        app._select_goal_type(key)
        pump(root, 0.1)
        assert app.goal_type == key and app.goal_hint_var.get()

    # числа вводятся собственными степперами; combobox процесса — потомок canvas-поля,
    # иначе его перекрывает картинка скруглённой рамки
    assert not any(isinstance(w, tk.Spinbox) for w in walk(app.wrap))
    app.select_tab("timer")
    pump(root, 0.1)
    assert len([w for w in walk(app.panels["timer"]) if isinstance(w, Stepper)]) == 2
    app.select_tab("goal")
    app._select_goal_type("process")
    pump(root, 0.15)
    assert app.proc_box.master is app.proc_field and app.proc_box.winfo_ismapped()
    app.v_gproc.set("chrome.exe")
    pump(root, 0.05)
    assert app.proc_box.get() == "chrome.exe"

    # рамка поля пути — статичная картинка скруглённого поля: при фокусе и вводе она не меняется,
    # а само поле ввода плоское, без системной рамки и без подсветки фокуса
    app.select_tab("goal")
    app._select_goal_type("file")
    path_entry = app.path_entry
    assert isinstance(path_entry, tk.Entry) and path_entry.cget("relief") == "flat"
    assert int(path_entry.cget("highlightthickness")) == 0 and int(path_entry.cget("bd")) == 0
    assert path_entry.cget("highlightbackground") == path_entry.cget("highlightcolor"), (
        path_entry.cget("highlightbackground"), path_entry.cget("highlightcolor"))
    pump(root, 0.1)
    assert app.path_box.find_withtag("all"), "у скруглённого поля нет фоновой картинки"
    bg_item = app.path_box.find_withtag("all")[0]
    bg_image = app.path_box.itemcget(bg_item, "image")
    path_entry.focus_force()
    path_entry.insert(0, "C:/tmp/file.txt")
    pump(root, 0.1)
    assert app.path_box.itemcget(bg_item, "image") == bg_image, "рамка поля сменила картинку при фокусе/вводе"
    assert path_entry.cget("highlightcolor") == path_entry.cget("highlightbackground")
    assert path_entry.cget("selectbackground") == "#3E2B1C"

    # пустой таймер -> понятная ошибка, режим не запущен
    app.select_tab("timer")
    app.v_th.set("0")
    app.v_tm.set("0")
    app._primary()
    pump(root, 0.1)
    assert app.phase == "idle" and "больше нуля" in app.msg_var.get(), app.msg_var.get()

    # запуск и ручная остановка (настоящий KeepAwake; без бэкенда приложение честно предупредит)
    app.v_th.set("0")
    app.v_tm.set("1")
    app._primary()
    pump(root, 0.3)
    assert app.phase == "running" and app.keep.enabled and app.mode == "timer", (app.phase, app.msg_var.get())
    print("keep backend:", getattr(app.keep, "backend", "") or "нет", "active:", getattr(app.keep, "active", None))
    app._primary()
    pump(root, 0.2)
    assert app.phase == "finished" and not app.keep.enabled

    # смена языка на лету: окно пересобирается, поэтому тёмный заголовок и иконки должны применяться заново
    calls = {"style": 0, "icon": 0}
    orig_style, orig_icon = platforms.apply_window_style, platforms.set_window_icon

    def _count_style(r, *a, **k):
        calls["style"] += 1
        return orig_style(r, *a, **k)

    def _count_icon(r, *a, **k):
        calls["icon"] += 1
        return orig_icon(r, *a, **k)

    platforms.apply_window_style, platforms.set_window_icon = _count_style, _count_icon
    try:
        app.set_language("en")
    finally:
        platforms.apply_window_style, platforms.set_window_icon = orig_style, orig_icon
    pump(root, 0.3)
    assert get_lang() == "en" and app.title_var.get() == t("status.stopped.title"), app.title_var.get()
    assert calls["style"] >= 1 and calls["icon"] >= 1, calls
    app.select_tab("goal")
    app._select_goal_type("process")
    pump(root, 0.1)
    assert app.goal_hint_var.get() == t("goal.hint.process", example=t(f"hint.{platforms.PLATFORM}.process_example"))
    app.set_language("ru")
    pump(root, 0.3)
    assert get_lang() == "ru"

    # значения и язык сохраняются в settings.json
    app.select_tab("timer")
    app.v_th.set("3")
    app.v_tm.set("7")
    app.quit()
    saved = load_settings()
    assert saved.get("language") == "ru" and saved.get("timer_h") == "3" and saved.get("timer_m") == "7", saved
    print(f"GUI SMOKE OK: {sys.platform}, Tk {tk.TkVersion}, {APP_NAME}")
    return 0


if __name__ == "__main__":
    try:
        code = main()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    raise SystemExit(code)
