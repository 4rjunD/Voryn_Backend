"""
Voryn System Startup Script
Starts both backend API and frontend server with proper virtual environment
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
    # Try to find Python in the virtual environment first
    venv_python = Path(__file__).parent / "venv" / "Scripts" / "python.exe"
    if venv_python.exists():
        return str(venv_python)
    
    # Fallback to system Python
    return sys.executable

def start_backend():
    """Start the Voryn backend API server"""
    print("🚀 Starting Voryn Backend API...")
    try:
        python_exe = get_python_executable()
        subprocess.run([python_exe, "app.py"], cwd=Path(__file__).parent)
    except KeyboardInterrupt:
        print("🛑 Backend server stopped")
    except Exception as e:
        print(f"❌ Backend error: {e}")

def start_frontend():
    """Start the Voryn frontend server"""
    print("🌐 Starting Voryn Frontend...")
    try:
        python_exe = get_python_executable()
        subprocess.run([python_exe, "serve_frontend.py"], cwd=Path(__file__).parent)
    except KeyboardInterrupt:
        print("🛑 Frontend server stopped")
    except Exception as e:
        print(f"❌ Frontend error: {e}")

def main():
    """Main startup function"""
    print("=" * 60)
    print("🎯 VORYN TAX EVASION DETECTION SYSTEM")
    print("=" * 60)
    print()
    print("📋 System Components:")
    print("   🔧 Backend API: http://localhost:8000")
    print("   🌐 Frontend UI: http://localhost:3001")
    print("   📖 API Docs: http://localhost:8000/docs")
    print()
    print("🎯 No Login Required - Direct Access to Dashboard!")
    print()
    print("🚀 Starting servers...")
    print()
    
    # Check if virtual environment exists
    venv_path = Path(__file__).parent / "venv"
    if not venv_path.exists():
        print("⚠️  Virtual environment not found. Creating one...")
        python_exe = get_python_executable()
        subprocess.run([python_exe, "-m", "venv", "venv"], cwd=Path(__file__).parent)
        print("✅ Virtual environment created")
    
    # Start backend in a separate thread
    backend_thread = threading.Thread(target=start_backend, daemon=True)
    backend_thread.start()
    
    # Wait a moment for backend to start
    print("⏳ Waiting for backend to initialize...")
    time.sleep(5)
    
    # Open browser to frontend
    try:
        webbrowser.open('http://localhost:3001')
        print("🌐 Browser opened to frontend")
    except:
        print("⚠️  Could not open browser automatically")
    
    # Start frontend (this will block)
    start_frontend()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n🛑 Voryn system stopped")
        sys.exit(0)
