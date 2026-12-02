
@echo off
setlocal

title GridPulse - Application Evaluation

cd /d "%~dp0"

echo.
echo ==========================================
echo          GRIDPULSE EVALUATION
echo             Recursive Minds
echo ==========================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Virtual environment not found.
    pause
    exit /b 1
)

call ".venv\Scripts\activate.bat"

if errorlevel 1 (
    echo ERROR: Virtual environment activation failed.
    pause
    exit /b 1
)

echo Running regression tests...
echo.

python -m pytest tests -q

if errorlevel 1 (
    echo ERROR: Regression tests failed.
    pause
    exit /b 1
)

echo.
echo Checking GridPulse server...

python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=5)"

if errorlevel 1 (
    echo ERROR: GridPulse server is not running.
    echo Please start start_gridpulse.bat first.
    pause
    exit /b 1
)

echo.
echo Running application evaluation...
echo.

python evaluation\evaluate.py

if errorlevel 1 (
    echo ERROR: Application evaluation failed.
    pause
    exit /b 1
)

echo.
echo ==========================================
echo       ALL EVALUATION CHECKS PASSED
echo ==========================================
echo.
echo Generated report:
echo evaluation\evaluation_report.json
echo.

pause

endlocal
