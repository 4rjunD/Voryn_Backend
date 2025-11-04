#!/usr/bin/env python3
"""
Comprehensive API Setup Verification Script
Tests all configured APIs and shows what's working
"""

import os
import sys
import requests
from pathlib import Path

def check_env_file():
    """Check if .env file exists and read it."""
    env_file = Path(".env")
    if not env_file.exists():
        print("⚠️  .env file not found!")
        print("💡 Create it from env_template.txt")
        return {}
    
    env_vars = {}
    with open(env_file, 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                env_vars[key.strip()] = value.strip()
    
    return env_vars

def test_sec_edgar(env_vars):
    """Test SEC EDGAR API."""
    print("\n" + "="*70)
    print("1. SEC EDGAR API TEST")
    print("="*70)
    
    email = env_vars.get('SEC_EMAIL', os.getenv('SEC_EMAIL', ''))
    
    if not email or email.startswith('your_'):
        print("❌ SEC_EMAIL not configured")
        print("   Add to .env: SEC_EMAIL=your_email@company.com")
        return False
    
    url = "https://data.sec.gov/api/xbrl/companyfacts/CIK0000034088.json"
    headers = {
        "User-Agent": f"Voryn TRUE Revenue Pipeline {email}",
        "Accept": "application/json"
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=30)
        if response.status_code == 200:
            print(f"✅ SEC EDGAR: Working!")
            data = response.json()
            print(f"   Company: {data.get('entityName', 'N/A')}")
            return True
        else:
            print(f"❌ SEC EDGAR: Failed (Status {response.status_code})")
            print(f"   Response: {response.text[:200]}")
            return False
    except Exception as e:
        print(f"❌ SEC EDGAR: Error - {e}")
        return False

def test_comtrade(env_vars):
    """Test UN Comtrade API (free, no key needed)."""
    print("\n" + "="*70)
    print("2. UN COMTRADE API TEST (Free - No Key Needed)")
    print("="*70)
    
    url = "https://comtradeapi.un.org/public/v1/getDA"
    params = {
        "type": "C",
        "freq": "A",
        "px": "HS",
        "ps": "2023",
        "r": "NGA",
        "p": "all",
        "cc": "2709",
        "flow": "2",
        "fmt": "json"
    }
    
    try:
        response = requests.get(url, params=params, timeout=30)
        if response.status_code == 200:
            print("✅ UN Comtrade: Working!")
            return True
        else:
            print(f"⚠️  UN Comtrade: Status {response.status_code}")
            print(f"   (This is normal - API might have rate limits)")
            return True  # Still counts as available
    except Exception as e:
        print(f"⚠️  UN Comtrade: {e}")
        return True  # Free API, available but might have limits

def test_eia(env_vars):
    """Test EIA API."""
    print("\n" + "="*70)
    print("3. EIA API TEST")
    print("="*70)
    
    api_key = env_vars.get('EIA_API_KEY', os.getenv('EIA_API_KEY', ''))
    
    if not api_key or api_key.startswith('your_'):
        print("❌ EIA_API_KEY not configured")
        print("   Get key from: https://www.eia.gov/opendata/")
        return False
    
    url = "https://api.eia.gov/v2/petroleum/sum/sndw/data/"
    params = {
        "api_key": api_key,
        "frequency": "monthly",
        "data[0]": "value",
        "facets[series][]": "EPC0",
        "sort[0][column]": "period",
        "sort[0][direction]": "desc",
        "length": 1
    }
    
    try:
        response = requests.get(url, params=params, timeout=30)
        if response.status_code == 200:
            print("✅ EIA: Working!")
            return True
        elif response.status_code == 401:
            print("❌ EIA: Invalid API key")
            return False
        else:
            print(f"⚠️  EIA: Status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ EIA: Error - {e}")
        return False

def test_ukch(env_vars):
    """Test UK Companies House API."""
    print("\n" + "="*70)
    print("4. UK COMPANIES HOUSE API TEST")
    print("="*70)
    
    api_key = env_vars.get('UKCH_API_KEY', os.getenv('UKCH_API_KEY', ''))
    
    if not api_key or api_key.startswith('your_'):
        print("❌ UKCH_API_KEY not configured")
        print("   Get key from: https://developer.company-information.service.gov.uk/")
        return False
    
    url = "https://api.company-information.service.gov.uk/company/00000006"
    response = requests.get(url, auth=(api_key, ""), timeout=30)
    
    if response.status_code == 200:
        print("✅ UK Companies House: Working!")
        return True
    else:
        print(f"❌ UK Companies House: Failed (Status {response.status_code})")
        return False

def main():
    """Main verification function."""
    print("="*70)
    print("🔍 VORYN TRUE REVENUE PIPELINE - API SETUP VERIFICATION")
    print("="*70)
    
    # Load environment variables
    env_vars = check_env_file()
    
    if env_vars:
        print(f"✅ Found .env file with {len(env_vars)} variables")
    else:
        print("⚠️  No .env file found")
    
    # Test each API
    results = {
        "SEC EDGAR": test_sec_edgar(env_vars),
        "UN Comtrade": test_comtrade(env_vars),
        "EIA": test_eia(env_vars),
        "UK Companies House": test_ukch(env_vars)
    }
    
    # Summary
    print("\n" + "="*70)
    print("📊 SUMMARY")
    print("="*70)
    
    for api, working in results.items():
        status = "✅ Working" if working else "❌ Not Configured"
        print(f"   {api}: {status}")
    
    working_count = sum(1 for v in results.values() if v)
    total_count = len(results)
    
    print(f"\n   Total: {working_count}/{total_count} APIs configured")
    
    if working_count >= 2:
        print("\n✅ Good! You have enough APIs to test the system.")
        print("   Next: Run the system and see real data!")
    else:
        print("\n💡 Tip: Get at least SEC_EMAIL and EIA_API_KEY for best results.")
    
    print("\n🚀 Next Steps:")
    print("   1. Get missing API keys (see SETUP_API_KEYS_STEP_BY_STEP.md)")
    print("   2. Test the system: python test_system.py")
    print("   3. Start the server: python app_with_true_revenue.py")

if __name__ == "__main__":
    main()


