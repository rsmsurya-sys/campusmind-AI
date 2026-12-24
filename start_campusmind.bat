@echo off
title CampusMind AI - Mahendra College of Engineering
echo ============================================================
echo   CampusMind AI - Mahendra College of Engineering (MCE)
echo   Starting unified backend + frontend server...
echo ============================================================
echo.

cd /d "%~dp0backend"
if not exist ".venv\Scripts\uvicorn.exe" (
    echo [ERROR] Virtual environment not found in backend\.venv
    echo Run: python -m venv backend\.venv ^&^& backend\.venv\Scripts\pip install -r backend\requirements.txt
    pause
    exit /b 1
)

echo Opening http://127.0.0.1:8000 in your browser once ready...
start "" cmd /c "timeout /t 4 /nobreak >nul && start http://127.0.0.1:8000"
".venv\Scripts\uvicorn.exe" app.main:app --host 127.0.0.1 --port 8000
