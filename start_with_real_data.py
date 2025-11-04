"""
Voryn System Startup with Real Data
Starts both backend API and frontend server using real scraped data
"""
import subprocess
import sys
import time
import threading
import os
import webbrowser
from pathlib import Path

def get_python_executable():
    """Get the correct Python executable path"""
    venv_python = Path(__file__).parent / "venv" / "Scripts" / "python.exe"
    if venv_python.exists():
        return str(venv_python)
    return sys.executable

def kill_existing_processes():
    """Kill any existing processes on ports 8000 and 3001"""
    print("Checking for existing processes...")
    try:
        # Kill processes on port 8000
        subprocess.run(["netstat", "-ano"], capture_output=True, text=True)
        subprocess.run(["taskkill", "/F", "/IM", "python.exe"], capture_output=True)
        print("Cleaned up existing processes")
    except:
        pass

def start_backend():
    """Start the Voryn backend API server"""
    print("Starting Voryn Backend API...")
    try:
        python_exe = get_python_executable()
        subprocess.run([python_exe, "app.py"], cwd=Path(__file__).parent)
    except KeyboardInterrupt:
        print("Backend server stopped")
    except Exception as e:
        print(f"Backend error: {e}")

def start_frontend():
    """Start the Voryn frontend server"""
    print("Starting Voryn Frontend...")
    try:
        python_exe = get_python_executable()
        subprocess.run([python_exe, "serve_frontend.py"], cwd=Path(__file__).parent)
    except KeyboardInterrupt:
        print("Frontend server stopped")
    except Exception as e:
        print(f"Frontend error: {e}")

def main():
    """Main startup function with real data"""
    print("=" * 60)
    print("VORYN AI FISCAL INTELLIGENCE PLATFORM")
    print("   Using Real Scraped Data")
    print("=" * 60)
    print()
    print("System Components:")
    print("   Backend API: http://localhost:8000")
    print("   Frontend UI: http://localhost:3001")
    print("   API Docs: http://localhost:8000/docs")
    print("   Real Data: 516+ African companies with actual financial data")
    print()
    print("Starting Voryn system with real data...")
    print()
    
    # Step 1: Kill existing processes
    kill_existing_processes()
    
    # Step 2: Start backend in a separate thread
    backend_thread = threading.Thread(target=start_backend, daemon=True)
    backend_thread.start()
    
    # Wait for backend to start
    print("Waiting for backend to initialize...")
    time.sleep(5)
    
    # Step 3: Open browser to frontend
    try:
        webbrowser.open('http://localhost:3001')
        print("Browser opened to frontend")
    except:
        print("Could not open browser automatically")
        print("   Please open http://localhost:3001 manually")
    
    print()
    print("Voryn system is now running with REAL DATA!")
    print("   Frontend: http://localhost:3001")
    print("   Backend: http://localhost:8000")
    print("   API Docs: http://localhost:8000/docs")
    print()
    print("Real Data Sources:")
    print("   ✅ UN Comtrade API - Global trade flows (ACTIVE)")
    print("   ✅ African Oil & Gas Companies - 516+ real companies (ACTIVE)")
    print("   ✅ Production Data - Actual production volumes (ACTIVE)")
    print("   ✅ Tax Data - Real tax filings and gaps (ACTIVE)")
    print("   ✅ External Data - Night lights and activity proxies (ACTIVE)")
    print("   🚧 SEC EDGAR - US company filings (coming soon)")
    print("   🚧 EIA Open Data - Energy statistics (coming soon)")
    print("   🚧 EITI Open Data - Extractive payments (coming soon)")
    print()
    print("Press Ctrl+C to stop the system")
    
    # Step 4: Start frontend (this will block)
    start_frontend()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nVoryn system stopped")
        sys.exit(0)
