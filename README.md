# Take Coffee ☕

**Take Coffee** не даёт экрану и системе заснуть, пока идёт таймер, не наступила выбранная дата, не выполнена цель или пока вы сами не остановите режим. Пригодится для загрузок, рендера, установки, долгой команды или созвона.

![Платформы](https://img.shields.io/badge/platforms-Windows%20%7C%20macOS%20%7C%20Linux-F0A85A?style=flat-square)
![Python](https://img.shields.io/badge/python-3.9%2B-3776AB?style=flat-square)
![Лицензия](https://img.shields.io/badge/license-MIT-8FD19A?style=flat-square)
![Языки](https://img.shields.io/badge/languages-7-EE8B72?style=flat-square)

Только стандартная библиотека Python (Tkinter) — для запуска ничего доустанавливать не нужно.

| Спит | Таймер идёт |
|---|---|
| ![Таймер: ожидание](docs/screenshots/timer-idle.png) | ![Таймер: идёт отсчёт](docs/screenshots/timer-running.png) |
| **Цель: загрузки в папке** | **Цель: процесс** |
| ![Цель: загрузка](docs/screenshots/goal-downloads.png) | ![Цель: процесс](docs/screenshots/goal-process.png) |
| **Всегда — пока не остановишь** | **English UI** |
| ![Бесконечный режим](docs/screenshots/forever.png) | ![Английский интерфейс](docs/screenshots/english-goal.png) |

*Скриншоты — настоящие, сняты с Windows-версии.*

## Что умеет

- **До даты** — экран бодрствует до выбранных даты и времени. Быстрые кнопки: «+1 час», «+3 часа», «До 22:00», «До 07:00». Прошедшее время не принимается.
- **Таймер** — заданное число часов и минут; пресеты от 15 минут до 4 часов.
- **Цель** — экран бодрствует, пока цель не выполнена:
  - **Файл / папка** — файл появился и 6 секунд не растёт, либо в папке 8 секунд не меняются загрузки (`.crdownload`, `.part`, `.tmp` и т. п.);
  - **Процесс** — выберите из списка или впишите имя (`chrome.exe`, `steam.exe`; `firefox`, `Google Chrome` на macOS/Linux); ждём и запуск, и завершение всех копий;
  - **Команда** — программа запускается без окна, удержание идёт до её завершения (`ping -n 3600 127.0.0.1`, `sleep 3600`).
- **Всегда** — бодрствует, пока не нажать «Остановить».
- **Трей и уведомления** — на Windows окно прячется в трей при закрытии, значок меняет цвет; об окончании сообщают всплывающая карточка и звук. После завершения режима удержание снимается, и система снова может уснуть по своим настройкам.

## Языки

**Русский · English · Deutsch · Español · Français · Português · O'zbekcha**

- Кнопка языка — в правом верхнем углу окна. Язык меняется сразу, без перезапуска; введённые значения и текущий режим сохраняются.
- При первом запуске язык берётся из системы (язык интерфейса Windows; `LC_ALL`/`LANG`/`LANGUAGE`, а на macOS ещё `AppleLanguages`), иначе включается английский.
- Выбор запоминается в `settings.json` (`language`). Принудительно: `TAKE_COFFEE_LANG=ru` (или `en`, `de`, `es`, `fr`, `pt`, `uz`).
- Переведено всё: вкладки, подсказки, ошибки, статусы, тосты, меню трея и подсказки для каждой ОС.

## Запуск

### Готовые сборки

Лежат в **Releases** этого репозитория:

- **Windows** — `TakeCoffee.exe`: один файл, ничего устанавливать не нужно, консоль не открывается.
- **macOS** — `TakeCoffee-macOS.zip`: распаковать и перетащить `Take Coffee.app` в «Программы». Сборка не подписана: при первом запуске правый клик по приложению → **«Открыть»** → «Открыть».
- **Linux** — `take-coffee-linux-x86_64.tar.gz`: распаковать и запустить `./take-coffee` (нужны системные Tk и X11 — в обычном десктопе они уже есть).

### Из исходников

Нужен Python **3.9+** с Tkinter (проверено на Python 3.15 в Windows; в CI — 3.12 и системный python3).

```bash
python main.py              # запустить приложение
python main.py --minimized  # стартовать свёрнутым: трей / Dock / панель задач
python main.py --selftest   # самопроверка логики без интерфейса
python scripts/smoke_gui.py # короткий GUI-smoke: окно, вкладки, таймер, язык
python -m take_coffee       # то же самое через пакет
```

В Windows из исходников удобно запускать двойным кликом по **`TakeCoffee.bat`** — он стартует через `pythonw` без консоли. Своя иконка чашки — в панели задач, трее и Dock (у собранного `.app`).

## Поведение на разных ОС

| | Windows | macOS | Linux |
|---|---|---|---|
| **Удержание экрана** | `PowerCreateRequest` + `SetThreadExecutionState`, обновление каждые 30 с | `caffeinate -d -i -s -w <pid>` | D-Bus `org.gnome.SessionManager.Inhibit`, `org.freedesktop.ScreenSaver.Inhibit` (KDE, XFCE, Cinnamon, MATE), `systemd-inhibit` — всё, что доступно |
| **Трей и закрытие окна** | нативный трей; крестик прячет окно, режим продолжает работать | трея нет; крестик прячет окно, приложение остаётся в Dock | трея нет; крестик завершает приложение (при активном режиме — с подтверждением) |
| **Второй экземпляр** | mutex + сообщение окну первого | flock + файл-запрос «показать окно» | как в macOS |
| **Процессы** | `CreateToolhelp32Snapshot` | `ps` | `/proc` + запасной `ps` |
| **Звук** | `winsound` (`SystemAsterisk`) | `afplay Glass.aiff` | `paplay` / `pw-play` / `canberra-gtk-play`, иначе звонок Tk |
| **Настройки** | `%APPDATA%\TakeCoffee\settings.json` | `~/Library/Application Support/TakeCoffee/settings.json` | `$XDG_CONFIG_HOME/TakeCoffee/settings.json` |

Переменная `TAKE_COFFEE_CONFIG_DIR` подменяет папку настроек (используется в тестах).

## Статус платформ (честно)

| | Windows | macOS | Linux |
|---|---|---|---|
| Самотест (`--selftest`) | ✅ вручную и в CI | ✅ в CI | ✅ в CI |
| GUI-smoke (`scripts/smoke_gui.py`) | ✅ вручную | ❌ | ✅ в CI под Xvfb |
| Сборка | ✅ вручную и в CI | ✅ в CI | ✅ в CI |
| Живой запуск | ✅ все режимы, цели, 7 языков, трей, тосты, настройки, иконка | ❌ не проверялось вживую | ⚙️ окно под Xvfb в CI; на реальном десктопе — ❌ |

- **Windows** проверена вручную полностью: самотест, GUI-тесты, переключение всех 7 языков, собранный `TakeCoffee.exe`, иконка в панели задач при запуске из исходников.
- **macOS** и **Linux** проходят в GitHub Actions самотест и сборку (на Linux ещё и GUI-smoke под Xvfb); готовые файлы лежат в Releases. Но **вживую на Mac и на реальном Linux-десктопе приложение не запускалось**: `caffeinate`, Dock, звук и удержание через реальный D-Bus/`systemd-inhibit` не проверены. Свежий статус — во вкладке **Actions**.

## Ограничения

- Автозапуск не встроен (Windows — ярлык с `--minimized` в `shell:startup`; macOS — «Элементы входа»; Linux — `.desktop` в `~/.config/autostart/`).
- Экран не выключается принудительно — после завершения режима просто снимается удержание.
- Папка — эвристика по активности файлов: посторонняя запись в ту же папку может сдвинуть финиш. Для точности выбирайте конкретный файл.
- Политики питания ОС сильнее: закрытая крышка ноутбука или критический заряд батареи усыпят компьютер. На macOS `caffeinate -s` не действует от батареи.
- macOS-сборка не подписана и не нотаризована; пункта в строке меню нет (нужен PyObjC — сознательно без зависимостей); CI собирает под Apple Silicon, для Intel — `python scripts/build.py` локально.
- Linux-сборка в CI — x86_64 (glibc 2.35+); удержание работает, только если есть `systemd-inhibit` или D-Bus-инструменты (`gdbus` / `dbus-send`) и поддержка в окружении. Если ничего не сработало, приложение честно пишет: «Удержание экрана недоступно: …».
- Уведомления — собственные карточки Tkinter, а не системный центр уведомлений.
- Переводы: русский и английский вычитаны; немецкий, испанский, французский, португальский и узбекский (латиница) — рабочие, возможны неуклюжие формулировки. Формат даты в полях ввода везде `ДД.ММ.ГГГГ ЧЧ:ММ`.

## Структура репозитория

```text
.
├── main.py                      # точка входа: python main.py
├── TakeCoffee.bat               # запуск из исходников без консоли (Windows)
├── take_coffee/
│   ├── __init__.py              # имя и версия
│   ├── entry.py                 # аргументы, один экземпляр, трей, окно
│   ├── app.py                   # окно: вкладки, кольцо, статус, тосты, язык
│   ├── core.py                  # форматирование, разбор полей, цели
│   ├── i18n.py                  # выбор и автоопределение языка, t(key, **kwargs)
│   ├── locales/                 # переводы: ru, en, de, es, fr, pt, uz
│   ├── widgets.py               # RoundButton, EntryBox, Stepper, AARing: сглаженные формы и кольцо
│   ├── theme.py                 # палитра и шрифты
│   ├── settings.py              # settings.json (включая language)
│   ├── paths.py                 # пути к ресурсам и настройкам
│   ├── selftest.py              # python main.py --selftest
│   └── platforms/               # __init__, base, win, macos, linux
├── assets/                      # иконки: ico, icns, png
├── scripts/
│   ├── build.py                 # сборка в dist/ (PyInstaller, все ОС)
│   ├── smoke_gui.py             # короткий GUI-smoke
│   └── make_icons.py            # пересоздать иконки (Pillow)
├── packaging/take-coffee.desktop
├── docs/screenshots/
├── .github/workflows/build.yml  # самотест (3 ОС) + GUI-smoke (Linux) + сборка + релизы
├── requirements-dev.txt         # pyinstaller, pillow (только для сборки)
├── LICENSE                      # MIT
└── README.md
```

## Сборка из исходников

```bash
python -m pip install -r requirements-dev.txt
python scripts/build.py
```

- Windows → `dist/TakeCoffee.exe`
- macOS → `dist/TakeCoffee.app` и `dist/TakeCoffee-macOS.zip`
- Linux → `dist/take-coffee-linux-x86_64.tar.gz` (бинарник, `.desktop`, иконка)

Иконки пересоздаются командой `python scripts/make_icons.py` (готовые уже лежат в `assets/`).

## English (short)

**Take Coffee** keeps your screen and computer awake while a timer, a date, a goal (file / downloads folder / process / command) or "forever" mode is active. Pure standard-library Python (Tkinter); dark coffee theme; tray icon on Windows, Dock behaviour on macOS; **7 interface languages** — Русский, English, Deutsch, Español, Français, Português, O'zbekcha.

- **Language:** click the language button in the top-right corner to switch instantly (inputs and mode stay). First launch picks the system language, falling back to English; the choice is saved in `settings.json`. Override with `TAKE_COFFEE_LANG=en` (or `ru`, `de`, `es`, `fr`, `pt`, `uz`).
- **Run from source:** `python main.py` (Python 3.9+ with Tkinter); `python scripts/smoke_gui.py` runs a short GUI smoke test.
- **Builds:** see Releases — `TakeCoffee.exe` (Windows), `TakeCoffee-macOS.zip` (unsigned: right-click → Open the first time), `take-coffee-linux-x86_64.tar.gz` (run `./take-coffee`). Local build: `pip install -r requirements-dev.txt && python scripts/build.py`.
- **Status, honestly:** Windows is tested end-to-end (selftest, GUI, 7 languages, built exe, taskbar/tray icon). macOS and Linux pass the selftest and build in GitHub Actions (Linux also runs a GUI smoke test under Xvfb; ready builds are in Releases) — see the Actions tab for the latest status — but neither has been run live on a real desktop. On Linux the screen is kept awake via GNOME/KDE/XFCE D-Bus inhibitors and `systemd-inhibit`; closing the window quits the app (no tray).
- **Not implemented:** autostart, forced screen-off, macOS menu-bar icon, signed/notarized macOS builds, Linux ARM builds.

MIT License.
