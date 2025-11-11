#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test UN Comtrade API with subscription key using the documented endpoint format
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

def test_comtrade_api():
    """Test UN Comtrade API with subscription key."""
    
    api_key = os.getenv('COMTRADE_API_KEY', '')
    
    if not api_key or api_key.startswith('your_'):
        print("ERROR: COMTRADE_API_KEY not found in .env file")
        print("Make sure you replaced the placeholder with your actual subscription key")
        print("Format: COMTRADE_API_KEY=your_actual_subscription_key")
        return False
    
    print("=" * 70)
    print("TESTING UN COMTRADE API WITH SUBSCRIPTION KEY")
    print("=" * 70)
    print()
    print(f"Key found: {len(api_key)} characters")
    print()
    
    # Use documented endpoint format
    # https://comtradeapi.un.org/data/v1/get/{typeCode}/{freqCode}/{clCode}
    url = "https://comtradeapi.un.org/data/v1/get/C/A/HS"
    
    # Parameters according to documentation
    # Note: partnerCode omitted - API doesn't accept "all", omit to get all partners
    params = {
        "reporterCode": "566",  # Nigeria (M49 code)
        "period": "2022",
        "cmdCode": "2709",  # Crude petroleum oils
        "flowCode": "X",  # Exports
        "includeDesc": "true"
    }
    
    # UN Comtrade uses Ocp-Apim-Subscription-Key header
    headers = {
        "Ocp-Apim-Subscription-Key": api_key
    }
    
    print(f"URL: {url}")
    print(f"Testing with Ocp-Apim-Subscription-Key header...")
    print()
    
    try:
        response = requests.get(url, params=params, headers=headers, timeout=15)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print("SUCCESS: API key is working!")
            data = response.json()
            
            print("Response structure:", list(data.keys())[:10])
            
            if "dataset" in data:
                records = data["dataset"]
                print(f"Records returned: {len(records)}")
                if records:
                    print("Sample record keys:", list(records[0].keys())[:5])
                    print()
                    print("Sample record:")
                    sample = records[0]
                    print(f"  Reporter: {sample.get('reporterDesc', 'N/A')}")
                    print(f"  Partner: {sample.get('partnerDesc', 'N/A')}")
                    print(f"  Commodity: {sample.get('cmdDesc', 'N/A')}")
                    print(f"  Trade Value: ${float(sample.get('tradeValue', 0)):,.0f}")
                    print(f"  Year: {sample.get('period', 'N/A')}")
            else:
                print("Response data:", str(data)[:500])
            
            return True
        elif response.status_code == 401:
            print("ERROR: Unauthorized - Invalid subscription key")
            print("Make sure:")
            print("  1. Your subscription key is correct")
            print("  2. Your subscription is active")
            print("  3. The key is set correctly in .env file")
            return False
        elif response.status_code == 403:
            print("ERROR: Forbidden - Subscription may not have access to this endpoint")
            return False
        else:
            print(f"ERROR: Unexpected status {response.status_code}")
            print(f"Response: {response.text[:300]}")
            return False
            
    except requests.exceptions.Timeout:
        print("ERROR: Request timed out")
        return False
    except requests.exceptions.RequestException as e:
        print(f"ERROR: {e}")
        return False

if __name__ == "__main__":
    success = test_comtrade_api()
    sys.exit(0 if success else 1)

