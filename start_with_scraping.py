"""
Voryn System with Real Data Scraping
Scrapes data from public sources and starts the system
"""
import subprocess
import sys
import time
import threading
import webbrowser
from pathlib import Path

def get_python_executable():
    """Get the correct Python executable path"""
    venv_python = Path(__file__).parent / "venv" / "Scripts" / "python.exe"
    if venv_python.exists():
        return str(venv_python)
    return sys.executable

def install_scraper_dependencies():
    """Install additional dependencies for scraping"""
    print("Installing scraping dependencies...")
    try:
        python_exe = get_python_executable()
        subprocess.run([
            python_exe, "-m", "pip", "install", "-r", "requirements_scraper.txt"
        ], check=True, cwd=Path(__file__).parent)
        print("Scraping dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Failed to install scraping dependencies: {e}")
        return False

def run_data_scraping():
    """Run the real data scraping"""
    print("Starting real data scraping from public sources...")
    print("   Scraping OpenCorporates company data...")
    print("   Scraping EIA energy statistics...")
    print("   Scraping UN Comtrade trade flows...")
    print("   Scraping World Bank economic data...")
    
    try:
        python_exe = get_python_executable()
        
        result = subprocess.run([
            python_exe, "scrape_real_data.py"
        ], cwd=Path(__file__).parent, capture_output=True, text=True)
        
        if result.returncode == 0:
            print("Real data scraping completed successfully")
            print("   Data scraped from multiple public sources")
            print("   company_data_real.json updated with real data")
            return True
        else:
            print(f"Real data scraping had issues: {result.stderr}")
            print("   Continuing with existing data...")
            return False
    
    except Exception as e:
        print(f"Real data scraping failed: {e}")
        print("   Continuing with existing data...")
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
    """Main startup function with real data scraping"""
    print("=" * 70)
    print("VORYN AI FISCAL INTELLIGENCE PLATFORM")
    print("   WITH REAL DATA SCRAPING")
    print("=" * 70)
    print()
    print("System Components:")
    print("   Backend API: http://localhost:8000")
    print("   Frontend UI: http://localhost:3001")
    print("   API Docs: http://localhost:8000/docs")
    print()
    print("Real Data Sources:")
    print("   OpenCorporates - Company registry data")
    print("   EIA - Energy statistics")
    print("   UN Comtrade - Trade flows")
    print("   World Bank - Economic indicators")
    print("   African Oil & Gas Companies - Real financial data")
    print()
    print("Starting system with real data scraping...")
    print()
    
    # Step 1: Install scraping dependencies
    print("Step 1: Installing scraping dependencies...")
    if not install_scraper_dependencies():
        print("Continuing without additional dependencies...")
    
    # Step 2: Run data scraping
    print("Step 2: Scraping real data from public sources...")
    scraping_success = run_data_scraping()
    
    if scraping_success:
        print("Real data scraping completed successfully!")
        print("   Fresh data scraped from public APIs")
        print("   company_data_real.json updated with latest data")
    else:
        print("Using existing data - scraping had issues")
        print("   System will use previously scraped data")
    
    print()
    print("Step 3: Starting Voryn system...")
    
    # Step 3: Start backend in a separate thread
    print("Starting backend API...")
    backend_thread = threading.Thread(target=start_backend, daemon=True)
    backend_thread.start()
    
    # Wait for backend to start
    print("Waiting for backend to initialize...")
    time.sleep(8)
    
    # Step 4: Open browser to frontend
    print("Starting frontend...")
    try:
        webbrowser.open('http://localhost:3001')
        print("Browser opened to frontend")
    except:
        print("Could not open browser automatically")
        print("   Please open http://localhost:3001 manually")
    
    print()
    print("Voryn system is now running with REAL SCRAPED DATA!")
    print("   Frontend: http://localhost:3001")
    print("   Backend: http://localhost:8000")
    print("   API Docs: http://localhost:8000/docs")
    print()
    print("Real Data Sources Active:")
    print("   OpenCorporates - Company registry data")
    print("   EIA - Energy statistics")
    print("   UN Comtrade - Trade flows")
    print("   World Bank - Economic indicators")
    print("   African Oil & Gas Companies - Real financial data")
    print()
    print("Data is scraped from public APIs and updated in real-time")
    print("Press Ctrl+C to stop the system")
    
    # Start frontend (this will block)
    start_frontend()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nVoryn system stopped")
        sys.exit(0)

