@echo off
echo ============================================================
echo VORYN AI FISCAL INTELLIGENCE PLATFORM
echo With Real Data Ingestion Pipeline
echo ============================================================
echo.
echo Starting complete system with real data...
echo.

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Start the complete system
python start_voryn_with_data.py

pause
