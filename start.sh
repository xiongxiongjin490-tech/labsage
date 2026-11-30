#!/usr/bin/env bash
# LabSage one-click launcher for macOS / Linux.
# Creates the virtual environment, installs dependencies on first run,
# starts the Flask app and opens the browser.
set -e
cd "$(dirname "$0")"

PYTHON="${PYTHON:-python3}"

if [ ! -d ".venv" ]; then
  echo "[LabSage] Creating virtual environment (.venv)..."
  "$PYTHON" -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate

if ! python -c "import flask, pandas, numpy, scipy, matplotlib, requests, openpyxl" 2>/dev/null; then
  echo "[LabSage] Installing dependencies (first run only)..."
  pip install -r requirements.txt
fi

echo "[LabSage] Starting server at http://127.0.0.1:5000 ..."
( sleep 4; (command -v xdg-open >/dev/null && xdg-open http://127.0.0.1:5000) \
  || (command -v open >/dev/null && open http://127.0.0.1:5000) ) &

python web/app.py
