#!/usr/bin/env python3
"""Собирает Take Coffee в один исполняемый файл для текущей ОС (PyInstaller).

    pip install -r requirements-dev.txt
    python scripts/build.py

Результат в dist/:
  Windows  TakeCoffee.exe
  macOS    TakeCoffee-macOS.zip (внутри Take Coffee.app)
  Linux    take-coffee-linux-x64.tar.gz (внутри take-coffee, .desktop и иконка)

Скрипт используется и в GitHub Actions (.github/workflows/build.yml).
"""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
BUILD = ROOT / "build"
APP_NAME = "Take Coffee"


def run(args: list[str], cwd: Path | None = None) -> None:
    print("+", " ".join(args), flush=True)
    subprocess.run(args, cwd=str(cwd or ROOT), check=True)


def pyinstaller(extra: list[str]) -> None:
    args = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--onefile", "--windowed",
        "--distpath", str(DIST),
        "--workpath", str(BUILD / "pyinstaller"),
        "--specpath", str(BUILD),
        "--add-data", f"{ROOT / 'assets'}{os.pathsep}assets",
        *extra,
        str(ROOT / "main.py"),
    ]
    run(args)


def build_windows() -> list[Path]:
    pyinstaller(["--name", "TakeCoffee", "--icon", str(ROOT / "assets" / "coffee.ico")])
    exe = DIST / "TakeCoffee.exe"
    if not exe.exists():
        raise SystemExit(f"не найден {exe}")
    return [exe]


def build_macos() -> list[Path]:
    icon = ROOT / "assets" / "coffee.icns"
    extra = ["--name", APP_NAME, "--osx-bundle-identifier", "ru.takecoffee.app"]
    if icon.exists():
        extra += ["--icon", str(icon)]
    pyinstaller(extra)
    app = DIST / f"{APP_NAME}.app"
    if not app.exists():
        raise SystemExit(f"не найден {app}")
    archive = DIST / "TakeCoffee-macOS.zip"
    if archive.exists():
        archive.unlink()
    run(["ditto", "-c", "-k", "--keepParent", str(app), str(archive)])
    return [archive]


def build_linux() -> list[Path]:
    pyinstaller(["--name", "take-coffee"])
    binary = DIST / "take-coffee"
    if not binary.exists():
        raise SystemExit(f"не найден {binary}")
    folder = DIST / f"take-coffee-linux-{platform.machine() or 'x64'}"
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    shutil.copy2(binary, folder / "take-coffee")
    shutil.copy2(ROOT / "assets" / "coffee.png", folder / "take-coffee.png")
    shutil.copy2(ROOT / "packaging" / "take-coffee.desktop", folder / "take-coffee.desktop")
    archive = DIST / f"{folder.name}.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(folder, arcname=folder.name)
    return [archive]


def main() -> int:
    # Консоль CI на Windows может быть в cp1252 — не даём печати кириллицы уронить сборку.
    for stream in (sys.stdout, sys.stderr):
        try:
            if stream is not None:
                stream.reconfigure(errors="replace")
        except Exception:
            pass
    if not (ROOT / "assets" / "coffee.ico").exists():
        raise SystemExit("нет assets/coffee.ico — сначала выполните: python scripts/make_icons.py")
    if sys.platform == "win32":
        artifacts = build_windows()
    elif sys.platform == "darwin":
        artifacts = build_macos()
    else:
        artifacts = build_linux()
    for path in artifacts:
        size = path.stat().st_size / (1024 * 1024)
        print(f"built: {path} ({size:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
