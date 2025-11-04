#!/usr/bin/env python3
"""
API Keys Setup Script for Voryn TRUE Revenue Pipeline
This script helps you configure all the required API keys.
"""

import os
import sys
from pathlib import Path

def create_env_file():
    """Create a .env file with all required API keys."""
    
    env_content = """# Voryn TRUE Revenue Pipeline Environment Configuration
# Fill in your actual API keys below

# API Keys for Data Sources
EIA_API_KEY=your_eia_api_key_here
COMTRADE_API_KEY=your_comtrade_api_key_here
UKCH_API_KEY=your_uk_companies_house_api_key_here
AISHUB_API_KEY=your_aishub_api_key_here
ALPHA_VANTAGE_API_KEY=your_alpha_vantage_api_key_here

# SEC EDGAR Configuration
SEC_EMAIL=your_email@company.com

# Licensed Data Sources (set to true if you have licenses)
LICENSED_ICE=false
LICENSED_PLATTS=false

# Optional Market Shock Indicators
MARKET_SHOCKS=false

# FIRS Access (only if lawfully authorized)
FIRS_ENABLED=false

# Database Configuration
DATABASE_URL=sqlite:///./voryn_revenue.db

# Redis Configuration (for Celery)
REDIS_URL=redis://localhost:6379/0

# Logging Configuration
LOG_LEVEL=INFO
LOG_FORMAT=json

# Model Configuration
MODEL_ARTIFACTS_PATH=./models
TRAINING_DATA_PATH=./data/training
PREDICTION_CACHE_TTL=3600

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=1

# Security Configuration
SECRET_KEY=your_secret_key_here_change_this_in_production
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Monitoring Configuration
PROMETHEUS_ENABLED=true
PROMETHEUS_PORT=9090

# Feature Engineering Configuration
MAX_FEATURES=1000
FEATURE_SELECTION_THRESHOLD=0.01
ROLLING_WINDOWS=1,3,6,12
LAG_PERIODS=1,2,3,6,12

# ML Configuration
RANDOM_STATE=42
CROSS_VALIDATION_FOLDS=5
EARLY_STOPPING_ROUNDS=50
LEARNING_RATE=0.1
MAX_DEPTH=6
N_ESTIMATORS=100

# Conformal Prediction Configuration
CONFIDENCE_LEVELS=0.8,0.9,0.95
CALIBRATION_SPLIT=0.2

# Physics Prior Configuration
DEFAULT_NETBACK_FACTOR=0.75
NETBACK_UNCERTAINTY=0.1

# Allocation Configuration
DEFAULT_ALLOCATION_METHOD=weighted
MIN_ALLOCATION_CONFIDENCE=0.3
MAX_COMPANIES_PER_COUNTRY=50

# Data Quality Configuration
MIN_DATA_COMPLETENESS=0.5
MAX_MISSING_VALUES_RATIO=0.3
OUTLIER_DETECTION_METHOD=iqr
OUTLIER_THRESHOLD=3.0

# Rate Limiting Configuration
DEFAULT_RATE_LIMIT=1.0
MAX_RETRY_ATTEMPTS=3
RETRY_BACKOFF_FACTOR=2.0
MAX_RETRY_DELAY=60

# Caching Configuration
CACHE_TTL=3600
CACHE_MAX_SIZE=1000
ENABLE_PREDICTION_CACHE=true

# Notification Configuration
ENABLE_NOTIFICATIONS=false
NOTIFICATION_EMAIL=alerts@voryn.ai
SLACK_WEBHOOK_URL=

# Backup Configuration
BACKUP_ENABLED=true
BACKUP_SCHEDULE=0 2 * * *
BACKUP_RETENTION_DAYS=30
BACKUP_PATH=./backups
"""
    
    env_file = Path(".env")
    
    if env_file.exists():
        print("⚠️  .env file already exists!")
        response = input("Do you want to overwrite it? (y/N): ").lower()
        if response != 'y':
            print("❌ Setup cancelled.")
            return False
    
    with open(env_file, 'w') as f:
        f.write(env_content)
    
    print("✅ Created .env file successfully!")
    return True

