@echo off
REM LabSage one-click launcher for Windows.
REM Double-click this file: it creates the virtual environment, installs
REM dependencies on first run, starts the Flask app and opens the browser.

setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo [LabSage] Python was not found on PATH. Please install Python 3.10+ first.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo [LabSage] Creating virtual environment ^(.venv^)...
  python -m venv .venv
)

call ".venv\Scripts\activate.bat"

python -c "import flask, pandas, numpy, scipy, matplotlib, requests, openpyxl" 2>nul
if errorlevel 1 (
  echo [LabSage] Installing dependencies ^(first run only^)...
  pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
)

echo [LabSage] Starting server at http://127.0.0.1:5000 ...
start "" /b cmd /c "timeout /t 4 /nobreak >nul & start http://127.0.0.1:5000"
python web\app.py

endlocal
