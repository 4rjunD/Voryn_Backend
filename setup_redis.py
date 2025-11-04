"""
Redis setup script for Voryn system
"""

import subprocess
import sys
import os
from pathlib import Path

def check_redis_installed():
    """Check if Redis is installed"""
    try:
        result = subprocess.run(['redis-server', '--version'], 
                              capture_output=True, text=True)
        return result.returncode == 0
    except FileNotFoundError:
        return False

def install_redis_windows():
    """Install Redis on Windows using Chocolatey or manual download"""
    print("🔧 Redis Setup for Windows")
    print("=" * 50)
    print()
    print("Option 1: Using Chocolatey (Recommended)")
    print("1. Install Chocolatey: https://chocolatey.org/install")
    print("2. Run: choco install redis-64")
    print()
    print("Option 2: Using Docker (Easiest)")
    print("1. Install Docker Desktop")
    print("2. Run: docker run -d -p 6379:6379 --name redis redis:alpine")
    print()
    print("Option 3: Manual Download")
    print("1. Download from: https://github.com/microsoftarchive/redis/releases")
    print("2. Extract and run redis-server.exe")
    print()
    print("Option 4: Use Redis Cloud (Free tier available)")
    print("1. Sign up at: https://redis.com/redis-enterprise-cloud/overview/")
    print("2. Get connection string and update .env file")
    print()

def install_redis_linux():
    """Install Redis on Linux"""
    print("🔧 Redis Setup for Linux")
    print("=" * 50)
    print()
    print("Ubuntu/Debian:")
    print("sudo apt update")
    print("sudo apt install redis-server")
    print("sudo systemctl start redis-server")
    print("sudo systemctl enable redis-server")
    print()
    print("CentOS/RHEL:")
    print("sudo yum install redis")
    print("sudo systemctl start redis")
    print("sudo systemctl enable redis")
    print()

def install_redis_macos():
    """Install Redis on macOS"""
    print("🔧 Redis Setup for macOS")
    print("=" * 50)
    print()
    print("Using Homebrew:")
    print("brew install redis")
    print("brew services start redis")
    print()
    print("Using Docker:")
    print("docker run -d -p 6379:6379 --name redis redis:alpine")
    print()

def create_env_file():
    """Create .env file with Redis configuration"""
    env_content = """# Voryn Environment Configuration
# Copy this to .env and update with your settings

# Redis Configuration
REDIS_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0

# Database Configuration
DATABASE_URL=sqlite:///voryn.db

# API Keys (Optional)
UKCH_API_KEY=
AISHUB_API_KEY=

# Contact Information
GLEIF_CONTACT_EMAIL=ops@voryn.ai
EITI_APP_EMAIL=ops@voryn.ai

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json
"""
    
    env_file = Path(__file__).parent / ".env"
    if not env_file.exists():
        with open(env_file, 'w') as f:
            f.write(env_content)
        print(f"✅ Created .env file at {env_file}")
    else:
        print(f"⚠️  .env file already exists at {env_file}")

def main():
    """Main setup function"""
    print("VORYN REDIS SETUP")
    print("=" * 50)
    print()
    
    # Check if Redis is already running
    if check_redis_installed():
        print("Redis is already installed!")
        print("Checking if Redis is running...")
        
        try:
            import redis
            r = redis.Redis(host='localhost', port=6379, db=0)
            r.ping()
            print("Redis is running and accessible!")
            return
        except:
            print("Redis is installed but not running")
            print("Please start Redis manually or use one of the options below")
    else:
        print("Redis is not installed")
    
    print()
    print("Please choose your operating system:")
    print("1. Windows")
    print("2. Linux")
    print("3. macOS")
    print("4. Use Docker (Cross-platform)")
    print("5. Use Redis Cloud (Online service)")
    
    choice = input("\nEnter your choice (1-5): ").strip()
    
    if choice == "1":
        install_redis_windows()
    elif choice == "2":
        install_redis_linux()
    elif choice == "3":
        install_redis_macos()
    elif choice == "4":
        print("🐳 Docker Setup")
        print("=" * 30)
        print("Run this command:")
        print("docker run -d -p 6379:6379 --name redis redis:alpine")
        print()
        print("To start Redis: docker start redis")
        print("To stop Redis: docker stop redis")
    elif choice == "5":
        print("☁️  Redis Cloud Setup")
        print("=" * 30)
        print("1. Sign up at: https://redis.com/redis-enterprise-cloud/overview/")
        print("2. Create a free database")
        print("3. Copy the connection string")
        print("4. Update the REDIS_URL in your .env file")
    else:
        print("Invalid choice. Please run the script again.")
        return
    
    # Create .env file
    create_env_file()
    
    print()
    print("🎉 Setup complete!")
    print("After installing Redis, run: python start_voryn_complete.py")

if __name__ == "__main__":
    main()
