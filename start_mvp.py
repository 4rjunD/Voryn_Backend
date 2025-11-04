#!/usr/bin/env python3
"""
Simple startup script for Voryn MVP
"""

import subprocess
import sys
import os
from pathlib import Path

def check_dependencies():
    """Check if required packages are installed."""
    required = ['fastapi', 'uvicorn', 'pydantic']
    missing = []
    
    for package in required:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing.append(package)
    
    if missing:
        print(f"❌ Missing dependencies: {', '.join(missing)}")
        print("💡 Install with: pip install " + " ".join(missing))
        return False
    
    return True

def main():
    """Start the MVP server."""
    print("=" * 70)
    print("🚀 VORYN MVP - Starting Production Server")
    print("=" * 70)
    print()
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    # Check if app_mvp.py exists
    if not Path("app_mvp.py").exists():
        print("❌ app_mvp.py not found!")
        print("💡 Make sure you're in the vorynbackend directory")
        sys.exit(1)
    
    print("✅ Dependencies OK")
    print("✅ MVP file found")
    print()
    print("📍 Starting server at: http://localhost:8000")
    print("📚 API docs at: http://localhost:8000/docs")
    print("🌐 Frontend at: http://localhost:8000")
    print()
    print("Press CTRL+C to stop")
    print("=" * 70)
    print()
    
    # Start the server
    try:
        import uvicorn
        uvicorn.run(
            "app_mvp:app",
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n👋 Server stopped")
    except Exception as e:
        print(f"\n❌ Error starting server: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()


