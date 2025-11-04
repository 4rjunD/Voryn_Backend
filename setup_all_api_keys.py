#!/usr/bin/env python3
"""
Interactive script to help set up all API keys for Voryn TRUE Revenue Pipeline
"""

import os
import sys
from pathlib import Path

def load_env_file():
    """Load existing .env file or create template."""
    env_file = Path(".env")
    
    if env_file.exists():
        with open(env_file, 'r') as f:
            content = f.read()
        return content
    else:
        # Load from template
        template_file = Path("env_template.txt")
        if template_file.exists():
            with open(template_file, 'r') as f:
                return f.read()
        return None

def save_env_file(content):
    """Save .env file."""
    env_file = Path(".env")
    with open(env_file, 'w') as f:
        f.write(content)

def update_env_key(content, key_name, key_value):
    """Update or add an API key in .env content."""
    lines = content.split('\n')
    updated = False
    
    for i, line in enumerate(lines):
        if line.startswith(f"{key_name}="):
            lines[i] = f"{key_name}={key_value}"
            updated = True
            break
    
    if not updated:
        # Add new key
        # Find where API keys section is
        insert_pos = len(lines)
        for i, line in enumerate(lines):
            if line.startswith("# API Keys for Data Sources"):
                # Insert after the comment
                insert_pos = i + 1
                break
        
        lines.insert(insert_pos, f"{key_name}={key_value}")
    
    return '\n'.join(lines)

def main():
    """Main interactive setup."""
    print("=" * 70)
    print("🔑 VORYN TRUE REVENUE PIPELINE - API KEYS SETUP")
    print("=" * 70)
    print()
    
    # Load existing .env
    env_content = load_env_file()
    if not env_content:
        print("❌ Could not find .env file or template!")
        print("💡 Creating new .env file from template...")
        # Create minimal template
        env_content = """# Voryn TRUE Revenue Pipeline Environment Configuration

# API Keys for Data Sources
EIA_API_KEY=your_eia_api_key_here
SEC_EMAIL=your_email@company.com
UKCH_API_KEY=your_uk_companies_house_api_key_here
AISHUB_API_KEY=your_aishub_api_key_here
ALPHA_VANTAGE_API_KEY=your_alpha_vantage_api_key_here

# Licensed Data Sources
LICENSED_ICE=false
LICENSED_PLATTS=false
"""
        save_env_file(env_content)
        print("✅ Created .env file")
        print()
    
    # API keys to set up
    api_keys = {
        '1': {
            'name': 'EIA',
            'env_var': 'EIA_API_KEY',
            'description': 'Energy Information Administration (Oil production data)',
            'url': 'https://www.eia.gov/opendata/',
            'required': True
        },
        '2': {
            'name': 'SEC EDGAR',
            'env_var': 'SEC_EMAIL',
            'description': 'SEC EDGAR (Just needs email - no API key!)',
            'url': 'https://www.sec.gov/edgar/sec-api-documentation',
            'required': True
        },
        '3': {
            'name': 'UK Companies House',
            'env_var': 'UKCH_API_KEY',
            'description': 'UK Companies House (Company registry data)',
            'url': 'https://developer.company-information.service.gov.uk/',
            'required': False
        },
        '4': {
            'name': 'AISHub',
            'env_var': 'AISHUB_API_KEY',
            'description': 'AISHub (Vessel tracking)',
            'url': 'https://www.aishub.net/api',
            'required': False
        },
        '5': {
            'name': 'Alpha Vantage',
            'env_var': 'ALPHA_VANTAGE_API_KEY',
            'description': 'Alpha Vantage (Financial data)',
            'url': 'https://www.alphavantage.co/support/#api-key',
            'required': False
        }
    }
    
    print("📋 API Keys to Configure:")
    print()
    for key, info in api_keys.items():
        status = "✅" if os.getenv(info['env_var']) else "❌"
        req = "(Required)" if info['required'] else "(Optional)"
        print(f"{key}. {status} {info['name']} - {info['description']} {req}")
        print(f"   URL: {info['url']}")
    
    print()
    print("=" * 70)
    print()
    
    while True:
        print("\n🎯 What would you like to do?")
        print("1. Set up EIA API key")
        print("2. Set up SEC EDGAR (email)")
        print("3. Set up UK Companies House API key")
        print("4. Set up AISHub API key")
        print("5. Set up Alpha Vantage API key")
        print("6. View current .env file")
        print("7. Test all configured keys")
        print("8. Exit")
        
        choice = input("\nEnter your choice (1-8): ").strip()
        
        if choice in api_keys:
            info = api_keys[choice]
            print(f"\n🔑 Setting up {info['name']}")
            print(f"📖 Instructions:")
            print(f"   1. Go to: {info['url']}")
            
            if info['env_var'] == 'SEC_EMAIL':
                print(f"   2. No registration needed - just provide an email")
                print(f"   3. Enter your email address")
                key_value = input(f"\n   Enter your email: ").strip()
            else:
                print(f"   2. Register for an account")
                print(f"   3. Generate/get your API key")
                print(f"   4. Copy the key")
                key_value = input(f"\n   Enter your {info['name']} API key: ").strip()
            
            if key_value:
                env_content = update_env_key(env_content, info['env_var'], key_value)
                save_env_file(env_content)
                print(f"   ✅ Saved {info['name']} key to .env file")
                
                # Set in current environment for testing
                os.environ[info['env_var']] = key_value
                
                # Test if possible
                if info['env_var'] == 'EIA_API_KEY':
                    test_choice = input("   Test the key now? (y/N): ").strip().lower()
                    if test_choice == 'y':
                        import subprocess
                        result = subprocess.run([sys.executable, "test_eia_api.py"], 
                                              capture_output=True, text=True)
                        print(result.stdout)
                        if result.stderr:
                            print(result.stderr)
            else:
                print("   ⚠️  No key entered, skipping...")
        
        elif choice == '6':
            print("\n📄 Current .env file:")
            print("=" * 70)
            print(env_content)
            print("=" * 70)
        
        elif choice == '7':
            print("\n🧪 Testing all configured keys...")
            print()
            
            test_results = {}
            for key, info in api_keys.items():
                env_var = info['env_var']
                value = os.getenv(env_var) or ""
                
                if not value or value.startswith("your_") or "here" in value:
                    test_results[info['name']] = "❌ Not configured"
                else:
                    test_results[info['name']] = f"✅ Configured ({value[:10]}...)"
            
            print("📊 Test Results:")
            for name, result in test_results.items():
                print(f"   {result} - {name}")
            
            print("\n💡 To test individual APIs:")
            print("   python test_eia_api.py")
            print("   python test_ukch_api.py")
        
        elif choice == '8':
            print("\n👋 Goodbye! Remember to:")
            print("   1. Test your API keys")
            print("   2. Restart the server: python app_with_true_revenue.py")
            print("   3. Check logs for 'API key not found' warnings")
            break
        
        else:
            print("❌ Invalid choice. Please try again.")

if __name__ == "__main__":
    main()


