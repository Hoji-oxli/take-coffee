"""macOS: удержание экрана через /usr/bin/caffeinate, окно при закрытии прячется в Dock.

Системного трея нет (Tkinter не умеет menu bar без PyObjC), поэтому:
  * закрытие окна прячет его, приложение продолжает работать в Dock;
  * клик по значку в Dock возвращает окно (событие Tk tk::mac::ReopenApplication);
  * Cmd+Q / «Выйти» корректно останавливает режим (tk::mac::Quit).
"""
from __future__ import annotations

import os
import subprocess
import time

from .base import SingleInstancePOSIX, bell, kill_tree, run_ps_names, set_photo_icon, spawn_shell

IS_WINDOWS = False
IS_MACOS = True
IS_LINUX = False
TRAY_NATIVE = False
HIDE_NAME: str | None = "Dock"
CLOSE_HIDES = True
HIDE_HINT = "Закройте окно — Take Coffee останется в Dock и продолжит работу"
HIDE_OPEN_HINT = "Нажмите на значок Take Coffee в Dock, чтобы открыть окно или выйти."
STOP_HINT = "Нажмите «Остановить» в окне — окно можно закрыть, приложение останется в Dock."
OS_LABEL = "macOS"
PROCESS_EXAMPLE = "Google Chrome, firefox"
PROCESS_INPUT_EXAMPLE = "firefox"
COMMAND_EXAMPLE = "sleep 3600"

CAFFEINATE = "/usr/bin/caffeinate"
SOUND = "/System/Library/Sounds/Glass.aiff"


# ---------------------------------------------------------------- удержание экрана
def caffeinate_cmd(pid: int | None = None) -> list[str]:
    """caffeinate держит экран (-d) и не даёт системе уснуть от простоя (-i), пока жив наш процесс (-w)."""
    return [CAFFEINATE, "-d", "-i", "-s", "-w", str(pid if pid is not None else os.getpid())]


class KeepAwake:
    """Держит экран включённым дочерним процессом caffeinate (официальная утилита Apple)."""

    backend = "caffeinate"

    def __init__(self):
        self.enabled = False
        self.active = False
        self.reason = ""
        self._proc: subprocess.Popen | None = None

    def _spawn(self) -> bool:
        if not os.path.exists(CAFFEINATE):
            self.reason = "не найден /usr/bin/caffeinate"
            return False
        try:
            proc = subprocess.Popen(
                caffeinate_cmd(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        except OSError as exc:
            self.reason = f"caffeinate не запустился: {exc}"
            return False
        time.sleep(0.1)
        if proc.poll() is not None:
            self.reason = "caffeinate сразу завершился"
            return False
        self._proc = proc
        self.reason = ""
        return True

    def enable(self):
        if self.enabled:
            return
        self.enabled = True
        self.active = self._spawn()

    def refresh(self):
        if self.enabled and (self._proc is None or self._proc.poll() is not None):
            self.active = self._spawn()

    def disable(self):
        if not self.enabled:
            return
        self.enabled = False
        self.active = False
        proc, self._proc = self._proc, None
        if proc is not None:
            try:
                proc.terminate()
                proc.wait(timeout=2)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass

    def close(self):
        self.disable()


# ---------------------------------------------------------------- процессы
def process_names() -> list[str]:
    return run_ps_names()


def normalize_process_name(name: str) -> str:
    return name


# ---------------------------------------------------------------- команды и звук
def spawn_command(cmdline: str) -> subprocess.Popen:
    return spawn_shell(cmdline)


def kill_command(proc: subprocess.Popen) -> None:
    kill_tree(proc)


def play_sound(root) -> None:
    if os.path.exists(SOUND):
        try:
            subprocess.Popen(
                ["/usr/bin/afplay", SOUND], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return
        except OSError:
            pass
    bell(root)


# ---------------------------------------------------------------- окно
def setup_dpi() -> None:
    pass  # Retina Tk обрабатывает сам


def apply_window_style(root, retries: int = 0) -> None:
    pass  # на macOS заголовок окна системный


def after_root_ready(root, on_show, on_quit=None) -> None:
    """Учим Tk macOS-событиям: клик по значку в Dock и Cmd+Q."""
    try:
        root.createcommand("tk::mac::ReopenApplication", on_show)
    except Exception:
        pass
    if on_quit is not None:
        try:
            root.createcommand("tk::mac::Quit", on_quit)
        except Exception:
            pass


def set_window_icon(root) -> None:
    set_photo_icon(root)


# ---------------------------------------------------------------- один экземпляр
SingleInstance = SingleInstancePOSIX