def print_api_guide():
    """Print the API keys setup guide."""
    
    print("\n" + "="*80)
    print("🔑 API KEYS SETUP GUIDE")
    print("="*80)
    
    print("\n📋 REQUIRED API KEYS (All FREE):")
    print("\n1. EIA (Energy Information Administration)")
    print("   URL: https://www.eia.gov/opendata/")
    print("   Steps: Register → Get API Key → Check Email")
    print("   Rate Limit: 5,000 requests per day")
    
    print("\n2. UN Comtrade")
    print("   URL: https://comtrade.un.org/data/")
    print("   Steps: Register → Get API Key → Check Email")
    print("   Rate Limit: 100 requests per hour")
    
    print("\n3. UK Companies House")
    print("   URL: https://developer.company-information.service.gov.uk/")
    print("   Steps: Get Started → Create Account → Generate Key")
    print("   Rate Limit: 600 requests per 5 minutes")
    
    print("\n4. AISHub")
    print("   URL: https://www.aishub.net/api")
    print("   Steps: Get API Key → Register → Check Email")
    print("   Rate Limit: 10,000 requests per day")
    
    print("\n5. Alpha Vantage")
    print("   URL: https://www.alphavantage.co/support/#api-key")
    print("   Steps: Enter Email → Get Free API Key → Check Email")
    print("   Rate Limit: 5 requests per minute, 500 per day")
    
    print("\n6. SEC EDGAR (Email Only)")
    print("   URL: https://www.sec.gov/edgar/sec-api-documentation")
    print("   Steps: No registration needed, just provide email")
    print("   Rate Limit: 10 requests per second")
    
    print("\n🔒 OPTIONAL LICENSED SOURCES:")
    print("\n7. ICE (Intercontinental Exchange) - PAID")
    print("   URL: https://www.theice.com/marketdata")
    print("   Set LICENSED_ICE=true if you have a license")
    
    print("\n8. Platts - PAID")
    print("   URL: https://www.spglobal.com/commodityinsights/en/market-insights/platts-data")
    print("   Set LICENSED_PLATTS=true if you have a license")
    
    print("\n🚀 NEXT STEPS:")
    print("1. Get your API keys from the URLs above")
    print("2. Edit the .env file with your actual keys")
    print("3. Run: python test_system.py")
    print("4. Start the server: python app_with_true_revenue.py")
    
    print("\n💰 TOTAL COST: $0 (all essential APIs are free!)")
    print("="*80)

def check_env_file():
    """Check if .env file exists and show current status."""
    
    env_file = Path(".env")
    
    if not env_file.exists():
        print("❌ .env file not found!")
        return False
    
    print("✅ .env file found!")
    
    # Read and check API keys
    with open(env_file, 'r') as f:
        content = f.read()
    
    api_keys = {
        'EIA_API_KEY': 'your_eia_api_key_here',
        'COMTRADE_API_KEY': 'your_comtrade_api_key_here',
        'UKCH_API_KEY': 'your_uk_companies_house_api_key_here',
        'AISHUB_API_KEY': 'your_aishub_api_key_here',
        'ALPHA_VANTAGE_API_KEY': 'your_alpha_vantage_api_key_here',
        'SEC_EMAIL': 'your_email@company.com'
    }
    
    print("\n📊 API KEY STATUS:")
    for key, placeholder in api_keys.items():
        if placeholder in content:
            print(f"❌ {key}: Not configured")
        else:
            print(f"✅ {key}: Configured")
    
    return True

def main():
    """Main function."""
    
    print("🚀 Voryn TRUE Revenue Pipeline - API Keys Setup")
    print("=" * 60)
    
    while True:
        print("\nChoose an option:")
        print("1. Create .env file")
        print("2. Show API keys guide")
        print("3. Check current .env file")
        print("4. Exit")
        
        choice = input("\nEnter your choice (1-4): ").strip()
        
        if choice == '1':
            if create_env_file():
                print("\n✅ .env file created! Now edit it with your actual API keys.")
        elif choice == '2':
            print_api_guide()
        elif choice == '3':
            check_env_file()
        elif choice == '4':
            print("👋 Goodbye!")
            break
        else:
            print("❌ Invalid choice. Please try again.")

if __name__ == "__main__":
    main()


