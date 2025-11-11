#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script for AISHub API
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

def test_aishub_api():
    """Test AISHub API endpoint."""
    
    api_key = os.getenv('AISHUB_API_KEY', '')
    
    print("=" * 70)
    print("TESTING AISHUB API")
    print("=" * 70)
    print()
    
    if not api_key or api_key.startswith('your_'):
        print("⚠️  AISHUB_API_KEY not found in .env file")
        print("💡 Get API key from: https://www.aishub.net/api")
        print()
        print("Testing API endpoint structure without key...")
        print()
    else:
        print(f"API Key found: {len(api_key)} characters")
        print()
    
    # Test different possible endpoint formats
    base_urls = [
        "https://api.aishub.net",
        "https://www.aishub.net/api"
    ]
    
    endpoints = [
        "/api/v1/vessels",
        "/vessels",
        "/api/vessels",
        "/api/v1/data"
    ]
    
    auth_methods = [
        {"params": {"api_key": api_key}} if api_key else None,
        {"params": {"key": api_key}} if api_key else None,
        {"headers": {"X-API-Key": api_key}} if api_key else None,
        {"headers": {"Authorization": f"Bearer {api_key}"}} if api_key else None,
    ]
    
    print("Testing endpoint combinations...")
    print()
    
    for base_url in base_urls:
        for endpoint in endpoints:
            url = f"{base_url}{endpoint}"
            
            # Try without auth first to see response
            print(f"Testing: {url}")
            try:
                r = requests.get(url, timeout=10)
                print(f"   Status: {r.status_code}")
                
                if r.status_code == 200:
                    print("   ✅ SUCCESS: Endpoint accessible!")
                    print(f"   Response: {r.text[:200]}")
                    return True
                elif r.status_code == 401:
                    print("   ⚠️  Requires authentication")
                    if api_key:
                        # Try with auth
                        for method in auth_methods:
                            if method:
                                try:
                                    if "params" in method:
                                        r2 = requests.get(url, params=method["params"], timeout=10)
                                    else:
                                        r2 = requests.get(url, headers=method["headers"], timeout=10)
                                    print(f"   With auth: {r2.status_code}")
                                    if r2.status_code == 200:
                                        print("   ✅ SUCCESS: API key works!")
                                        return True
                                except:
                                    pass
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
    print("NOTE: AISHub API may require:")
    print("  1. API key from https://www.aishub.net/api")
    print("  2. Specific endpoint format (need to verify documentation)")
    print("  3. Different authentication method")
    print("=" * 70)
    
    return False

if __name__ == "__main__":
    success = test_aishub_api()
    sys.exit(0 if success else 1)



