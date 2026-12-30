# Take Coffee ☕

Лёгкая кроссплатформенная утилита (**Windows**, **macOS**, **Linux**): **не даёт экрану и системе заснуть**, пока идёт таймер, не наступило выбранное время, не выполнена цель или пока вы сами не остановите режим. Не даёт компьютеру уйти в сон во время загрузок, рендера, установки, долгой команды или созвона.

Только стандартная библиотека Python (Tkinter) — никаких pip-пакетов для запуска. Тёмный интерфейс «кофе», кольцо прогресса, всплывающие уведомления, сохранение последних настроек. Интерфейс переключается между **7 языками** (русский, английский, немецкий, испанский, французский, португальский, узбекский).

| Спит | Таймер идёт |
|---|---|
| ![Таймер: ожидание](docs/screenshots/timer-idle.png) | ![Таймер: идёт отсчёт](docs/screenshots/timer-running.png) |
| **Цель: загрузки в папке** | **Цель: процесс** |
| ![Цель: загрузка](docs/screenshots/goal-downloads.png) | ![Цель: процесс](docs/screenshots/goal-process.png) |
| **Всегда — пока не остановишь** | **English UI** |
| ![Бесконечный режим](docs/screenshots/forever.png) | ![Английский интерфейс](docs/screenshots/english-goal.png) |

*Скриншоты — настоящие, сняты с Windows-версии.*

## Возможности

| Вкладка | Что делает |
|---|---|
| **До даты** | Экран бодрствует до выбранных даты и времени. Спинбоксы + быстрые кнопки «+1 час», «+3 часа», «До 22:00», «До 07:00». Прошедшее время не принимается. |
| **Таймер** | Бодрствует заданное число часов и минут. Пресеты: 15 мин, 30 мин, 1 час, 2 часа, 4 часа. |
| **Цель** | Бодрствует, пока не завершится выбранная цель (см. ниже). |
| **Всегда** | Бодрствует, пока не нажать «Остановить». |

**Цели:**

- **Файл / папка** (кнопки «Файл…» и «Папка…» или ручной ввод пути):
  - *файл* — ждём, пока он появится и его размер не будет меняться 6 секунд (большая загрузка с известным итоговым файлом или любой «пишущийся» файл);
  - *папка* — ждём завершения загрузок: пока в папке есть `.crdownload`, `.part`, `.partial`, `.tmp`, `.download`, `.opdownload`, `.td`, `.bc!` — режим работает; когда файлы перестали меняться и появляться на 8 секунд — цель достигнута. Обычно достаточно выбрать папку `Downloads` и начать скачивание в браузере.
- **Процесс** — выберите процесс из списка или впишите имя (`chrome.exe`, `steam.exe` в Windows; `firefox`, `Google Chrome` в macOS/Linux). Экран бодрствует, пока процесс запущен; когда все его копии завершились — режим останавливается. Если процесса ещё нет, приложение ждёт его запуска.
- **Команда** — любая программа запускается без окна, экран бодрствует до её завершения. Примеры: `ping -n 3600 127.0.0.1` (Windows), `sleep 3600` (macOS/Linux), `"C:\path\app.exe" --arg`. Для команд оболочки в Windows пишите `cmd /c ...`. Ненулевой код выхода тоже считается завершением (показывается в статусе).

После достижения цели, истечения таймера/даты или нажатия «Остановить» удержание снимается: система снова может выключить экран и уснуть по своим настройкам (приложение не выключает экран принудительно). Об окончании сообщают всплывающая карточка и звук.

## Язык интерфейса

- Кнопка с названием языка — в правом верхнем углу окна. Клик открывает список: **Русский, English, Deutsch, Español, Français, Português, O'zbekcha**.
- Язык меняется **сразу, без перезапуска**: перерисовываются все вкладки, подсказки, статусы, ошибки, кнопки, тосты, меню трея и подсказка значка в трее. Введённые значения (время, путь, команда) и текущий режим сохраняются.
- Выбранный язык запоминается в `settings.json` (ключ `language`) и используется при следующем запуске.
- При первом запуске язык выбирается по языку системы (Windows — язык интерфейса Windows; macOS — переменные `LC_ALL`, `LC_MESSAGES`, `LANG`, `LANGUAGE`, а если их нет — системный список `AppleLanguages`; Linux — те же переменные). Если язык системы не поддерживается — включается английский.
- Переменная окружения `TAKE_COFFEE_LANG` (`ru`, `en`, `de`, `es`, `fr`, `pt`, `uz`) задаёт язык принудительно — удобно для тестов и скриншотов.
- Даты и время в полях ввода остаются в привычном для русскоязычных виде (`ДД.ММ.ГГГГ ЧЧ:ММ`); подсказка-пример в тексте ошибки на каждом языке своя.

