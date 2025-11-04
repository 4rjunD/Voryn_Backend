#!/usr/bin/env python3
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
        print("❌ EIA_API_KEY not found in environment")
        print("💡 Set it with: export EIA_API_KEY=your_key_here")
        print("   Or add it to your .env file")
        return False
    
    print(f"🔑 Testing EIA API with key: {api_key[:10]}...")
    
    # Test API endpoint - Get petroleum data
    # EIA API v2 endpoint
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
        response = requests.get(url, params=params, timeout=10)
        print(f"   Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print("   ✅ API key is working!")
            data = response.json()
            
            if 'response' in data and 'data' in data['response']:
                records = data['response']['data']
                if records:
                    print(f"   Sample data retrieved: {len(records)} record(s)")
                    print(f"   Latest value: {records[0]}")
                else:
                    print("   ⚠️  API key works but no data returned")
            else:
                print("   ⚠️  Unexpected response format")
                print(f"   Response: {response.text[:200]}")
            return True
        elif response.status_code == 401:
            print("   ❌ Unauthorized - Check your API key")
        elif response.status_code == 403:
            print("   ❌ Forbidden - API key may be invalid or rate limited")
        elif response.status_code == 429:
            print("   ⚠️  Rate limited - Too many requests. Wait a bit and try again.")
        else:
            print(f"   ⚠️  Unexpected status: {response.status_code}")
            print(f"   Response: {response.text[:200]}")
            
    except requests.exceptions.RequestException as e:
        print(f"   ❌ Error: {e}")
    
    return False

if __name__ == "__main__":
    success = test_eia_api()
    sys.exit(0 if success else 1)


