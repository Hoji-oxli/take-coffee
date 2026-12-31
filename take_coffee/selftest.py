"""Самопроверка логики без интерфейса: `python main.py --selftest`.

Проверяются форматирование, разбор полей, все четыре цели, удержание экрана и
сборка команд для macOS/Linux (их можно проверить на любой ОС).
"""
from __future__ import annotations

import ctypes
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime

from . import platforms
from .core import (
    CommandGoal,
    FileGoal,
    FolderGoal,
    ProcessGoal,
    fmt_duration_words,
    fmt_hms,
    fmt_size,
    parse_date_fields,
    parse_timer_fields,
)
from .platforms import base as posix_base
from .platforms import linux as linux_impl
from .platforms import macos as macos_impl


def _out(text: str) -> None:
    if sys.stdout is not None:
        try:
            print(text)
        except Exception:
            pass


PLATFORM_API = (
    "KeepAwake", "SingleInstance", "create_tray", "process_names", "normalize_process_name",
    "spawn_command", "kill_command", "play_sound", "apply_window_style", "after_root_ready",
    "setup_dpi", "set_window_icon", "PLATFORM", "IS_WINDOWS", "IS_MACOS", "IS_LINUX",
    "TRAY_NATIVE", "CLOSE_HIDES", "OS_LABEL",
)


