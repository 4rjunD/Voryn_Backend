#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script for EIA API key
"""

import os
import requests
import sys

def test_eia_api():
    """Test EIA API key."""
    
    # Get API key from environment
    api_key = os.getenv('EIA_API_KEY')
    
    if not api_key:
        print("ERROR: EIA_API_KEY not found in environment")
        print("TIP: Set it with: export EIA_API_KEY=your_key_here")
        print("   Or add it to your .env file")
        return False
    
    print(f"Testing EIA API with key: {api_key[:10]}...")
    
    # Test API endpoint - Get petroleum data
    # EIA API v2 endpoint for WTI crude oil prices
    url = "https://api.eia.gov/v2/petroleum/pri/spt/data/"
    
    params = {
        "api_key": api_key,
        "frequency": "daily",
        "data[0]": "value",
        "facets[series][]": "PET.RWTC.D",  # WTI Cushing, OK
        "sort[0][column]": "period",
        "sort[0][direction]": "desc",
        "length": 1
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        print(f"   Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print("   SUCCESS: API key is working!")
            data = response.json()
            
            if 'response' in data:
                total = data['response'].get('total', 0)
                records = data['response'].get('data', [])
                
                if records:
                    print(f"   Sample data retrieved: {len(records)} record(s)")
                    print(f"   Latest value: {records[0]}")
                    return True
                elif total == "0" or total == 0:
                    print("   NOTE: API key works but no data for this series/endpoint")
                    print("   This is OK - the API key is valid and working!")
                    print("   The connector will need correct series IDs for actual data")
                    return True  # API key works, that's what we're testing
                else:
                    print(f"   Total available: {total} records")
                    return True
            else:
                print("   WARNING: Unexpected response format")
                print(f"   Response: {response.text[:200]}")
            return True
        elif response.status_code == 401:
            print("   ERROR: Unauthorized - Check your API key")
        elif response.status_code == 403:
            print("   ERROR: Forbidden - API key may be invalid or rate limited")
        elif response.status_code == 429:
            print("   WARNING: Rate limited - Too many requests. Wait a bit and try again.")
        else:
            print(f"   WARNING: Unexpected status: {response.status_code}")
            print(f"   Response: {response.text[:200]}")
            
    except requests.exceptions.RequestException as e:
        print(f"   ERROR: {e}")
    
    return False

if __name__ == "__main__":
    success = test_eia_api()
    sys.exit(0 if success else 1)


