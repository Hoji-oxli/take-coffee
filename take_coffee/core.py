"""Логика без интерфейса: форматирование, разбор полей и цели (файл, папка, процесс, команда)."""
from __future__ import annotations

import os
import time
from datetime import datetime

from . import platforms
from .i18n import t

# ---------------------------------------------------------------- форматирование
def fmt_hms(sec: float, up: bool = True) -> str:
    value = max(0, int(sec + 0.999)) if up else max(0, int(sec))
    h, rem = divmod(value, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def fmt_size(n: float) -> str:
    value = float(n)
    dec = t("fmt.decimal")
    if value < 1024:
        return f"{int(value)} {t('unit.b')}"
    for key in ("unit.kb", "unit.mb", "unit.gb", "unit.tb"):
        value /= 1024.0
        if value < 1024 or key == "unit.tb":
            return f"{value:.1f}".replace(".", dec) + " " + t(key)
    return f"{value:.1f}".replace(".", dec) + " " + t("unit.tb")


def fmt_duration_words(seconds: float) -> str:
    mins = int(round(seconds / 60))
    h, m = divmod(mins, 60)
    if h and m:
        return t("fmt.dur.hm", h=h, m=m)
    if h:
        return t("fmt.dur.h", h=h)
    if m:
        return t("fmt.dur.m", m=m)
    return t("fmt.dur.s", s=max(1, int(round(seconds))))


def parse_date_fields(day: str, month: str, year: str, hour: str, minute: str, now: datetime | None = None) -> dict:
    now = now or datetime.now()
    try:
        target = datetime(int(str(year).strip()), int(str(month).strip()), int(str(day).strip()),
                          int(str(hour).strip()), int(str(minute).strip()), 0)
    except (ValueError, TypeError):
        raise ValueError(t("err.date_format"))
    if target <= now:
        raise ValueError(t("err.date_past"))
    stamp = target.timestamp()
    return {"deadline": stamp, "duration": stamp - now.timestamp(), "target": target}


def parse_timer_fields(hours: str, minutes: str) -> int:
    try:
        h = int(str(hours).strip() or "0")
        m = int(str(minutes).strip() or "0")
    except (ValueError, TypeError):
        raise ValueError(t("err.timer_format"))
    if h < 0 or m < 0:
        raise ValueError(t("err.timer_negative"))
    total = h * 3600 + m * 60
    if total <= 0:
        raise ValueError(t("err.timer_zero"))
    return total


# ---------------------------------------------------------------- цели
PARTIAL_EXTS = (".crdownload", ".part", ".partial", ".tmp", ".download", ".opdownload", ".td", ".bc!")


class Goal:
    def poll(self, now: float) -> tuple[bool, str]:
        raise NotImplementedError

    def cancel(self) -> None:
        pass


class FileGoal(Goal):
    """Ждём, пока файл появится и его размер перестанет меняться `quiet` секунд."""

    def __init__(self, path: str, quiet: float = 6.0):
        self.path = path
        self.quiet = quiet
        self.name = os.path.basename(path.rstrip("\\/")) or path
        self._size = -1
        self._changed = 0.0

    def poll(self, now: float) -> tuple[bool, str]:
        try:
            size = os.path.getsize(self.path)
        except OSError:
            self._size = -1
            self._changed = 0.0
            return False, t("goal.file.waiting", name=self.name)
        if size != self._size:
            self._size = size
            self._changed = now
        if now - self._changed >= self.quiet:
            return True, t("goal.file.ready", name=self.name, size=fmt_size(size))
        return False, t("goal.file.writing", name=self.name, size=fmt_size(size))


class FolderGoal(Goal):
    """Ждём завершения загрузок в папке: была активность и всё утихло на `quiet` секунд."""

    def __init__(self, folder: str, quiet: float = 8.0):
        self.folder = folder
        self.quiet = quiet
        self._snap = self._scan()
        self._activity = False
        self._last_change = 0.0
        self._touched = None

    def _scan(self) -> dict:
        snap = {}
        try:
            with os.scandir(self.folder) as it:
                for entry in it:
                    try:
                        if entry.is_file():
                            st = entry.stat()
                            snap[entry.name] = (st.st_size, st.st_mtime_ns)
                    except OSError:
                        pass
        except OSError:
            pass
        return snap

    @staticmethod
    def _is_partial(name: str) -> bool:
        return name.lower().endswith(PARTIAL_EXTS)

    def poll(self, now: float) -> tuple[bool, str]:
        snap = self._scan()
        if snap != self._snap:
            changed = [name for name, val in snap.items() if self._snap.get(name) != val]
            if changed:
                self._activity = True
                self._last_change = now
                finals = [n for n in changed if not self._is_partial(n)]
                pool = finals or changed
                if all(n in snap for n in pool):
                    self._touched = max(pool, key=lambda n: snap[n][1])
            self._snap = snap
        partials = [n for n in snap if self._is_partial(n)]
        if partials:
            name = max(partials, key=lambda n: snap[n][1])
            return False, t("goal.folder.downloading", name=name, size=fmt_size(snap[name][0]))
        if self._activity and now - self._last_change >= self.quiet:
            if self._touched and self._touched in snap:
                return True, t("goal.folder.done_named", name=self._touched, size=fmt_size(snap[self._touched][0]))
            return True, t("goal.folder.done")
        if self._activity:
            if self._touched and self._touched in snap:
                return False, t("goal.folder.changing_named", name=self._touched, size=fmt_size(snap[self._touched][0]))
            return False, t("goal.folder.changing")
        folder_name = os.path.basename(self.folder.rstrip("\\/")) or self.folder
        return False, t("goal.folder.waiting", name=folder_name)


class ProcessGoal(Goal):
    """Ждём, пока процесс был запущен и завершился (все его копии)."""

    def __init__(self, name: str, interval: float = 1.5):
        self.name = name
        self.lname = name.lower()
        self.interval = interval
        self._next = 0.0
        self._seen = False
        self._count = 0

    def poll(self, now: float) -> tuple[bool, str]:
        if now >= self._next:
            self._next = now + self.interval
            self._count = sum(1 for p in platforms.process_names() if p.lower() == self.lname)
        if self._count > 0:
            self._seen = True
            copies = t("goal.process.copies", count=self._count) if self._count > 1 else ""
            return False, t("goal.process.running", name=self.name, copies=copies)
        if self._seen:
            return True, t("goal.process.done", name=self.name)
        return False, t("goal.process.waiting", name=self.name)


class CommandGoal(Goal):
    """Запускаем команду без окна и ждём её завершения."""

    def __init__(self, cmdline: str):
        self.cmdline = cmdline
        self.proc = platforms.spawn_command(cmdline)
        self.started = time.time()

    def poll(self, now: float) -> tuple[bool, str]:
        code = self.proc.poll()
        elapsed = fmt_hms(now - self.started, up=False)
        if code is not None:
            if code == 0:
                return True, t("goal.command.done_ok", time=elapsed)
            return True, t("goal.command.done_fail", code=code, time=elapsed)
        short = self.cmdline if len(self.cmdline) <= 34 else self.cmdline[:33] + "…"
        return False, t("goal.command.running", cmd=short, time=elapsed)

    def cancel(self) -> None:
        platforms.kill_command(self.proc)
