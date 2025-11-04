"""
Complete Voryn System Startup Script
Starts backend API, frontend server, Celery worker, and Celery Beat scheduler
"""

import subprocess
import sys
import time
import threading
import os
import webbrowser
from pathlib import Path
import signal

# Try to import psutil, fallback to simple port checking if not available
try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False
    print("⚠️  psutil not available - using simple port checking")

def get_python_executable():
    """Get the correct Python executable path"""
    # Try to find Python in the virtual environment first
    venv_python = Path(__file__).parent / "venv" / "Scripts" / "python.exe"
    if venv_python.exists():
        return str(venv_python)
    
    # Fallback to system Python
    return sys.executable

def check_port(port):
    """Check if a port is available"""
    if PSUTIL_AVAILABLE:
        for conn in psutil.net_connections():
            if conn.laddr.port == port:
                return False
        return True
    else:
        # Simple port check using netstat
        try:
            result = subprocess.run(['netstat', '-an'], capture_output=True, text=True)
            return f":{port}" not in result.stdout
        except:
            return True  # Assume port is available if we can't check

def start_redis():
    """Start Redis server if not running"""
    try:
        if PSUTIL_AVAILABLE:
            # Check if Redis is already running using psutil
            for proc in psutil.process_iter(['pid', 'name']):
                if 'redis' in proc.info['name'].lower():
                    print("✅ Redis already running")
                    return True
        else:
            # Simple Redis check using netstat
            try:
                result = subprocess.run(['netstat', '-an'], capture_output=True, text=True)
                if ":6379" in result.stdout:
                    print("✅ Redis appears to be running on port 6379")
                    return True
            except:
                pass
        
        print("⚠️  Redis not found. Please install and start Redis manually.")
        print("   Download from: https://redis.io/download")
        print("   Or use Docker: docker run -d -p 6379:6379 redis:alpine")
        print("   Or run: python setup_redis.py")
        return False
        
    except Exception as e:
        print(f"❌ Error checking Redis: {e}")
        return False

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

def start_celery_worker():
    """Start Celery worker for data ingestion"""
    print("⚙️  Starting Celery Worker...")
    try:
        python_exe = get_python_executable()
        subprocess.run([
            python_exe, "-m", "celery", "worker", 
            "-A", "celery_app", 
            "--loglevel=info",
            "--concurrency=2"
        ], cwd=Path(__file__).parent)
    except KeyboardInterrupt:
        print("🛑 Celery worker stopped")
    except Exception as e:
        print(f"❌ Celery worker error: {e}")

def start_celery_beat():
    """Start Celery Beat scheduler"""
    print("⏰ Starting Celery Beat Scheduler...")
    try:
        python_exe = get_python_executable()
        subprocess.run([
            python_exe, "-m", "celery", "beat",
            "-A", "celery_app",
            "--loglevel=info"
        ], cwd=Path(__file__).parent)
    except KeyboardInterrupt:
        print("🛑 Celery Beat stopped")
    except Exception as e:
        print(f"❌ Celery Beat error: {e}")

def main():
    """Main startup function"""
    print("=" * 80)
    print("🎯 VORYN COMPLETE SYSTEM - AI TAX EVASION DETECTION")
    print("=" * 80)
    print()
    print("📋 System Components:")
    print("   🔧 Backend API: http://localhost:8000")
    print("   🌐 Frontend UI: http://localhost:3001")
    print("   📖 API Docs: http://localhost:8000/docs")
    print("   ⚙️  Celery Worker: Processing data ingestion tasks")
    print("   ⏰ Celery Beat: Scheduled data ingestion")
    print("   📊 Redis: Task queue and caching")
    print()
    print("🎯 Real Data Sources Active:")
    print("   • OPEC (Monthly Oil Market Reports)")
    print("   • JODI (Global Oil Supply/Demand)")
    print("   • EITI (Extractive Industries Transparency)")
    print("   • LEI/GLEIF (Legal Entity Identifiers)")
    print("   • UK Companies House (Company Registrations)")
    print("   • NUPRC (Nigeria Upstream Petroleum)")
    print("   • GHGRP (US EPA Facility Emissions)")
    print("   • OpenSanctions (Sanctions Data)")
    print("   • AIS Hub (Vessel Tracking)")
    print()
    
    # Check Redis
    if not start_redis():
        print("⚠️  Please start Redis before continuing...")
        input("Press Enter when Redis is running...")
    
    # Check if virtual environment exists
    venv_path = Path(__file__).parent / "venv"
    if not venv_path.exists():
        print("⚠️  Virtual environment not found. Creating one...")
        python_exe = get_python_executable()
        subprocess.run([python_exe, "-m", "venv", "venv"], cwd=Path(__file__).parent)
        print("✅ Virtual environment created")
        print("📦 Installing dependencies...")
        subprocess.run([str(venv_path / "Scripts" / "python.exe"), "-m", "pip", "install", "-r", "requirements.txt"], cwd=Path(__file__).parent)
        print("✅ Dependencies installed")
    
    print("🚀 Starting all services...")
    print()
    
    # Start services in separate threads
    services = []
    
    # Start Celery worker
    celery_worker_thread = threading.Thread(target=start_celery_worker, daemon=True)
    celery_worker_thread.start()
    services.append(celery_worker_thread)
    time.sleep(2)
    
    # Start Celery Beat
    celery_beat_thread = threading.Thread(target=start_celery_beat, daemon=True)
    celery_beat_thread.start()
    services.append(celery_beat_thread)
    time.sleep(2)
    
    # Start backend
    backend_thread = threading.Thread(target=start_backend, daemon=True)
    backend_thread.start()
    services.append(backend_thread)
    time.sleep(5)
    
    # Open browser to frontend
    try:
        webbrowser.open('http://localhost:3001')
        print("🌐 Browser opened to frontend")
    except:
        pass
    
    # Start frontend (this will block)
    try:
        start_frontend()
    except KeyboardInterrupt:
        print("\n🛑 Shutting down Voryn system...")
        print("✅ All services stopped")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n🛑 Voryn system stopped")
        sys.exit(0)
