@echo off
echo ============================================================
echo 🎯 VORYN TAX EVASION DETECTION SYSTEM
echo ============================================================
echo.
echo 📋 System Components:
echo    🔧 Backend API: http://localhost:8000
echo    🌐 Frontend UI: http://localhost:3001
echo    📖 API Docs: http://localhost:8000/docs
echo.
echo 🎯 No Login Required - Direct Access to Dashboard!
echo.
echo 🚀 Starting Voryn System...
echo.

REM Activate virtual environment and run the startup script
call venv\Scripts\activate.bat
python start_voryn.py

pause
