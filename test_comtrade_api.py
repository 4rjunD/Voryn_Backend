#!/usr/bin/env python3
"""
Test script for UN Comtrade API key
"""

import os
import requests
import sys

def test_comtrade_api():
    """Test UN Comtrade API key."""
    
    # Get API key from environment
    api_key = os.getenv('COMTRADE_API_KEY')
    
    if not api_key:
        print("❌ COMTRADE_API_KEY not found in environment")
        print("💡 Set it with: export COMTRADE_API_KEY=your_key_here")
        print("   Or add it to your .env file")
        return False
    
    print(f"🔑 Testing UN Comtrade API with key: {api_key[:10]}...")
    
    # Test API endpoint
    # Note: UN Comtrade API structure may vary
    # Check their documentation for the exact endpoint format
    url = "https://comtrade.un.org/api/v1/odata/Codelists"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        # Or it might be:
        # "API-Key": api_key,
        # Or in query params:
    }
    
    # Try different authentication methods
    methods = [
        {"params": {"api_key": api_key}},
        {"headers": {"Authorization": f"Bearer {api_key}"}},
        {"headers": {"API-Key": api_key}},
    ]
    
    for i, method in enumerate(methods, 1):
        print(f"\n🔄 Trying method {i}...")
        try:
            if "params" in method:
                response = requests.get(url, params=method["params"], timeout=10)
            else:
                response = requests.get(url, headers=method["headers"], timeout=10)
            
            print(f"   Status Code: {response.status_code}")
            
            if response.status_code == 200:
                print("   ✅ API key is working!")
                print(f"   Response: {response.text[:200]}...")
                return True
            elif response.status_code == 401:
                print("   ❌ Unauthorized - Check your API key")
            elif response.status_code == 403:
                print("   ❌ Forbidden - API key may be invalid")
            else:
                print(f"   ⚠️  Unexpected status: {response.status_code}")
                print(f"   Response: {response.text[:200]}")
                
        except requests.exceptions.RequestException as e:
            print(f"   ❌ Error: {e}")
    
    print("\n💡 TIP: Check the UN Comtrade API documentation for the correct authentication method:")
    print("   https://unstats.un.org/wiki/display/comtrade/API")
    
    return False

if __name__ == "__main__":
    success = test_comtrade_api()
    sys.exit(0 if success else 1)


