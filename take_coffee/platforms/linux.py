"""Linux: удержание экрана через D-Bus ингибиторы рабочего стола и systemd-inhibit.

Трея нет (стандартный Tkinter его не умеет), поэтому закрытие окна останавливает режим и выходит из приложения.

Порядок удержания (что найдётся, всё и включается):
  * D-Bus org.gnome.SessionManager.Inhibit (GNOME: флаги 12 = не засыпать + не гаснуть от простоя);
  * D-Bus org.freedesktop.ScreenSaver.Inhibit (KDE, XFCE, Cinnamon, MATE и другие);
  * systemd-inhibit --what=idle:sleep ... cat (logind: сессия не уходит в простой и сон).
Вызовы идут через gdbus или dbus-send — они есть почти в любом десктопном Linux.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import time

from .. import APP_NAME
from ..i18n import t
from .base import SingleInstancePOSIX, bell, kill_tree, run_ps_names, set_photo_icon, spawn_shell

PLATFORM = "linux"
IS_WINDOWS = False
IS_MACOS = False
IS_LINUX = True
TRAY_NATIVE = False
CLOSE_HIDES = False
OS_LABEL = "Linux"

REASON = "Take Coffee keeps the screen awake"
GNOME_FLAGS = 12  # 4 = не уходить в сон, 8 = не становиться idle (экран не гаснет)

# (короткое имя, шина, объект, метод включения, метод выключения)
DBUS_SPECS = (
    ("gnome-session", "org.gnome.SessionManager", "/org/gnome/SessionManager",
     "org.gnome.SessionManager.Inhibit", "org.gnome.SessionManager.Uninhibit"),
    ("screensaver", "org.freedesktop.ScreenSaver", "/ScreenSaver",
     "org.freedesktop.ScreenSaver.Inhibit", "org.freedesktop.ScreenSaver.UnInhibit"),
)


# ---------------------------------------------------------------- D-Bus через CLI
def dbus_inhibit_cmd(tool: str, kind: str, dest: str, path: str, method: str) -> list[str]:
    """Команда для вызова Inhibit через gdbus или dbus-send (kind: 'gnome' или 'screensaver')."""
    if kind == "gnome":
        params = (("s", APP_NAME), ("u", 0), ("u", GNOME_FLAGS), ("s", REASON))
    else:
        params = (("s", APP_NAME), ("s", REASON))
    if tool == "gdbus":
        args = [f'"{v}"' if typ == "s" else str(v) for typ, v in params]
        return ["gdbus", "call", "--session", "--dest", dest, "--object-path", path, "--method", method, *args]
    args = [f"string:{v}" if typ == "s" else f"uint32:{v}" for typ, v in params]
    return ["dbus-send", "--session", "--print-reply=literal", f"--dest={dest}", path, method, *args]


def dbus_uninhibit_cmd(tool: str, dest: str, path: str, method: str, cookie: int) -> list[str]:
    if tool == "gdbus":
        return ["gdbus", "call", "--session", "--dest", dest, "--object-path", path, "--method", method, str(cookie)]
    return ["dbus-send", "--session", "--print-reply=literal", f"--dest={dest}", path, method, f"uint32:{cookie}"]


def parse_dbus_cookie(output: str) -> int | None:
    """Достаёт cookie из ответа gdbus `(uint32 123,)` или dbus-send `   uint32 123`."""
    match = re.search(r"uint32\s+(\d+)", output)
    return int(match.group(1)) if match else None


def _run_cmd(cmd: list[str], timeout: float = 3.0) -> tuple[int, str]:
    try:
        res = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return 127, ""
    return res.returncode, res.stdout.decode("utf-8", "replace")


def _dbus_tool() -> str | None:
    for tool in ("gdbus", "dbus-send"):
        if shutil.which(tool):
            return tool
    return None


class _DbusInhibitor:
    """Один D-Bus ингибитор: Inhibit при включении, Un(in)hibit(cookie) при выключении."""

    def __init__(self, name: str, tool: str, dest: str, path: str, inhibit_method: str, uninhibit_method: str,
                 kind: str):
        self.name = name
        self.tool = tool
        self.dest = dest
        self.path = path
        self.inhibit_method = inhibit_method
        self.uninhibit_method = uninhibit_method
        self.kind = kind
        self.cookie: int | None = None

    def start(self) -> bool:
        code, out = _run_cmd(dbus_inhibit_cmd(self.tool, self.kind, self.dest, self.path, self.inhibit_method))
        cookie = parse_dbus_cookie(out)
        if code == 0 and cookie is not None:
            self.cookie = cookie
            return True
        return False

    def stop(self) -> None:
        if self.cookie is None:
            return
        cookie, self.cookie = self.cookie, None
        _run_cmd(dbus_uninhibit_cmd(self.tool, self.dest, self.path, self.uninhibit_method, cookie))


# ---------------------------------------------------------------- systemd-inhibit
SYSTEMD_INHIBIT_CMD = ["systemd-inhibit", "--what=idle:sleep", f"--who={APP_NAME}", f"--why={REASON}",
                       "--mode=block", "cat"]


class _SystemdInhibitor:
    """systemd-inhibit держит блокировку, пока жив `cat`; закрываем его stdin — блокировка снимается."""

    def __init__(self):
        self.path = shutil.which("systemd-inhibit")
        self.proc: subprocess.Popen | None = None

    def start(self) -> bool:
        if not self.path or not shutil.which("cat"):
            return False
        try:
            proc = subprocess.Popen(
                [self.path, *SYSTEMD_INHIBIT_CMD[1:]],
                stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        except OSError:
            return False
        time.sleep(0.2)
        if proc.poll() is not None:  # нет systemd/DBus — утилита сразу завершилась
            return False
        self.proc = proc
        return True

    def stop(self) -> None:
        proc, self.proc = self.proc, None
        if proc is None:
            return
        try:
            if proc.stdin is not None:
                proc.stdin.close()
        except OSError:
            pass
        try:
            proc.wait(timeout=1.5)
        except subprocess.TimeoutExpired:
            proc.kill()
            try:
                proc.wait(timeout=1)
            except subprocess.TimeoutExpired:
                pass


# ---------------------------------------------------------------- удержание экрана
class KeepAwake:
    """Держит экран и систему включёнными всеми доступными способами; active = хоть один сработал."""

    backend = ""

    def __init__(self):
        self.enabled = False
        self.active = False
        self.backend = ""
        self.reason = ""
        self._dbus: list[_DbusInhibitor] = []
        self._systemd: _SystemdInhibitor | None = None

    def enable(self):
        if self.enabled:
            return
        self.enabled = True
        started: list[str] = []
        tool = _dbus_tool()
        if tool:
            for name, dest, path, inhibit_method, uninhibit_method in DBUS_SPECS:
                kind = "gnome" if name == "gnome-session" else "screensaver"
                item = _DbusInhibitor(name, tool, dest, path, inhibit_method, uninhibit_method, kind)
                if item.start():
                    self._dbus.append(item)
                    started.append(name)
        systemd = _SystemdInhibitor()
        if systemd.start():
            self._systemd = systemd
            started.append("systemd-inhibit")
        self.backend = ", ".join(started)
        self.active = bool(started)
        self.reason = "" if self.active else t("keep.linux.no_tools")

    def refresh(self):
        if self.enabled and not self.active:
            self.enabled = False
            self.enable()  # попробовать ещё раз (вдруг сессия D-Bus появилась позже)

    def disable(self):
        if not self.enabled:
            return
        self.enabled = False
        self.active = False
        for item in self._dbus:
            try:
                item.stop()
            except Exception:
                pass
        self._dbus = []
        if self._systemd is not None:
            try:
                self._systemd.stop()
            except Exception:
                pass
            self._systemd = None
        self.backend = ""

    def close(self):
        self.disable()


# ---------------------------------------------------------------- процессы
def parse_proc_cmdline(raw: bytes) -> str:
    """Имя программы из /proc/<pid>/cmdline (argv[0] без пути)."""
    if not raw:
        return ""
    return os.path.basename(raw.split(b"\0", 1)[0].decode("utf-8", "replace"))


def _is_zombie(pid: str) -> bool:
    """Завершившийся, но ещё не убранный родителем процесс (в /proc остаётся с именем, но уже не работает)."""
    try:
        with open(f"/proc/{pid}/stat", "rb") as f:
            data = f.read()
    except OSError:
        return True
    end = data.rfind(b")")
    return end == -1 or data[end + 2:end + 3] == b"Z"


def process_names() -> list[str]:
    """Имена процессов из /proc: comm (до 15 символов) и имя файла из cmdline (полное). Зомби пропускаем."""
    names: list[str] = []
    try:
        entries = os.listdir("/proc")
    except OSError:
        return run_ps_names()
    for entry in entries:
        if not entry.isdigit() or _is_zombie(entry):
            continue
        try:
            with open(f"/proc/{entry}/comm", encoding="utf-8", errors="replace") as f:
                comm = f.read().strip()
            if comm:
                names.append(comm)
        except OSError:
            pass
        try:
            with open(f"/proc/{entry}/cmdline", "rb") as f:
                base = parse_proc_cmdline(f.read())
            if base:
                names.append(base)
        except OSError:
            pass
    return names or run_ps_names()


def normalize_process_name(name: str) -> str:
    return name


# ---------------------------------------------------------------- команды и звук
def spawn_command(cmdline: str) -> subprocess.Popen:
    return spawn_shell(cmdline)


def kill_command(proc: subprocess.Popen) -> None:
    kill_tree(proc)


def play_sound(root) -> None:
    sample = "/usr/share/sounds/freedesktop/stereo/complete.oga"
    for player in ("paplay", "pw-play"):
        path = shutil.which(player)
        if path and os.path.exists(sample):
            try:
                subprocess.Popen([path, sample], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
                return
            except OSError:
                pass
    canberra = shutil.which("canberra-gtk-play")
    if canberra:
        try:
            subprocess.Popen([canberra, "-i", "complete"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
            return
        except OSError:
            pass
    bell(root)


# ---------------------------------------------------------------- трей
def create_tray(commands):
    """Системного трея нет: приложение работает без него (панель задач)."""
    return None


# ---------------------------------------------------------------- окно
def setup_dpi() -> None:
    pass


def apply_window_style(root, retries: int = 0) -> None:
    pass  # тёмная тема заголовка зависит от оконного менеджера


def after_root_ready(root, on_show, on_quit=None) -> None:
    pass


def set_window_icon(root) -> None:
    set_photo_icon(root)


# ---------------------------------------------------------------- один экземпляр
SingleInstance = SingleInstancePOSIX
