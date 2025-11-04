@echo off
echo ================================================================================
echo VORYN REAL AI TAX EVASION DETECTION SYSTEM
echo   NO FAKE DATA - REAL AI ANALYSIS ONLY
echo ================================================================================
echo.
echo Starting Voryn with Real AI Analysis...
echo.

REM Check if virtual environment exists
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
    echo Installing dependencies...
    call venv\Scripts\activate
    pip install -r requirements.txt
) else (
    echo Activating virtual environment...
    call venv\Scripts\activate
)

echo.
echo Starting Voryn Real AI System...
echo.

REM Start the real AI system
python start_voryn_real.py

pause


