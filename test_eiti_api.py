#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script for EITI API
Tests endpoint structure and authentication
"""

import os
import requests
import sys
from pathlib import Path

# Load .env file
env_file = Path('.env')
if env_file.exists():
    with open(env_file, 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                value = value.strip().strip('"').strip("'")
                os.environ[key.strip()] = value

def test_eiti_api():
    """Test EITI API endpoint."""
    
    print("=" * 70)
    print("TESTING EITI API")
    print("=" * 70)
    print()
    
    # Test different possible endpoint formats
    base_urls = [
        "https://api.eiti.org/api/v2",
        "https://eiti.org/api",
        "https://data.eiti.org/api"
    ]
    
    endpoints = [
        "/payments",
        "/api/payments",
        "/v2/payments",
        "/data/payments"
    ]
    
    print("Testing endpoint combinations...")
    print()
    
    for base_url in base_urls:
        for endpoint in endpoints:
            url = f"{base_url}{endpoint}"
            
            print(f"Testing: {url}")
            try:
                # Try with basic parameters
                params = {
                    "country": "NGA",  # Nigeria
                    "format": "json",
                    "limit": 10
                }
                
                r = requests.get(url, params=params, timeout=10)
                print(f"   Status: {r.status_code}")
                
                if r.status_code == 200:
                    print("   ✅ SUCCESS: Endpoint accessible!")
                    data = r.json()
                    print(f"   Response keys: {list(data.keys())[:10]}")
                    if "results" in data or "data" in data:
                        print("   ✅ Data structure looks correct!")
                    return True
                elif r.status_code == 401:
                    print("   ⚠️  Requires authentication")
                elif r.status_code == 404:
                    print("   ❌ Endpoint not found")
                else:
                    print(f"   Response: {r.text[:200]}")
            except requests.exceptions.Timeout:
                print("   ⚠️  Timeout")
            except Exception as e:
                print(f"   Error: {e}")
            print()
    
    print("=" * 70)
    print("NOTE: EITI API may:")
    print("  1. Use different base URL structure")
    print("  2. Require authentication (check documentation)")
    print("  3. Have different endpoint paths")
    print("  4. Use data download format instead of API")
    print()
    print("Check: https://eiti.org/data for actual API structure")
    print("=" * 70)
    
    return False

if __name__ == "__main__":
    success = test_eiti_api()
    sys.exit(0 if success else 1)



