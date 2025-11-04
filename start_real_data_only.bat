@echo off
set SCRIPT_DIR=%~dp0
cd "%SCRIPT_DIR%"

echo Activating virtual environment...
call .\venv\Scripts\activate.bat

echo Running Voryn system with REAL DATA ONLY...
python start_real_data_only.py

pause

