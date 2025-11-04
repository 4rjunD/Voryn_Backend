#!/usr/bin/env python3
"""
Test script for SEC EDGAR API - Fixed Version
"""

import os
import requests
import sys

def test_sec_edgar():
    """Test SEC EDGAR API with correct URL format."""
    
    email = os.getenv('SEC_EMAIL', 'test@example.com')
    
    print("=" * 70)
    print("SEC EDGAR API TEST - FIXED")
    print("=" * 70)
    print()
    print(f"📧 Using email: {email}")
    print()
    
    # Test 1: Company Facts API (Correct URL)
    test_cik = "0000034088"  # ExxonMobil
    
    url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{test_cik}.json"
    
    headers = {
        "User-Agent": f"Voryn TRUE Revenue Pipeline {email}",
        "Accept": "application/json"
    }
    
    print(f"📊 Test 1: Company Facts API")
    print(f"   URL: {url}")
    print(f"   Headers: {headers['User-Agent']}")
    print()
    
    try:
        response = requests.get(url, headers=headers, timeout=30)
        print(f"   Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print("   ✅ SUCCESS! API is working!")
            data = response.json()
            
            # Check for company info
            if 'entityName' in data:
                print(f"   Company: {data['entityName']}")
                print(f"   CIK: {data.get('cik', 'N/A')}")
            
            # Check for revenue
            facts = data.get('facts', {})
            us_gaap = facts.get('us-gaap', {})
            
            revenue_found = False
            for concept in ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'SalesRevenueNet']:
                if concept in us_gaap:
                    revenue_found = True
                    print(f"   ✅ Found revenue concept: {concept}")
                    units = us_gaap[concept].get('units', {})
                    for unit, data_list in units.items():
                        if "USD" in unit and data_list:
                            latest = data_list[-1]
                            value = latest.get('val', 0)
                            end = latest.get('end', 'N/A')
                            print(f"      Latest: ${float(value):,.0f} (as of {end})")
                    break
            
            if not revenue_found:
                print("   ⚠️  No revenue concepts found")
            
            return True
            
        elif response.status_code == 403:
            print("   ❌ 403 Forbidden")
            print("   Possible causes:")
            print("      - User-Agent header missing or incorrect")
            print("      - SEC blocking the request")
            print("      - Rate limiting")
            print(f"   Response: {response.text[:200]}")
        elif response.status_code == 429:
            print("   ⚠️  429 Too Many Requests")
            print("   SEC rate limit exceeded. Wait a bit and try again.")
        else:
            print(f"   ❌ Error: {response.status_code}")
            print(f"   Response: {response.text[:300]}")
            
    except requests.exceptions.RequestException as e:
        print(f"   ❌ Request failed: {e}")
    
    return False

def test_company_tickers():
    """Test company tickers endpoint."""
    email = os.getenv('SEC_EMAIL', 'test@example.com')
    
    print()
    print(f"📄 Test 2: Company Tickers")
    url = "https://www.sec.gov/files/company_tickers.json"
    
    headers = {
        "User-Agent": f"Voryn TRUE Revenue Pipeline {email}",
        "Accept": "application/json"
    }
    
    print(f"   URL: {url}")
    
    try:
        response = requests.get(url, headers=headers, timeout=30)
        print(f"   Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print("   ✅ SUCCESS!")
            data = response.json()
            print(f"   Found {len(data)} companies")
            return True
        else:
            print(f"   ❌ Error: {response.status_code}")
            
    except Exception as e:
        print(f"   ❌ Request failed: {e}")
    
    return False

if __name__ == "__main__":
    result1 = test_sec_edgar()
    result2 = test_company_tickers()
    
    print()
    print("=" * 70)
    if result1:
        print("✅ SEC EDGAR API is working correctly!")
        print()
        print("💡 The connector should now work properly.")
    else:
        print("❌ SEC EDGAR API test failed")
        print()
        print("🔧 Troubleshooting:")
        print("   1. Make sure SEC_EMAIL is set in .env file")
        print("   2. Check your internet connection")
        print("   3. Verify the URL format is correct")
        print("   4. SEC may be rate limiting - wait a few seconds")
    
    sys.exit(0 if result1 else 1)


