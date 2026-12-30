"""Запуск приложения: аргументы командной строки, один экземпляр, трей, главное окно."""
from __future__ import annotations

import queue
import sys
import tkinter as tk

from . import APP_NAME, __version__, platforms
from .app import TakeCoffeeApp
from .selftest import run_selftest


def start_minimized(root: tk.Tk) -> None:
    """--minimized: в трее (Windows), в Dock (macOS) или свёрнутым окном (Linux)."""
    if platforms.CLOSE_HIDES:
        root.withdraw()
    else:
        try:
            root.iconify()
        except tk.TclError:
            pass


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            if stream is not None:
                stream.reconfigure(errors="replace")
        except Exception:
            pass
    args = list(sys.argv[1:] if argv is None else argv)
    if "--version" in args:
        print(f"{APP_NAME} {__version__}")
        return 0
    if "--selftest" in args:
        return run_selftest()

    platforms.setup_dpi()

    guard = platforms.SingleInstance()
    if not guard.acquire():
        guard.notify_existing()
        guard.close()
        return 0

    commands: queue.Queue = queue.Queue()
    tray = platforms.create_tray(commands)
    if tray is not None:
        tray.start()
        tray.ready.wait(2.0)

    root = tk.Tk()
    platforms.set_window_icon(root)
    app = TakeCoffeeApp(root, tray=tray, guard=guard)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.after(120, app._poll_events)
    root.after(100, app._tick)
    platforms.after_root_ready(root, app.show_window, app.quit)
    if "--minimized" in args:
        start_minimized(root)
    try:
        root.mainloop()
    finally:
        app._closed = True
        app._cleanup()
        guard.close()
    return 0
