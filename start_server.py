#!/usr/bin/env python3
"""
Startup Script for TRUE Revenue Pipeline

This script starts the FastAPI server with all necessary components.
"""

import uvicorn
import sys
import os
from pathlib import Path

def main():
    """Start the TRUE Revenue Pipeline server."""
    
    print("🚀 Starting TRUE Revenue Pipeline...")
    print("=" * 50)
    
    # Check if we're in the right directory
    if not Path("app.py").exists():
        print("❌ Error: app.py not found. Please run from the project root directory.")
        sys.exit(1)
    
    print("✅ Found app.py")
    
    # Check if required modules exist
    required_modules = [
        "ingest_real",
        "ml", 
        "features",
        "api",
        "monitoring"
    ]
    
    for module in required_modules:
        if Path(module).exists():
            print(f"✅ Found {module}/")
        else:
            print(f"❌ Missing {module}/")
    
    print("\n🌐 Starting FastAPI server...")
    print("📍 Server will be available at: http://localhost:8000")
    print("📚 API Documentation: http://localhost:8000/docs")
    print("🔍 Health Check: http://localhost:8000/api/v1/health")
    print("📊 Metrics: http://localhost:9090")
    print("\n" + "=" * 50)
    print("Press Ctrl+C to stop the server")
    print("=" * 50)
    
    try:
        # Start the server
        uvicorn.run(
            "app:app",
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
    except Exception as e:
        print(f"\n❌ Error starting server: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()


