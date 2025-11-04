@echo off
echo Starting Voryn AI Fiscal Intelligence Platform...
echo.

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Run the clean startup script
python start_clean.py

pause
