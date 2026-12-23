@echo off
cd /d "%~dp0"
if not exist ".venv-rag\Scripts\python.exe" (
    echo Install the Python environment as described in README.md.
    pause
    exit /b 1
)
if not exist "frontend\node_modules\vite\bin\vite.js" (
    call npm.cmd --prefix frontend ci --no-audit --no-fund
    if errorlevel 1 exit /b 1
)
".venv-rag\Scripts\python.exe" start.py
pause
