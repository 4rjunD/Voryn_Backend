"""
Simple Voryn System Startup Script
Starts backend API and frontend server without complex dependencies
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
    print("Starting Voryn Backend API...")
    try:
        python_exe = get_python_executable()
        subprocess.run([python_exe, "app_simple.py"], cwd=Path(__file__).parent)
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
    """Main startup function"""
    print("=" * 80)
    print("VORYN SYSTEM - AI TAX EVASION DETECTION")
    print("=" * 80)
    print()
    print("System Components:")
    print("   Backend API: http://localhost:8000")
    print("   Frontend UI: http://localhost:3001")
    print("   API Docs: http://localhost:8000/docs")
    print()
    print("Real Data Sources Available:")
    print("   - OPEC (Monthly Oil Market Reports)")
    print("   - JODI (Global Oil Supply/Demand)")
    print("   - EITI (Extractive Industries Transparency)")
    print("   - LEI/GLEIF (Legal Entity Identifiers)")
    print("   - UK Companies House (Company Registrations)")
    print("   - NUPRC (Nigeria Upstream Petroleum)")
    print("   - GHGRP (US EPA Facility Emissions)")
    print("   - OpenSanctions (Sanctions Data)")
    print("   - AIS Hub (Vessel Tracking)")
    print()
    print("Note: For full data ingestion capabilities, install Redis and run:")
    print("   python start_voryn_complete.py")
    print()
    print("Starting basic system...")
    print()

    # Check if virtual environment exists
    venv_path = Path(__file__).parent / "venv"
    if not venv_path.exists():
        print("Virtual environment not found. Creating one...")
        python_exe = get_python_executable()
        subprocess.run([python_exe, "-m", "venv", "venv"], cwd=Path(__file__).parent)
        print("Virtual environment created")
        print("Installing dependencies...")
        subprocess.run([str(venv_path / "Scripts" / "python.exe"), "-m", "pip", "install", "-r", "requirements.txt"], cwd=Path(__file__).parent)
        print("Dependencies installed")

    # Start backend in a separate thread
    backend_thread = threading.Thread(target=start_backend, daemon=True)
    backend_thread.start()

    # Wait a moment for backend to start
    print("Waiting for backend to initialize...")
    time.sleep(5)

    # Open browser to frontend
    try:
        webbrowser.open('http://localhost:3001')
        print("Browser opened to frontend")
    except:
        pass
    
    # Start frontend (this will block)
    try:
        start_frontend()
    except KeyboardInterrupt:
        print("\nShutting down Voryn system...")
        print("All services stopped")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nVoryn system stopped")
        sys.exit(0)