## Как запустить

### Готовые сборки

Лежат в разделе **Releases** этого репозитория (см. «Публикация на GitHub» ниже — сборки делает GitHub Actions):

- **Windows** — `TakeCoffee.exe`, один файл, ничего устанавливать не нужно, консоль не открывается.
- **macOS** — `TakeCoffee-macOS.zip`: распаковать, перетащить `Take Coffee.app` в «Программы». Сборка не подписана Apple, поэтому при первом запуске: правый клик по приложению → **«Открыть»** → «Открыть». (Или в терминале: `xattr -dr com.apple.quarantine "Take Coffee.app"`.)
- **Linux** — `take-coffee-linux-x86_64.tar.gz`: распаковать и запустить `./take-coffee` (нужны системные библиотеки Tk и X11 — в обычном десктопном дистрибутиве они уже есть). Чтобы добавить в меню приложений: скопировать `take-coffee` в `~/.local/bin/`, `take-coffee.png` — в `~/.local/share/icons/`, `take-coffee.desktop` — в `~/.local/share/applications/`.

### Из исходников

Нужен Python **3.9+** с Tkinter (проверено на Python 3.15 в Windows):

```bash
python main.py              # запустить приложение
python main.py --minimized  # стартовать свёрнутым: трей (Windows), Dock (macOS), панель задач (Linux)
python main.py --selftest   # самопроверка логики без интерфейса (включая переводы)
python main.py --version    # версия
python -m take_coffee       # то же самое через пакет
python scripts/smoke_gui.py # короткий GUI-smoke: окно, вкладки, таймер, смена языка
```

В Windows из исходников можно запускать без консоли двойным кликом по **`TakeCoffee.bat`** (ищет `pythonw` / `pyw`, иначе запускает `python`).

## Поведение на разных ОС

| | Windows | macOS | Linux |
|---|---|---|---|
| **Удержание экрана** | `PowerCreateRequest` (экран + система) и `SetThreadExecutionState`, обновляется каждые 30 с | `/usr/bin/caffeinate -d -i -s -w <pid>` — живёт, пока жив процесс приложения | D-Bus `org.gnome.SessionManager.Inhibit` (GNOME, флаги 12 = не засыпать + не гаснуть), D-Bus `org.freedesktop.ScreenSaver.Inhibit` (KDE, XFCE, Cinnamon, MATE), `systemd-inhibit --what=idle:sleep` — включается всё, что доступно |
| **Трей** | нативный значок в трее (`Shell_NotifyIconW`) с меню «Открыть / Остановить режим / Выход»; значок меняет цвет (янтарный — бодрствует, серый — спит) | трея нет: окно прячется, приложение остаётся в Dock; клик по значку в Dock возвращает окно | трея нет |
| **Крестик окна** | прячет окно в трей, режим продолжает работать | прячет окно, приложение остаётся в Dock | закрывает приложение; если режим активен — сначала спрашивает подтверждение |
| **Второй экземпляр** | mutex + сообщение окну первого экземпляра | flock на файле + файл-запрос «показать окно» | так же, как в macOS |
| **Список процессов** | `CreateToolhelp32Snapshot` | `ps -A -o comm=` | `/proc/<pid>/comm` и `/proc/<pid>/cmdline`, запасной вариант — `ps` |
| **Звук завершения** | системный `SystemAsterisk` (`winsound`) | `afplay Glass.aiff` | `paplay` / `pw-play` / `canberra-gtk-play`, иначе системный звонок Tk |
| **Тёмный заголовок** | DWM (Windows 10 2004+ и Windows 11) | системный | системный |
| **Настройки** | `%APPDATA%\TakeCoffee\settings.json` | `~/Library/Application Support/TakeCoffee/settings.json` | `$XDG_CONFIG_HOME/TakeCoffee/settings.json` (обычно `~/.config/...`) |

