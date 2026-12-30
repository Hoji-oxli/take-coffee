#!/usr/bin/env python3
"""Take Coffee — точка входа.

    python main.py              запустить приложение
    python main.py --minimized  стартовать свёрнутым (в трее / Dock / на панели задач)
    python main.py --selftest   самопроверка логики без интерфейса
    python main.py --version    показать версию
"""
from take_coffee.entry import main

if __name__ == "__main__":
    raise SystemExit(main())
