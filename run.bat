@echo off
REM Windows: double-click this file.
cd /d "%~dp0"

where py >nul 2>nul && (set PY=py -3) || (set PY=python)
%PY% --version >nul 2>nul || (
  echo Python 3 is not installed. Install it from https://www.python.org/downloads/ and check "Add python.exe to PATH".
  pause & exit /b 1
)

if not exist ".venv\" (
  echo First run: setting up Python packages ^(this takes a minute^)...
  %PY% -m venv .venv || (echo Could not create .venv & pause & exit /b 1)
)
.venv\Scripts\python.exe -m pip install --quiet --disable-pip-version-check -r requirements.txt || (echo Package install failed & pause & exit /b 1)

if not exist "config.ini" (
  copy config.example.ini config.ini >nul
  echo.
  echo Created config.ini. Enter your MySQL password in it, save, then run this again.
  start notepad config.ini
  pause & exit /b 0
)

.venv\Scripts\python.exe app.py
pause