Переменная окружения `TAKE_COFFEE_CONFIG_DIR` подменяет папку настроек (используется в тестах).

## Статус платформ (честно)

| | Windows | macOS | Linux |
|---|---|---|---|
| Самотест логики (`--selftest`) | ✅ проверен вручную | ✅/⚙️ запускается в GitHub Actions | ✅/⚙️ запускается в GitHub Actions |
| GUI-smoke (`scripts/smoke_gui.py`) | ✅ запускается вручную | ❌ не запускается | ⚙️ запускается в GitHub Actions под Xvfb |
| Сборка в GitHub Actions | ✅ настроена | ✅ настроена | ✅ настроена |
| Сборка проверена локально | ✅ `TakeCoffee.exe` собран и протестирован | ❌ | ❌ |
| Запуск вживую (окно, трей, удержание экрана) | ✅ проверено: все режимы, все цели, 7 языков, трей, тосты, один экземпляр, настройки, `--minimized`, тёмный заголовок | ❌ **не проверялось вживую** | ⚙️ окно под Xvfb в CI; на реальном рабочем столе — ❌ не проверялось |

- **Windows** — основная платформа, проверена вручную: самотест, GUI-тесты всех режимов и целей, переключение всех 7 языков (тексты помещаются в кнопки и карточки), собранный `TakeCoffee.exe` (окно, трей, второй экземпляр, скрытие в трей, `--minimized`, тёмный заголовок).
- **macOS** — код написан и собирается в CI; общие части (форматирование, цели, `caffeinate`, `ps`, один экземпляр) проверяются самотестом. Но **вживую на Mac приложение не запускалось**: удержание экрана, Dock и звук не проверены на реальной системе.
- **Linux** — код написан и собирается в CI; в GitHub Actions под Xvfb запускается короткий GUI-smoke (окно создаётся, вкладки переключаются, таймер стартует и останавливается, язык меняется). Удержание экрана через D-Bus/`systemd-inhibit` на реальном рабочем столе (GNOME/KDE) **не проверялось** — в CI этих сервисов нет, и приложение там честно показывает предупреждение.
- После пуша загляните во вкладку **Actions**: зелёный статус задания `Build` означает, что самотест, GUI-smoke (Linux) и сборка под вашу ОС прошли; если что-то не так — там будет видно, что именно.

## Ограничения и что не сделано

- **Автозапуск не встроен.** Windows: ярлык на `TakeCoffee.exe` в `Win+R` → `shell:startup`, в свойствах ярлыка добавить `--minimized`. macOS: «Системные настройки → Основные → Элементы входа». Linux: `.desktop`-файл в `~/.config/autostart/`.
- **Экран не выключается принудительно** после завершения режима — только снимается удержание.
- **Папка — это эвристика** по активности файлов: если во время «ожидания загрузки» в ту же папку пишет посторонняя программа, финиш может сдвинуться. Для точного ожидания выбирайте конкретный файл.
- **Политики питания ОС сильнее:** при закрытии крышки ноутбука, критическом заряде батареи или принудительном сне система может уснуть, несмотря на удержание. На macOS `caffeinate -s` не действует от батареи, а закрытая крышка усыпляет Mac.
- **macOS:** сборка не подписана и не нотаризована (Gatekeeper попросит «Открыть» через правый клик); иконки в строке меню нет (для неё нужен PyObjC/rumps — сознательно без внешних зависимостей); CI собирает под архитектуру раннера GitHub (`macos-latest` — Apple Silicon), для Intel-мака соберите локально: `python scripts/build.py`.
- **Linux:** нет трея, закрытие окна завершает работу приложения; удержание экрана работает, только если в системе есть `systemd-inhibit` или D-Bus-инструменты (`gdbus` / `dbus-send`) и поддержка ScreenSaver/SessionManager в рабочем окружении. Если ничего не сработало, приложение честно пишет в окне: «Удержание экрана недоступно: … Экран может погаснуть». Сборка в CI — x86_64 на Ubuntu 22.04 (glibc 2.35+); для ARM или старых дистрибутивов соберите локально.
- **Уведомления** — собственные всплывающие карточки Tkinter в правом нижнем углу, а не системный центр уведомлений.
- **Проверка вживую на macOS и на реальном Linux-десктопе не проводилась** (см. «Статус платформ»); Linux проверен только в CI под Xvfb (окно и логика интерфейса), без реального D-Bus/`systemd-inhibit`.
- **Переводы** — семь языков; в каждом языке одинаковый набор строк (это проверяет самотест). Русский и английский вычитаны, немецкий/испанский/французский/португальский/узбекский — рабочие переводы, возможны неуклюжие формулировки (узбекский — латиницей). Формат даты в полях ввода везде `ДД.ММ.ГГГГ ЧЧ:ММ`.

