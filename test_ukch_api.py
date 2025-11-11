#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script for UK Companies House API key
"""

import os
import requests
import sys

def test_ukch_api():
    """Test UK Companies House API key."""
    
    # Get API key from environment
    api_key = os.getenv('UKCH_API_KEY')
    
    if not api_key:
        print("ERROR: UKCH_API_KEY not found in environment")
        print("TIP: Set it with: export UKCH_API_KEY=your_key_here")
        print("   Or add it to your .env file")
        return False
    
    print(f"Testing UK Companies House API with key: {api_key[:10]}...")
    
    # Test API endpoint - Get company information
    # Using a known test company number
    test_company_number = "00000006"  # Test company number
    
    url = f"https://api.company-information.service.gov.uk/company/{test_company_number}"
    
    # UK Companies House uses HTTP Basic Auth
    # Username is your API key, password is blank
    response = requests.get(url, auth=(api_key, ""), timeout=10)
    
    print(f"   Status Code: {response.status_code}")
    
    if response.status_code == 200:
        print("   SUCCESS: API key is working!")
        data = response.json()
        company_name = data.get('company_name', 'N/A')
        print(f"   Company: {company_name}")
        print(f"   Company Number: {data.get('company_number', 'N/A')}")
        print(f"   Company Status: {data.get('company_status', 'N/A')}")
        return True
    elif response.status_code == 401:
        print("   ERROR: Unauthorized - Check your API key")
        print("   Make sure you're using HTTP Basic Auth correctly")
        print("   Format: username=API_KEY, password=empty")
    elif response.status_code == 403:
        print("   ERROR: Forbidden - API key may be invalid or insufficient permissions")
    else:
        print(f"   WARNING: Unexpected status: {response.status_code}")
        print(f"   Response: {response.text[:200]}")
    
    return False

if __name__ == "__main__":
    success = test_ukch_api()
    sys.exit(0 if success else 1)


