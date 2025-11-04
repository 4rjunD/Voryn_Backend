#!/usr/bin/env python3
"""
Test script for SEC EDGAR API (no API key needed!)
"""

import os
import requests
import sys

def test_sec_edgar():
    """Test SEC EDGAR API access (no API key required, just email identification)."""
    
    # Get email from environment (used in User-Agent header)
    email = os.getenv('SEC_EMAIL')
    
    if not email:
        print("⚠️  SEC_EMAIL not found in environment")
        print("💡 SEC EDGAR doesn't require an API key, but needs email identification")
        print("   Set it with: export SEC_EMAIL=your_email@company.com")
        print("   Or add it to your .env file")
        print()
        print("   SEC requires you to identify yourself with a User-Agent header")
        print("   containing your email address.")
        return False
    
    print(f"🔑 Testing SEC EDGAR API with email: {email}")
    print("   Note: SEC EDGAR does NOT require an API key!")
    print()
    
    # SEC EDGAR API endpoints (from the documentation)
    base_url = "https://data.sec.gov"
    
    # Test 1: Get company facts (ExxonMobil CIK: 0000034088)
    test_cik = "0000034088"  # ExxonMobil Corporation
    
    url = f"{base_url}/api/xbrl/companyfacts/CIK{test_cik}.json"
    
    # SEC requires User-Agent header with email identification
    headers = {
        "User-Agent": f"Voryn TRUE Revenue Pipeline {email}",
        "Accept": "application/json"
    }
    
    print(f"📊 Testing Company Facts API...")
    print(f"   URL: {url}")
    print(f"   Company: ExxonMobil Corporation (CIK: {test_cik})")
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        print(f"   Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print("   ✅ API is working!")
            data = response.json()
            
            # Check if we got company data
            if 'entityName' in data:
                entity_name = data['entityName']
                cik = data.get('cik', 'N/A')
                print(f"   Company: {entity_name}")
                print(f"   CIK: {cik}")
            
            # Check for revenue data
            facts = data.get('facts', {})
            us_gaap = facts.get('us-gaap', {})
            
            revenue_concepts = [
                "Revenues",
                "RevenueFromContractWithCustomerExcludingAssessedTax",
                "SalesRevenueNet"
            ]
            
            revenue_found = False
            for concept in revenue_concepts:
                if concept in us_gaap:
                    revenue_found = True
                    concept_data = us_gaap[concept]
                    units = concept_data.get('units', {})
                    print(f"   ✅ Found revenue concept: {concept}")
                    
                    # Show sample revenue values
                    for unit, data_list in units.items():
                        if "USD" in unit and data_list:
                            latest = data_list[-1] if isinstance(data_list, list) else None
                            if latest:
                                value = latest.get('val', 0)
                                end_date = latest.get('end', 'N/A')
                                print(f"      Latest revenue ({end_date}): ${float(value):,.0f}")
                    break
            
            if not revenue_found:
                print("   ⚠️  No revenue concepts found in this response")
            
            return True
            
        elif response.status_code == 403:
            print("   ❌ Forbidden - Check your User-Agent header")
            print("   Make sure it includes your email address")
        elif response.status_code == 429:
            print("   ⚠️  Rate limited - Too many requests")
            print("   SEC allows 10 requests per second")
        else:
            print(f"   ⚠️  Unexpected status: {response.status_code}")
            print(f"   Response: {response.text[:200]}")
            
    except requests.exceptions.RequestException as e:
        print(f"   ❌ Error: {e}")
    
    return False

def test_sec_submissions():
    """Test SEC Submissions API."""
    email = os.getenv('SEC_EMAIL')
    if not email:
        return False
    
    print(f"\n📄 Testing Submissions API...")
    
    base_url = "https://data.sec.gov"
    test_cik = "0000034088"  # ExxonMobil
    
    url = f"{base_url}/submissions/CIK{test_cik}.json"
    
    headers = {
        "User-Agent": f"Voryn TRUE Revenue Pipeline {email}",
        "Accept": "application/json"
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            name = data.get('name', 'N/A')
            tickers = data.get('tickers', [])
            print(f"   ✅ Submissions API working!")
            print(f"   Company: {name}")
            print(f"   Tickers: {', '.join(tickers) if tickers else 'N/A'}")
            return True
        else:
            print(f"   ⚠️  Status: {response.status_code}")
            
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    return False

if __name__ == "__main__":
    print("=" * 70)
    print("SEC EDGAR API TEST")
    print("=" * 70)
    print()
    print("📝 Important: SEC EDGAR does NOT require an API key!")
    print("   You just need to provide your email in the User-Agent header.")
    print()
    
    result1 = test_sec_edgar()
    result2 = test_sec_submissions()
    
    print()
    print("=" * 70)
    if result1 or result2:
        print("✅ SEC EDGAR API is working!")
        print()
        print("💡 Next steps:")
        print("   1. Add SEC_EMAIL to your .env file")
        print("   2. Restart your server")
        print("   3. The system will automatically use your email for identification")
    else:
        print("❌ SEC EDGAR API test failed")
        print()
        print("💡 To fix:")
        print("   1. Set SEC_EMAIL environment variable")
        print("   2. Make sure your email is valid")
        print("   3. Check SEC rate limits (10 requests/second)")
    
    sys.exit(0 if (result1 or result2) else 1)