## Структура репозитория

```text
.
├── main.py                      # точка входа: python main.py
├── TakeCoffee.bat               # запуск из исходников без консоли (Windows)
├── take_coffee/
│   ├── __init__.py              # имя и версия приложения
│   ├── entry.py                 # аргументы, один экземпляр, трей, главное окно
│   ├── app.py                   # окно: вкладки, кольцо, статус, тосты, выбор языка, настройки
│   ├── core.py                  # форматирование, разбор полей, цели (тексты через i18n)
│   ├── i18n.py                  # выбор языка, определение языка системы, t(key, **kwargs)
│   ├── locales/                 # словари переводов: ru, en, de, es, fr, pt, uz
│   ├── widgets.py               # RoundButton, скруглённые фигуры и градиенты
│   ├── theme.py                 # палитра и шрифты
│   ├── settings.py              # чтение/запись settings.json (включая language)
│   ├── paths.py                 # пути к ресурсам и папке настроек
│   ├── selftest.py              # python main.py --selftest
│   └── platforms/
│       ├── __init__.py          # выбор реализации под текущую ОС
│       ├── base.py              # общее для macOS/Linux: ps, kill, один экземпляр
│       ├── win.py               # Windows: KeepAwake, трей, процессы, DWM, звук
│       ├── macos.py             # macOS: caffeinate, Dock, afplay
│       └── linux.py             # Linux: D-Bus / systemd-inhibit, /proc, звук
├── assets/                      # иконки: coffee.ico, coffee_idle.ico, coffee.icns, png
├── scripts/
│   ├── build.py                 # сборка в dist/ через PyInstaller (все ОС)
│   ├── smoke_gui.py             # короткий GUI-smoke (окно, вкладки, таймер, язык)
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

Иконки пересоздаются командой `python scripts/make_icons.py` (обычно не нужно — готовые лежат в `assets/`).

## English (short)

**Take Coffee** keeps your screen and computer awake while a timer, a date, a goal (file / folder of downloads / process / command) or "forever" mode is active. Pure Python standard library (Tkinter); dark coffee theme; tray icon on Windows, Dock behaviour on macOS. The interface is available in **7 languages** — Русский, English, Deutsch, Español, Français, Português, O'zbekcha.

- **Language:** click the language button in the top-right corner of the window to switch instantly (no restart, your current inputs stay). On first launch the app picks your system language, falling back to English; the choice is saved in `settings.json` (`language`). Force a language with `TAKE_COFFEE_LANG=en` (or `ru`, `de`, `es`, `fr`, `pt`, `uz`).
- **Run from source:** `python main.py` (Python 3.9+ with Tkinter). `python scripts/smoke_gui.py` runs a short GUI smoke test.
- **Download builds:** see Releases — `TakeCoffee.exe` (Windows), `TakeCoffee-macOS.zip` (macOS, unsigned: right-click → Open the first time), `take-coffee-linux-x86_64.tar.gz` (Linux, run `./take-coffee`).
- **Build locally:** `pip install -r requirements-dev.txt && python scripts/build.py`.
- **Platform status, honestly:** Windows is tested end-to-end (selftest, GUI, all 7 languages, built exe). macOS and Linux code is written, builds and passes the selftest in GitHub Actions; Linux also runs a GUI smoke test under Xvfb in CI, but neither has been **run live on a real desktop** by the author. macOS live behaviour (caffeinate, Dock, sound) and Linux screen-hold via real GNOME/KDE D-Bus or `systemd-inhibit` remain unverified. On Linux the screen is kept awake via GNOME/KDE/XFCE D-Bus inhibitors and `systemd-inhibit`; closing the window quits the app (no tray).
- **Not implemented:** autostart, forced screen-off, macOS menu-bar icon, signed/notarized macOS builds, Linux ARM builds.

MIT License.
