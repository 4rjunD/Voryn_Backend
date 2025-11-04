@echo off
echo ================================================================================
echo VORYN COMPLETE SYSTEM - AI TAX EVASION DETECTION
echo ================================================================================
echo.
echo Starting Voryn with Real Data Ingestion Pipeline...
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
echo Starting Voryn Complete System...
echo.

REM Start the complete system
python start_voryn_complete.py

pause



