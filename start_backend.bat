@echo off
title Genesis Backend Server
echo ===================================================
echo Starting Genesis Career Intelligence Backend API...
echo ===================================================
cd /d "%~dp0"

IF EXIST ".venv\Scripts\activate.bat" (
    call .venv\Scripts\activate.bat
) ELSE (
    echo Virtual environment not found in .venv, using system Python...
)

python -m uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
pause
