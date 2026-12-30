"""Русский — основной язык (он же запасной, если в другом переводе нет ключа)."""
from __future__ import annotations

STRINGS = {
    # шапка и вкладки
    "app.subtitle": "не даёт экрану погаснуть",
    "badge.awake": "Бодрствует",
    "badge.sleeping": "Спит",
    "tab.date": "До даты",
    "tab.timer": "Таймер",
    "tab.goal": "Цель",
    "tab.forever": "Всегда",
    "goal_tab.file": "Файл / папка",
    "goal_tab.process": "Процесс",
    "goal_tab.command": "Команда",

    # панель «До даты»
    "date.heading": "РАЗБУДИТЬ ДО",
    "chip.plus1h": "+1 час",
    "chip.plus3h": "+3 часа",
    "chip.until2200": "До 22:00",
    "chip.until0700": "До 07:00",

    # панель «Таймер»
    "timer.heading": "ДЛИТЕЛЬНОСТЬ",
    "unit.hours_suffix": " ч",
    "unit.minutes_suffix": " мин",
    "chip.min15": "15 мин",
    "chip.min30": "30 мин",
    "chip.hour1": "1 час",
    "chip.hours2": "2 часа",
    "chip.hours4": "4 часа",

    # панель «Цель»
    "goal.heading": "ЧЕГО ЖДЁМ",
    "goal.pick_file": "Файл…",
    "goal.pick_folder": "Папка…",
    "goal.hint.file": "Файл: ждём, пока он появится и перестанет расти. Папка: ждём, пока в ней закончатся загрузки (.crdownload, .part и т. п.).",
    "goal.hint.process": "Экран не погаснет, пока процесс запущен; как только он завершится — можно спать. Например: {example}.",
    "goal.hint.command": "Команда выполняется скрыто, экран бодрствует до её завершения. Пример: {example}",

    # панель «Всегда»
    "forever.heading": "БЕСКОНЕЧНЫЙ РЕЖИМ",
    "forever.title": "Экран и система будут бодрствовать, пока вы сами не остановите режим.",

    # кнопки и диалоги
    "btn.wake": "Разбудить экран",
    "btn.stop": "Остановить",
    "dialog.pick_file": "Файл, который ждём",
    "dialog.pick_folder": "Папка с загрузками",
    "dialog.close_confirm": "Take Coffee удерживает экран. Закрыть окно и остановить режим?",

    # подсказки в строке сообщений
    "hint.date": "Быстрые кнопки подставят время — можно ввести своё.",
    "hint.timer": "Экран не погаснет, пока таймер не дойдёт до нуля.",

    # значки и меню трея / Dock
    "tray.tip.active": "Take Coffee — экран бодрствует",
    "tray.tip.idle": "Take Coffee — экран свободен",
    "tray.menu.open": "Открыть Take Coffee",
    "tray.menu.stop": "Остановить режим",
    "tray.menu.quit": "Выход",
    "msg.already_running": "{app} уже запущен — его значок чашки в трее.",

    # ошибки ввода
    "err.date_format": "Проверьте дату и время: например, 27.12.2026 22:00.",
    "err.date_past": "Это время уже прошло — выберите будущее.",
    "err.timer_format": "Проверьте часы и минуты: нужны целые числа.",
    "err.timer_negative": "Часы и минуты не могут быть отрицательными.",
    "err.timer_zero": "Укажите длительность больше нуля.",
    "err.path_empty": "Укажите файл или папку: нажмите «Файл…» или «Папка…».",
    "err.path_no_folder": "Папка не найдена. Проверьте путь.",
    "err.process_empty": "Укажите имя процесса, например {example}.",
    "err.command_empty": "Введите команду, например: {example}",
    "err.command_start": "Не удалось запустить команду. Проверьте название программы и путь.",

    # удержание экрана недоступно
    "msg.keep_unavailable": "Удержание экрана недоступно: {reason}. Экран может погаснуть.",
    "keep.unsupported": "система не поддерживает удержание экрана",
    "keep.macos.not_found": "не найден /usr/bin/caffeinate",
    "keep.macos.failed": "caffeinate не запустился: {error}",
    "keep.macos.exited": "caffeinate сразу завершился",
    "keep.linux.no_tools": "не найдены systemd-inhibit и D-Bus (gdbus/dbus-send)",

    # статус и кольцо прогресса
    "status.running.title": "Экран бодрствует",
    "status.running.timer": "Таймер · до {time}",
    "status.running.date": "До {date}",
    "status.running.forever": "Бесконечный режим — пока вы не остановите.",
    "status.idle.title": "Экран может погаснуть",
    "status.idle.detail": "Выберите, как долго экран должен бодрствовать, и нажмите «Разбудить экран».",
    "status.stopped.title": "Остановлено",
    "status.stopped.detail": "Экран снова может погаснуть по таймеру {os}.",
    "status.expired.title": "Время вышло",
    "status.expired.timer": "Таймер на {duration} завершён — экран снова может погаснуть.",
    "status.expired.date": "Наступило {date} — экран снова может погаснуть.",
    "status.goal.title": "Цель достигнута",
    "status.goal.detail": "{detail} Экран снова может погаснуть.",
    "status.goal_failed.title": "Цель не выполнена",
    "status.goal_failed.detail": "Ошибка отслеживания: {error}. Экран снова может погаснуть.",
    "ring.left": "осталось",
    "ring.unlimited": "без ограничений",
    "ring.running": "выполняется",
    "ring.time_up": "время вышло",
    "ring.done": "готово",
    "ring.error": "ошибка",

    # всплывающие карточки при скрытии окна
    "toast.hidden.title.win": "Take Coffee остался в трее",
    "toast.hidden.detail.win": "Нажмите на значок чашки в трее, чтобы открыть окно или выйти.",
    "toast.hidden.title.macos": "Take Coffee остался в Dock",
    "toast.hidden.detail.macos": "Нажмите на значок Take Coffee в Dock, чтобы открыть окно или выйти.",
    "toast.hidden_running.title": "Take Coffee работает в фоне",
    "toast.hidden_running.until": " — до {time}",
    "toast.hidden_running.win": "Окно скрыто, но экран по-прежнему бодрствует{until}. Нажмите на значок в трее, чтобы открыть.",
    "toast.hidden_running.macos": "Окно скрыто, но экран по-прежнему бодрствует{until}. Нажмите на значок в Dock, чтобы открыть.",

    # подсказки под кнопкой и в панели «Всегда» (зависят от ОС)
    "hint.win.hide": "Закройте окно — Take Coffee останется в трее и продолжит работу",
    "hint.win.stop": "Нажмите «Остановить» в окне или в меню значка Take Coffee в трее.",
    "hint.win.process_example": "chrome.exe, steam.exe",
    "hint.win.process_input": "chrome.exe",
    "hint.win.command_example": "ping -n 3600 127.0.0.1",
    "hint.macos.hide": "Закройте окно — Take Coffee останется в Dock и продолжит работу",
    "hint.macos.stop": "Нажмите «Остановить» в окне — окно можно закрыть, приложение останется в Dock.",
    "hint.macos.process_example": "Google Chrome, firefox",
    "hint.macos.process_input": "firefox",
    "hint.macos.command_example": "sleep 3600",
    "hint.linux.hide": "Закройте окно — Take Coffee остановится и выйдет",
    "hint.linux.stop": "Нажмите «Остановить» в окне. Пока окно открыто, экран бодрствует.",
    "hint.linux.process_example": "firefox, chrome",
    "hint.linux.process_input": "firefox",
    "hint.linux.command_example": "sleep 3600",

    # цели: файл, папка, процесс, команда
    "goal.file.waiting": "Ждём появление файла: {name}",
    "goal.file.ready": "Файл {name} готов — {size}.",
    "goal.file.writing": "Файл {name}: {size} · ждём, пока допишется…",
    "goal.folder.downloading": "Загрузка: {name} — {size}",
    "goal.folder.done_named": "Загрузки завершены: {name} — {size}.",
    "goal.folder.done": "Загрузки в папке завершены.",
    "goal.folder.changing_named": "Файлы меняются: {name} — {size} · проверяем завершение…",
    "goal.folder.changing": "Файлы меняются · проверяем завершение…",
    "goal.folder.waiting": "Ждём начало загрузки в папке «{name}»…",
    "goal.process.running": "Процесс {name} работает{copies} · ждём завершения…",
    "goal.process.copies": " (копий: {count})",
    "goal.process.done": "Процесс {name} завершён.",
    "goal.process.waiting": "Ждём запуск процесса {name}…",
    "goal.command.done_ok": "Команда завершена успешно ({time}).",
    "goal.command.done_fail": "Команда завершена с кодом {code} ({time}).",
    "goal.command.running": "Выполняется: {cmd} ({time})",

    # единицы измерения
    "fmt.decimal": ",",
    "unit.b": "Б",
    "unit.kb": "КБ",
    "unit.mb": "МБ",
    "unit.gb": "ГБ",
    "unit.tb": "ТБ",
    "fmt.dur.hm": "{h} ч {m} мин",
    "fmt.dur.h": "{h} ч",
    "fmt.dur.m": "{m} мин",
    "fmt.dur.s": "{s} сек",
}
