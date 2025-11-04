"""
Clean Voryn startup script that kills existing processes first.
"""

import subprocess
import sys
import time
import threading
import webbrowser
from pathlib import Path


def get_python_executable():
    """Get the correct Python executable path."""
    # Try to find Python in the virtual environment first
    venv_python = Path(__file__).parent / "venv" / "Scripts" / "python.exe"
    if venv_python.exists():
        return str(venv_python)
    
    # Fallback to system Python
    return sys.executable


def kill_existing_processes():
    """Kill any existing processes on ports 8000 and 3001."""
    print("Cleaning up existing processes...")
    
    try:
        # Kill port 8000 (backend)
        subprocess.run('netstat -ano | findstr :8000', shell=True, capture_output=True)
        subprocess.run('for /f "tokens=5" %a in (\'netstat -ano ^| findstr :8000\') do taskkill /F /PID %a', shell=True)
        
        # Kill port 3001 (frontend)
        subprocess.run('netstat -ano | findstr :3001', shell=True, capture_output=True)
        subprocess.run('for /f "tokens=5" %a in (\'netstat -ano ^| findstr :3001\') do taskkill /F /PID %a', shell=True)
        
        time.sleep(3)  # Wait for processes to be killed
        print("Process cleanup completed")
        
    except Exception as e:
        print(f"Error during cleanup: {e}")


def start_backend():
    """Start the Voryn backend API server."""
    print("Starting Voryn Backend API...")
    try:
        python_exe = get_python_executable()
        subprocess.run([python_exe, "app.py"], cwd=Path(__file__).parent)
    except KeyboardInterrupt:
        print("Backend server stopped")
    except Exception as e:
        print(f"Backend error: {e}")


def start_frontend():
    """Start the Voryn frontend server."""
    print("Starting Voryn Frontend...")
    try:
        python_exe = get_python_executable()
        subprocess.run([python_exe, "serve_frontend.py"], cwd=Path(__file__).parent)
    except KeyboardInterrupt:
        print("Frontend server stopped")
    except Exception as e:
        print(f"Frontend error: {e}")


def main():
    """Main startup function."""
    print("=" * 60)
    print("VORYN AI FISCAL INTELLIGENCE PLATFORM")
    print("=" * 60)
    print()
    print("System Components:")
    print("   Backend API: http://localhost:8000")
    print("   Frontend UI: http://localhost:3001")
    print("   API Docs: http://localhost:8000/docs")
    print()
    
    # Step 1: Kill existing processes
    kill_existing_processes()
    
    print("Starting Voryn system...")
    print()
    
    # Step 2: Start backend in a separate thread
    backend_thread = threading.Thread(target=start_backend, daemon=True)
    backend_thread.start()
    
    # Wait for backend to start
    print("Waiting for backend to initialize...")
    time.sleep(8)
    
    # Step 3: Open browser to frontend
    try:
        webbrowser.open('http://localhost:3001')
        print("Browser opened to frontend")
    except:
        print("Could not open browser automatically")
        print("   Please open http://localhost:3001 manually")
    
    print()
    print("Voryn system is now running!")
    print("   Frontend: http://localhost:3001")
    print("   Backend: http://localhost:8000")
    print("   API Docs: http://localhost:8000/docs")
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
