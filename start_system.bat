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
echo 🎯 Backend and Frontend are now properly connected!
echo.
echo 🚀 Starting Voryn System...
echo.

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Start backend in background
echo Starting Backend API...
start "Voryn Backend" cmd /k "python app.py"

REM Wait a moment for backend to start
timeout /t 3 /nobreak > nul

REM Start frontend
echo Starting Frontend...
python serve_frontend.py

pause
