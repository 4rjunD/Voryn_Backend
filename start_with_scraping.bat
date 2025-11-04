@echo off
set SCRIPT_DIR=%~dp0
cd "%SCRIPT_DIR%"

echo Activating virtual environment...
call .\venv\Scripts\activate.bat

echo Running Voryn system with real data scraping...
python start_with_scraping.py

pause

