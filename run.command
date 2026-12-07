#!/bin/bash
# macOS: double-click this file (first time: right-click → Open) or run `bash run.command`.
cd "$(dirname "$0")" || exit 1

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 is not installed. Install it from https://www.python.org/downloads/ and try again."
  read -r -p "Press Enter to close..."; exit 1
fi

if [ ! -d ".venv" ]; then
  echo "First run: setting up Python packages (this takes a minute)..."
  python3 -m venv .venv || { read -r -p "Could not create .venv. Press Enter to close..."; exit 1; }
fi
./.venv/bin/python -m pip install --quiet --disable-pip-version-check -r requirements.txt || {
  read -r -p "Package install failed. Press Enter to close..."; exit 1; }

if [ ! -f "config.ini" ]; then
  cp config.example.ini config.ini
  echo
  echo "Created config.ini. Enter your MySQL password in it, save, then run this again."
  open -e config.ini 2>/dev/null
  read -r -p "Press Enter to close..."; exit 0
fi

./.venv/bin/python app.py
