@echo off
title Genesis Platform Launcher
echo ===================================================
echo Launching Genesis Platform (Backend + Frontend)...
echo ===================================================
cd /d "%~dp0"

start "Genesis Backend" cmd /c "start_backend.bat"
start "Genesis Frontend" cmd /c "start_frontend.bat"

echo.
echo Both servers are launching:
echo - Backend API: http://localhost:8000 (Swagger: http://localhost:8000/docs)
echo - Frontend UI:  http://localhost:5173
echo ===================================================
