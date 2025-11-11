#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script for LEI (GLEIF) API
Tests endpoint structure - GLEIF has public API
"""

import os
import requests
import sys
from pathlib import Path

def test_lei_api():
    """Test GLEIF LEI API endpoint."""
    
    print("=" * 70)
    print("TESTING GLEIF LEI API")
    print("=" * 70)
    print()
    print("Note: GLEIF API is public - no API key needed")
    print()
    
    # GLEIF API v1 endpoint
    base_url = "https://api.gleif.org/api/v1"
    
    # Test different endpoints
    endpoints = [
        "/lei-records",
        "/lei-records?filter[lei]=2138001A2B3C4D5E6F7G8H",  # Sample LEI
        "/lei-records?page[size]=10"
    ]
    
    print("Testing GLEIF API endpoints...")
    print()
    
    for endpoint in endpoints:
        url = f"{base_url}{endpoint}"
        
        print(f"Testing: {url}")
        try:
            headers = {
                "Accept": "application/vnd.api+json"
            }
            
            r = requests.get(url, headers=headers, timeout=10)
            print(f"   Status: {r.status_code}")
            
            if r.status_code == 200:
                print("   ✅ SUCCESS: GLEIF API is accessible!")
                
                try:
                    data = r.json()
                    print(f"   Response structure: {list(data.keys())[:10]}")
                    
                    # Check for LEI data
                    if "data" in data:
                        records = data["data"]
                        print(f"   Records returned: {len(records)}")
                        if records:
                            print(f"   Sample LEI: {records[0].get('id', 'N/A')}")
                            attrs = records[0].get('attributes', {})
                            if attrs:
                                entity = attrs.get('entity', {})
                                if entity:
                                    name = entity.get('legalName', {})
                                    if isinstance(name, dict):
                                        print(f"   Sample company: {name.get('name', 'N/A')}")
                except:
                    print(f"   Response: {r.text[:200]}")
                
                return True
            elif r.status_code == 404:
                print("   ❌ Endpoint not found")
            elif r.status_code == 400:
                print("   ⚠️  Bad request - check parameters")
                print(f"   Response: {r.text[:200]}")
            else:
                print(f"   Response: {r.text[:200]}")
        except requests.exceptions.Timeout:
            print("   ⚠️  Timeout")
        except Exception as e:
            print(f"   Error: {e}")
        print()
    
    print("=" * 70)
    print("GLEIF API Documentation: https://www.gleif.org/en/meta/lei-api/")
    print("=" * 70)
    
    return False

if __name__ == "__main__":
    success = test_lei_api()
    sys.exit(0 if success else 1)



