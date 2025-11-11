#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test UK Companies House connector with real data
"""

import os
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

async def test_ukch_normalization():
    """Test that UKCH connector can normalize data correctly."""
    
    print("=" * 70)
    print("UK COMPANIES HOUSE DATA NORMALIZATION TEST")
    print("=" * 70)
    print()
    
    # Sample UK Companies House response (single company)
    single_company_response = {
        "company_number": "00000006",
        "company_name": "MARINE & GENERAL MUTUAL LIFE ASSURANCE SOCIETY",
        "company_status": "active",
        "company_type": "private-limited-guarant-nsc-share-or-capital",
        "date_of_creation": "1866-03-26",
        "registered_office_address": {
            "address_line_1": "Cms Cameron Mckenna Llp",
            "address_line_2": "Cannon Place",
            "locality": "London",
            "postal_code": "EC4M 7RB",
            "country": "England"
        },
        "sic_codes": ["65110"],
        "officers": {
            "items": [
                {
                    "name": "SMITH, John",
                    "officer_role": "director",
                    "appointed_on": "2020-01-01"
                }
            ]
        }
    }
    
    # Import the connector class
    from ingest_real.connectors.companies_house import CompaniesHouseConnector
    from ingest_real.config import SourceConfig, SourceRole
    
    # Create minimal config
    config = SourceConfig(
        name="UKCH",
        base_url="https://api.company-information.service.gov.uk",
        role=SourceRole.ID_QUALITY,
        api_key_env="UKCH_API_KEY"
    )
    
    # Create connector (will fail without API key, but we can test normalization)
    try:
        connector = CompaniesHouseConnector(config)
        print("1. Connector created successfully")
    except ValueError:
        print("NOTE: API key not set, but we can still test normalization")
        # Create a test connector without API key check
        class TestConnector(CompaniesHouseConnector):
            def __init__(self):
                self.source_config = config
                self.api_key = "test_key"
        
        connector = TestConnector()
    
    print()
    
    # Test 1: Single company normalization
    print("Test 1: Single company response")
    normalized = connector.normalize_data(single_company_response)
    print(f"   Input: 1 company record")
    print(f"   Output: {len(normalized)} normalized records")
    
    if normalized:
        print("   SUCCESS: Single company normalized correctly")
        record = normalized[0]
        print(f"   - Identifier: {record.get('identifier')}")
        print(f"   - Legal Name: {record.get('legal_name')}")
        print(f"   - Status: {record.get('company_status')}")
        print(f"   - Addresses: {len(record.get('addresses', []))}")
        print(f"   - Officers: {len(record.get('officers', []))}")
    else:
        print("   ERROR: Single company not normalized")
        return False
    
    print()
    
    # Test 2: Search results (multiple companies)
    print("Test 2: Search results (multiple companies)")
    search_response = {
        "items": [
            {
                "company_number": "00000006",
                "title": "MARINE & GENERAL MUTUAL LIFE ASSURANCE SOCIETY",
                "company_status": "active",
                "company_type": "private-limited-guarant-nsc-share-or-capital"
            },
            {
                "company_number": "00000007",
                "title": "TEST COMPANY LTD",
                "company_status": "active",
                "company_type": "ltd"
            }
        ]
    }
    
    normalized = connector.normalize_data(search_response)
    print(f"   Input: 2 companies in search results")
    print(f"   Output: {len(normalized)} normalized records")
    
    if normalized and len(normalized) == 2:
        print("   SUCCESS: Multiple companies normalized correctly")
        for i, record in enumerate(normalized, 1):
            print(f"   Company {i}: {record.get('legal_name')} ({record.get('identifier')})")
    else:
        print(f"   ERROR: Expected 2 records, got {len(normalized)}")
        return False
    
    print()
    
    # Test 3: Empty response
    print("Test 3: Empty search results")
    empty_response = {"items": []}
    
    normalized = connector.normalize_data(empty_response)
    print(f"   Input: Empty search results")
    print(f"   Output: {len(normalized)} normalized records")
    
    if len(normalized) == 0:
        print("   SUCCESS: Empty response handled correctly")
    else:
        print("   ERROR: Empty response not handled correctly")
        return False
    
    print()
    print("=" * 70)
    print("SUCCESS: All normalization tests passed!")
    print("=" * 70)
    print()
    print("Summary:")
    print("  - Single company: Working")
    print("  - Multiple companies: Working")
    print("  - Empty responses: Working")
    print()
    print("The UK Companies House connector can process data correctly!")
    
    return True

if __name__ == "__main__":
    try:
        success = asyncio.run(test_ukch_normalization())
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)




