"""Общие куски для macOS и Linux (POSIX). Используется только стандартная библиотека."""
from __future__ import annotations

import os
import signal
import subprocess
import time

from ..paths import settings_dir


def parse_ps_names(output: str) -> list[str]:
    """Из вывода `ps -A -o comm=` делает список имён процессов (без путей)."""
    names: list[str] = []
    for line in output.splitlines():
        name = os.path.basename(line.strip())
        if name:
            names.append(name)
    return names


def run_ps_names() -> list[str]:
    """Имена процессов через ps (есть и в macOS, и в Linux)."""
    try:
        res = subprocess.run(
            ["ps", "-A", "-o", "comm="],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=5, env={**os.environ, "LC_ALL": "C"},
        )
    except (OSError, subprocess.SubprocessError):
        return []
    return parse_ps_names(res.stdout.decode("utf-8", "replace"))


def spawn_shell(cmdline: str) -> subprocess.Popen:
    """Запуск пользовательской команды без окна, в отдельной сессии (чтобы можно было убить всё дерево)."""
    return subprocess.Popen(
        cmdline, shell=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def kill_tree(proc: subprocess.Popen) -> None:
    """Останавливает команду вместе с дочерними процессами."""
    if proc.poll() is not None:
        return
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
    except (OSError, ProcessLookupError):
        try:
            proc.kill()
        except OSError:
            pass


def bell(root) -> None:
    try:
        root.bell()
    except Exception:
        pass


def set_photo_icon(root) -> None:
    """Иконка окна и панели задач из PNG (общий путь для macOS и Linux)."""
    import tkinter as tk

    from ..paths import resource_path

    try:
        img = tk.PhotoImage(file=resource_path("assets/coffee.png"))
        root.iconphoto(True, img)
        root._tc_icon = img  # Tk держит картинку, только пока на неё есть ссылка
    except Exception:
        pass


class SingleInstancePOSIX:
    """Один экземпляр приложения: flock на файле-замке в папке настроек.

    Второй экземпляр не запускается, а просит первый показать окно (файл show.request).
    """

    def __init__(self):
        folder = settings_dir()
        self.lock_path = folder / "instance.lock"
        self.request_path = folder / "show.request"
        self._fd: int | None = None

    def acquire(self) -> bool:
        import fcntl

        try:
            self.lock_path.parent.mkdir(parents=True, exist_ok=True)
            fd = os.open(str(self.lock_path), os.O_RDWR | os.O_CREAT, 0o600)
        except OSError:
            return True  # некуда писать замок — не мешаем запуску
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(fd)
            return False
        self._fd = fd
        return True

    def notify_existing(self) -> None:
        try:
            self.request_path.write_text(str(time.time()), encoding="utf-8")
        except OSError:
            pass

    def poll(self, on_show) -> None:
        """Вызывается из Tk-таймера: если второй экземпляр просил окно — показать."""
        try:
            if self.request_path.exists():
                self.request_path.unlink()
                on_show()
        except OSError:
            pass

    def close(self) -> None:
        if self._fd is not None:
            try:
                os.close(self._fd)
            except OSError:
                pass
            self._fd = None
