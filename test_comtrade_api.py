#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script for UN Comtrade API
Note: UN Comtrade may now require registration at https://comtradedeveloper.un.org/
"""

import os
import requests
import sys

def test_comtrade_public_api():
    """Test UN Comtrade public API (no key needed if still available)."""
    
    print("=" * 70)
    print("TESTING UN COMTRADE PUBLIC API")
    print("=" * 70)
    print()
    print("Note: UN Comtrade API structure may have changed.")
    print("The public API might now require registration.")
    print("Check: https://comtradedeveloper.un.org/")
    print()
    
    # Test public API endpoint
    url = "https://comtradeapi.un.org/public/v1/getDA"
    
    # Test with Nigeria crude oil exports (2022)
    params = {
        "type": "C",
        "freq": "A",  # Annual
        "px": "HS",  # Harmonized System
        "ps": "2022",  # Year
        "r": "566",  # Nigeria (numeric code)
        "p": "all",  # All partners
        "cc": "2709",  # Crude petroleum oils
        "flow": "X",  # Exports
        "fmt": "json"
    }
    
    print(f"Testing: {url}")
    print(f"Parameters: {params}")
    print()
    
    try:
        response = requests.get(url, params=params, timeout=15)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print("SUCCESS: Public API is working!")
            data = response.json()
            
            if "dataset" in data:
                records = data["dataset"]
                print(f"Records returned: {len(records)}")
                if records:
                    print("Sample record keys:", list(records[0].keys())[:5])
                    return True
            else:
                print("Response structure:", list(data.keys())[:10])
                return True
        elif response.status_code == 404:
            print("ERROR: Endpoint not found (404)")
            print("The API structure may have changed.")
            print("Response:", response.text[:200])
            print()
            print("SOLUTION: UN Comtrade may now require registration.")
            print("1. Visit: https://comtradedeveloper.un.org/")
            print("2. Sign up for a free account")
            print("3. Get an API key")
            print("4. Set COMTRADE_API_KEY in your .env file")
            return False
        elif response.status_code == 401 or response.status_code == 403:
            print("ERROR: Authentication required")
            print("The API now requires registration and an API key.")
            print()
            print("SOLUTION:")
            print("1. Visit: https://comtradedeveloper.un.org/")
            print("2. Sign up and get an API key")
            print("3. Add COMTRADE_API_KEY to your .env file")
            return False
        else:
            print(f"ERROR: Unexpected status {response.status_code}")
            print(f"Response: {response.text[:200]}")
            return False
            
    except requests.exceptions.Timeout:
        print("ERROR: Request timed out")
        print("The API might be slow or unavailable.")
        return False
    except requests.exceptions.RequestException as e:
        print(f"ERROR: {e}")
        return False

def test_comtrade_with_key():
    """Test UN Comtrade API with API key (if available)."""
    
    api_key = os.getenv('COMTRADE_API_KEY')
    
    if not api_key or api_key.startswith('your_'):
        print("NOTE: COMTRADE_API_KEY not set")
        print("The connector can work without a key if public API is available,")
        print("but registration may be required now.")
        return False
    
    print()
    print("=" * 70)
    print("TESTING WITH API KEY")
    print("=" * 70)
    print()
    
    # Try different authentication methods
    url = "https://comtradeapi.un.org/public/v1/getDA"
    params = {
        "type": "C",
        "freq": "A",
        "px": "HS",
        "ps": "2022",
        "r": "566",
        "p": "all",
        "cc": "2709",
        "flow": "X",
        "fmt": "json"
    }
    
    methods = [
        {"name": "API key in header", "headers": {"Authorization": f"Bearer {api_key}"}},
        {"name": "API key in header", "headers": {"API-Key": api_key}},
        {"name": "API key in query", "params": {**params, "subscription-key": api_key}},
    ]
    
    for method in methods:
        print(f"Trying: {method['name']}...")
        try:
            if "headers" in method:
                r = requests.get(url, params=params, headers=method["headers"], timeout=10)
            else:
                r = requests.get(url, params=method["params"], timeout=10)
            
            print(f"   Status: {r.status_code}")
            if r.status_code == 200:
                print("   SUCCESS: API key works!")
                return True
        except Exception as e:
            print(f"   Error: {e}")
    
    return False

if __name__ == "__main__":
    print("=" * 70)
    print("UN COMTRADE API TEST")
    print("=" * 70)
    print()
    
    # First try public API
    public_works = test_comtrade_public_api()
    
    # Then try with API key if available
    if not public_works:
        key_works = test_comtrade_with_key()
        if key_works:
            sys.exit(0)
    
    print()
    print("=" * 70)
    if public_works:
        print("SUCCESS: Public API is working!")
    else:
        print("NOTE: Public API may require registration now.")
        print("Check the connector code - it should work once you have an API key.")
    print("=" * 70)
    
    sys.exit(0 if public_works else 1)


