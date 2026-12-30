@echo off
rem Take Coffee launcher from source (needs Python 3.9+ with tkinter).
rem Ready-made builds: see Releases on GitHub. Rebuild locally: python scripts\build.py
cd /d "%~dp0"
where pythonw >nul 2>nul
if not errorlevel 1 (
  start "" pythonw main.py %*
  exit /b 0
)
where pyw >nul 2>nul
if not errorlevel 1 (
  start "" pyw -3 main.py %*
  exit /b 0
)
python main.py %*
