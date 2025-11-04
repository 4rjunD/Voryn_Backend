"""
Start Voryn with Real AI Analysis
No fake data - only real scraped data and AI analysis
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
        print(f"Using virtual environment Python: {venv_python}")
        return str(venv_python)
    
    # Fallback to system Python
    print(f"Using system Python: {sys.executable}")
    return sys.executable

def start_backend():
    """Start the real Voryn backend API server"""
    print("Starting Voryn Real AI Backend...")
    try:
        python_exe = get_python_executable()
        print(f"Running: {python_exe} app_simple_real.py")
        print(f"Working directory: {Path(__file__).parent}")
        subprocess.run([python_exe, "app_simple_real.py"], cwd=Path(__file__).parent)
    except KeyboardInterrupt:
        print("Backend server stopped")
    except Exception as e:
        print(f"Backend error: {e}")
        import traceback
        traceback.print_exc()

def start_frontend():
    """Start the Voryn frontend server"""
    print("Starting Voryn Frontend...")
    try:
        python_exe = get_python_executable()
        print(f"Running: {python_exe} serve_frontend.py")
        subprocess.run([python_exe, "serve_frontend.py"], cwd=Path(__file__).parent)
    except KeyboardInterrupt:
        print("Frontend server stopped")
    except Exception as e:
        print(f"Frontend error: {e}")
        import traceback
        traceback.print_exc()

def main():
    """Main startup function with real AI analysis"""
    print("=" * 80)
    print("VORYN REAL AI TAX EVASION DETECTION SYSTEM")
    print("   NO FAKE DATA - REAL AI ANALYSIS ONLY")
    print("=" * 80)
    print()
    print("System Components:")
    print("   Backend API: http://localhost:8000")
    print("   Frontend UI: http://localhost:3001")
    print("   API Docs: http://localhost:8000/docs")
    print()
    print("Real AI Features:")
    print("   - Machine Learning Models: XGBoost, LightGBM, Random Forest")
    print("   - Anomaly Detection: Isolation Forest, One-Class SVM")
    print("   - Feature Engineering: 47 variables from scraped data")
    print("   - Real Data Sources: 9 active public APIs")
    print("   - Tax Gap Analysis: Actual AI-powered calculations")
    print("   - Risk Assessment: Real-time AI scoring")
    print()
    print("Data Sources (All Active):")
    print("   - OPEC: Monthly Oil Market Reports")
    print("   - JODI: Global Oil Supply/Demand")
    print("   - EITI: Extractive Industries Transparency")
    print("   - LEI/GLEIF: Legal Entity Identifiers")
    print("   - UK Companies House: Company Registrations")
    print("   - NUPRC: Nigeria Upstream Petroleum")
    print("   - GHGRP: US EPA Facility Emissions")
    print("   - OpenSanctions: Sanctions Data")
    print("   - AIS Hub: Vessel Tracking")
    print()
    print("Starting real AI system...")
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
    print("Waiting for real AI backend to initialize...")
    time.sleep(8)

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
        print("\nShutting down Voryn Real AI system...")
        print("All services stopped")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nVoryn Real AI system stopped")
        sys.exit(0)
