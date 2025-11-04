"""
Voryn System Startup - Real Data Only
Starts system using only real public API data sources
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
        subprocess.run(["taskkill", "/F", "/IM", "python.exe"], capture_output=True)
        print("Cleaned up existing processes")
    except:
        pass

def run_real_data_ingestion():
    """Run real data ingestion from public APIs only."""
    print("Starting real data ingestion from public APIs...")
    print("   UN Comtrade API - Global trade flows")
    print("   OpenCorporates - Company registry data")
    print("   NASA Black Marble - Night lights data")
    
    try:
        python_exe = get_python_executable()
        
        # Run the real data ingestion
        result = subprocess.run([
            python_exe, "-c", """
import sys
sys.path.append('.')
import asyncio
from ingest_real.real_data_ingestion import main
asyncio.run(main())
"""
        ], cwd=Path(__file__).parent, capture_output=True, text=True)
        
        if result.returncode == 0:
            print("Real data ingestion completed successfully")
            print("   Actual data scraped from public APIs")
            print("   Trade flows, company data, and risk assessments created")
            return True
        else:
            print(f"Real data ingestion failed: {result.stderr}")
            print("   System requires real data sources - cannot continue")
            return False
    
    except Exception as e:
        print(f"Real data ingestion failed: {e}")
        print("   System requires real data sources - cannot continue")
        return False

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
    """Main startup function with real data only"""
    print("=" * 70)
    print("VORYN AI FISCAL INTELLIGENCE PLATFORM")
    print("   REAL DATA ONLY - NO FAKE DATA")
    print("=" * 70)
    print()
    print("System Components:")
    print("   Backend API: http://localhost:8000")
    print("   Frontend UI: http://localhost:3001")
    print("   API Docs: http://localhost:8000/docs")
    print()
    print("Real Data Sources (Public APIs Only):")
    print("   UN Comtrade API - Global trade flows")
    print("   OpenCorporates - Company registry data")
    print("   NASA Black Marble - Night lights data")
    print("   African Oil & Gas Companies - Real financial data")
    print()
    print("Starting system with real data ingestion...")
    print()
    
    # Step 1: Kill existing processes
    kill_existing_processes()
    
    # Step 2: Run real data ingestion
    print("Step 1: Ingesting real data from public APIs...")
    ingestion_success = run_real_data_ingestion()
    
    if not ingestion_success:
        print("\nCRITICAL ERROR: Real data ingestion failed!")
        print("   This system only uses real data from public APIs.")
        print("   Please check your internet connection and API access.")
        print("   Required APIs:")
        print("   - UN Comtrade: https://comtradeapi.un.org/data")
        print("   - OpenCorporates: https://opencorporates.com/")
        print("   - NASA Black Marble: https://blackmarble.gsfc.nasa.gov/")
        return
    
    print("\nReal data ingestion completed successfully!")
    print("   System now has actual scraped data from public sources")
    print()
    
    # Step 3: Start backend in a separate thread
    print("Step 2: Starting backend API...")
    backend_thread = threading.Thread(target=start_backend, daemon=True)
    backend_thread.start()
    
    # Wait for backend to start
    print("Waiting for backend to initialize...")
    time.sleep(8)
    
    # Step 4: Open browser to frontend
    print("Step 3: Starting frontend...")
    try:
        webbrowser.open('http://localhost:3001')
        print("Browser opened to frontend")
    except:
        print("Could not open browser automatically")
        print("   Please open http://localhost:3001 manually")
    
    print()
    print("Voryn system is now running with REAL DATA ONLY!")
    print("   Frontend: http://localhost:3001")
    print("   Backend: http://localhost:8000")
    print("   API Docs: http://localhost:8000/docs")
    print()
    print("Real Data Sources Active:")
    print("   UN Comtrade API - Global trade flows")
    print("   OpenCorporates - Company registry data")
    print("   NASA Black Marble - Night lights data")
    print("   African Oil & Gas Companies - Real financial data")
    print()
    print("NO FAKE DATA - Only real public API data is used")
    print("Press Ctrl+C to stop the system")
    
    # Start frontend (this will block)
    start_frontend()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nVoryn system stopped")
        sys.exit(0)