def _module_top_level_names(path: str) -> set[str]:
    """Имена, определённые на верхнем уровне модуля (без импорта самого модуля)."""
    import ast

    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read(), filename=path)
    names: set[str] = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    names.add(target.id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names.add(node.target.id)
    return names


def _check_platform_modules() -> None:
    """У win.py, macos.py и linux.py должен быть одинаковый набор имён.

    Если имя добавлено только в одну ОС (как когда-то create_tray), на другой ОС
    приложение падает уже на импорте. Проверяем исходники всех трёх модулей и
    импорт чужой POSIX-реализации в отдельном процессе — на любой ОС.
    """
    if not getattr(sys, "frozen", False):
        folder = os.path.dirname(os.path.abspath(macos_impl.__file__))
        for mod in ("win", "macos", "linux"):
            path = os.path.join(folder, mod + ".py")
            missing = sorted(set(PLATFORM_API) - _module_top_level_names(path))
            assert not missing, f"{mod}.py: нет {missing}"

        repo_root = os.path.dirname(os.path.dirname(folder))
        code = (
            "import sys\n"
            "sys.path.insert(0, sys.argv[2])\n"
            "sys.platform = sys.argv[1]\n"
            "import take_coffee.platforms as p\n"
            "import take_coffee.app, take_coffee.entry\n"
            "missing = [n for n in sys.argv[3].split(',') if not hasattr(p, n)]\n"
            "assert not missing, missing\n"
            "assert p.PLATFORM == ('macos' if sys.argv[1] == 'darwin' else 'linux'), p.PLATFORM\n"
            "assert p.create_tray(None) is None\n"
        )
        for plat in ("linux", "darwin"):
            if sys.platform == plat:
                continue
            res = subprocess.run(
                [sys.executable, "-c", code, plat, repo_root, ",".join(PLATFORM_API)],
                cwd=repo_root, capture_output=True, text=True, timeout=60,
            )
            assert res.returncode == 0, f"импорт под {plat}: {res.stderr.strip()[-500:]}"

    for name in PLATFORM_API:
        assert hasattr(platforms.impl, name), f"{platforms.impl.__name__}: нет {name}"
    assert callable(platforms.create_tray)
    _out("ok: платформенный слой (win/macos/linux — одинаковые имена, импорт под чужой ОС)")


def _check_portable_platform_helpers() -> None:
    """Команды для macOS/Linux собираются правильно (проверяем на любой ОС)."""
    assert macos_impl.caffeinate_cmd(123)[-2:] == ["-w", "123"]
    assert macos_impl.caffeinate_cmd(123)[0] == "/usr/bin/caffeinate"

    cmd = linux_impl.dbus_inhibit_cmd("gdbus", "gnome", "org.gnome.SessionManager", "/org/gnome/SessionManager",
                                      "org.gnome.SessionManager.Inhibit")
    assert cmd[:3] == ["gdbus", "call", "--session"], cmd
    assert cmd[-3:] == ["0", "12", '"Take Coffee keeps the screen awake"'], cmd
    cmd = linux_impl.dbus_inhibit_cmd("dbus-send", "gnome", "org.gnome.SessionManager", "/org/gnome/SessionManager",
                                      "org.gnome.SessionManager.Inhibit")
    assert "uint32:12" in cmd and "string:Take Coffee" in cmd and cmd[-3] == "uint32:0", cmd
    cmd = linux_impl.dbus_inhibit_cmd("dbus-send", "screensaver", "org.freedesktop.ScreenSaver", "/ScreenSaver",
                                      "org.freedesktop.ScreenSaver.Inhibit")
    assert cmd[-2:] == ["string:Take Coffee", "string:Take Coffee keeps the screen awake"], cmd
    cmd = linux_impl.dbus_uninhibit_cmd("gdbus", "org.freedesktop.ScreenSaver", "/ScreenSaver",
                                        "org.freedesktop.ScreenSaver.UnInhibit", 77)
    assert cmd[-1] == "77" and cmd[-2] == "org.freedesktop.ScreenSaver.UnInhibit", cmd
    cmd = linux_impl.dbus_uninhibit_cmd("dbus-send", "org.gnome.SessionManager", "/org/gnome/SessionManager",
                                        "org.gnome.SessionManager.Uninhibit", 77)
    assert cmd[-1] == "uint32:77" and cmd[-2] == "org.gnome.SessionManager.Uninhibit", cmd
    assert linux_impl.parse_dbus_cookie("   uint32 4711\n") == 4711
    assert linux_impl.parse_dbus_cookie("(uint32 99,)\n") == 99
    assert linux_impl.parse_dbus_cookie("") is None
    assert linux_impl.parse_proc_cmdline(b"/usr/lib/firefox/firefox\0-flag\0") == "firefox"
    assert linux_impl.parse_proc_cmdline(b"") == ""
    assert posix_base.parse_ps_names("/usr/bin/foo\n\n  bar  \n") == ["foo", "bar"]
    _out("ok: команды платформ (macOS/Linux)")


def _make_sleep_helper(tmp: str) -> tuple[str, subprocess.Popen]:
    """Запускает безобидный процесс с уникальным именем, чтобы проверить ProcessGoal."""
    if platforms.IS_WINDOWS:
        exe_name = "tc_selftest_ping.exe"
        exe_path = os.path.join(tmp, exe_name)
        system32 = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")
        shutil.copyfile(os.path.join(system32, "ping.exe"), exe_path)
        proc = subprocess.Popen([exe_path, "-n", "3", "127.0.0.1"], stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                creationflags=platforms.impl.CREATE_NO_WINDOW)
        return exe_name, proc
    exe_name = "tc_selftest_sl"
    exe_path = os.path.join(tmp, exe_name)
    source = shutil.which("sleep") or "/bin/sleep"
    shutil.copyfile(os.path.realpath(source), exe_path)
    os.chmod(exe_path, 0o755)
    proc = subprocess.Popen([exe_path, "4"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, start_new_session=True)
    return exe_name, proc


def run_selftest() -> int:
    # 1. структуры Win32 (только на Windows)
    if platforms.IS_WINDOWS:
        from .platforms import win as win_impl
        assert ctypes.sizeof(win_impl.NOTIFYICONDATAW) == 976, ctypes.sizeof(win_impl.NOTIFYICONDATAW)
        assert ctypes.sizeof(win_impl.PROCESSENTRY32W) == 568, ctypes.sizeof(win_impl.PROCESSENTRY32W)
    _out(f"ok: платформа {sys.platform}")

    # 1б. платформенный слой: одинаковый набор имён и импорт под чужой ОС
    _check_platform_modules()

    # 2. форматирование и разбор полей
    assert fmt_hms(0) == "0:00" and fmt_hms(29.2) == "0:30" and fmt_hms(60) == "1:00"
    assert fmt_hms(3600) == "1:00:00" and fmt_hms(3600.4, up=False) == "1:00:00"
    assert fmt_size(512) == "512 Б" and fmt_size(1024) == "1,0 КБ" and fmt_size(120.4 * 1024 * 1024) == "120,4 МБ"
    assert fmt_duration_words(1800) == "30 мин" and fmt_duration_words(3600) == "1 ч" and fmt_duration_words(5400) == "1 ч 30 мин"
    assert parse_timer_fields("0", "30") == 1800 and parse_timer_fields("2", "") == 7200
    for bad in (("0", "0"), ("abc", "5"), ("-1", "10")):
        try:
            parse_timer_fields(*bad)
            raise AssertionError(f"должно было упасть: {bad}")
        except ValueError:
            pass
    now = datetime(2026, 12, 27, 12, 0, 0)
    spec = parse_date_fields("27", "12", "2026", "22", "00", now=now)
    assert spec["duration"] == 10 * 3600 and spec["target"] == datetime(2026, 12, 27, 22, 0)
    for bad in (("27", "12", "2026", "11", "00"), ("31", "02", "2026", "22", "00"), ("", "1", "2026", "22", "00")):
        try:
            parse_date_fields(*bad, now=now)
            raise AssertionError(f"должно было упасть: {bad}")
        except ValueError:
            pass
    _out("ok: форматирование и разбор полей")

    # 3. команды для macOS/Linux (собираются на любой ОС)
    _check_portable_platform_helpers()

    # 4. имена процессов текущей ОС
    names = platforms.process_names()
    assert names, "список процессов пуст"
    _out(f"ok: process_names ({len(names)} имён)")

    tmp = tempfile.mkdtemp(prefix="tc_selftest_")
    try:
        # 5. FileGoal: ждём появление и стабилизацию размера
        fpath = os.path.join(tmp, "movie.part")
        fg = FileGoal(fpath, quiet=0.4)
        done, detail = fg.poll(time.time())
        assert not done and "Ждём появление" in detail, detail
        with open(fpath, "wb") as f:
            f.write(b"x" * 1000)
        done, detail = fg.poll(time.time())
        assert not done and ("1000 Б" in detail or "1,0 КБ" in detail), detail
        time.sleep(0.2)
        with open(fpath, "ab") as f:
            f.write(b"y" * 500)
        done, _ = fg.poll(time.time())
        assert not done
        time.sleep(0.45)
        done, detail = fg.poll(time.time())
        assert done and "movie.part" in detail and "1,5 КБ" in detail, detail
        _out("ok: FileGoal")

        # 6. FolderGoal: .crdownload растёт, потом переименовывается
        folder = os.path.join(tmp, "downloads")
        os.mkdir(folder)
        dg = FolderGoal(folder, quiet=0.4)
        done, detail = dg.poll(time.time())
        assert not done and "Ждём начало загрузки" in detail, detail
        part = os.path.join(folder, "archive.zip.crdownload")
        with open(part, "wb") as f:
            f.write(b"z" * 4096)
        done, detail = dg.poll(time.time())
        assert not done and "archive.zip.crdownload" in detail and "4,0 КБ" in detail, detail
        time.sleep(0.15)
        with open(part, "ab") as f:
            f.write(b"z" * 4096)
        done, _ = dg.poll(time.time())
        assert not done
        time.sleep(0.15)
        final = os.path.join(folder, "archive.zip")
        os.rename(part, final)
        done, detail = dg.poll(time.time())
        assert not done, detail
        time.sleep(0.45)
        done, detail = dg.poll(time.time())
        assert done and "archive.zip" in detail and "8,0 КБ" in detail, detail
        _out("ok: FolderGoal")

        # 7. ProcessGoal: копируем системную утилиту под своим именем и ждём завершения
        exe_name, proc = _make_sleep_helper(tmp)
        exe_path = os.path.join(tmp, exe_name)
        pg = ProcessGoal(exe_name, interval=0.1)
        seen_running = False
        finished = False
        deadline = time.time() + 25
        detail = ""
        while time.time() < deadline:
            proc.poll()  # забрать завершившийся процесс, иначе на POSIX он остаётся зомби в списке процессов
            done, detail = pg.poll(time.time())
            if "работает" in detail:
                seen_running = True
            if done:
                finished = True
                break
            time.sleep(0.1)
        proc.wait(timeout=10)
        assert seen_running and finished and exe_name in detail, (seen_running, finished, detail)
        pg2 = ProcessGoal("definitely_not_running_xyz", interval=0.1)
        done, detail = pg2.poll(time.time())
        assert not done and "Ждём запуск" in detail, detail
        _out("ok: ProcessGoal")

        # 8. CommandGoal: успешная и неуспешная команда
        if platforms.IS_WINDOWS:
            ok_cmd, bad_cmd = f'"{exe_path}" -n 2 127.0.0.1', "cmd /c exit 3"
        else:
            ok_cmd, bad_cmd = f'"{exe_path}" 1', 'sh -c "exit 3"'
        cg = CommandGoal(ok_cmd)
        done, detail = False, ""
        t0 = time.time()
        while time.time() - t0 < 15:
            done, detail = cg.poll(time.time())
            if done:
                break
            time.sleep(0.1)
        assert done and "успешно" in detail, detail
        cg2 = CommandGoal(bad_cmd)
        done, detail = False, ""
        t0 = time.time()
        while time.time() - t0 < 15:
            done, detail = cg2.poll(time.time())
            if done:
                break
            time.sleep(0.05)
        assert done and "с кодом 3" in detail, detail

        # отмена незавершённой команды действительно её останавливает
        cg3 = CommandGoal(ok_cmd)
        time.sleep(0.2)
        cg3.cancel()
        t0 = time.time()
        while time.time() - t0 < 5 and cg3.proc.poll() is None:
            time.sleep(0.05)
        assert cg3.proc.poll() is not None, "cancel() не остановил команду"
        _out("ok: CommandGoal")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # 9. удержание экрана включается и снимается
    keep = platforms.KeepAwake()
    keep.enable()
    assert keep.enabled
    keep.refresh()
    backend = getattr(keep, "backend", "") or "n/a"
    active = getattr(keep, "active", True)
    keep.disable()
    assert not keep.enabled
    keep.close()
    _out(f"ok: KeepAwake (backend: {backend or 'нет доступного'}, active: {active})")

    # 10. переводы: одинаковый набор ключей и одинаковые подстановки во всех языках
    from .i18n import TRANSLATIONS, available_languages, set_lang, t
    import re

    def placeholders(text: str) -> set:
        return set(re.findall(r"\{(\w+)\}", text))

    base = TRANSLATIONS["ru"]
    assert set(base) == set(TRANSLATIONS[available_languages()[0][0]])
    for code, table in TRANSLATIONS.items():
        assert set(table) == set(base), (code, sorted(set(base) ^ set(table)))
        for key, text in table.items():
            assert placeholders(text) == placeholders(base[key]), (code, key)
    assert set_lang("en") == "en" and t("badge.awake") == "Awake"
    assert t("tab.missing_key") == "tab.missing_key"
    assert fmt_size(1536) == "1.5 KB" and fmt_duration_words(5400) == "1 h 30 min"
    set_lang("ru")
    assert t("badge.awake") == "Бодрствует" and fmt_size(1536) == "1,5 КБ"
    _out(f"ok: переводы ({len(available_languages())} языка, {len(base)} строк)")

    _out("SELFTEST OK")
    return 0
