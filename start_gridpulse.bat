
@echo off

title GridPulse - Recursive Minds

cd /d "%~dp0"

echo ==========================================
echo        GRIDPULSE - RECURSIVE MINDS
echo ==========================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo Virtual environment not found.
    pause
    exit /b 1
)

if not exist ".env" (
    echo Environment configuration not found.
    echo Please configure your .env file.
    pause
    exit /b 1
)

call .venv\Scripts\activate.bat

echo Starting GridPulse...
echo.
echo Original Dashboard:
echo http://127.0.0.1:8000
echo.
echo Gemini Live Console:
echo http://127.0.0.1:8000/live
echo.
echo Press Ctrl+C to stop the application.
echo ==========================================

python -m uvicorn main:app --host 127.0.0.1 --port 8000

pause
