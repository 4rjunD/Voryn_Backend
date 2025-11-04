#!/usr/bin/env python3
"""Quick test of SEC EDGAR API"""
import requests
import os

email = os.getenv('SEC_EMAIL', 'test@example.com')
print(f"Testing with email: {email}")

# Test the exact URL format
url = "https://data.sec.gov/api/xbrl/companyfacts/CIK0000034088.json"
headers = {
    "User-Agent": f"Voryn TRUE Revenue Pipeline {email}",
    "Accept": "application/json"
}

print(f"\nURL: {url}")
print(f"User-Agent: {headers['User-Agent']}\n")

try:
    response = requests.get(url, headers=headers, timeout=30)
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        print("✅ SUCCESS!")
        data = response.json()
        if 'entityName' in data:
            print(f"Company: {data['entityName']}")
    else:
        print(f"❌ Failed: {response.status_code}")
        print(f"Response: {response.text[:500]}")
except Exception as e:
    print(f"❌ Error: {e}")


