#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script for JODI scraper
"""

import asyncio
import sys
from ingest_real.config import get_source_registry
from ingest_real.connectors.jodi import JODIConnector

async def test_jodi_scraper():
    """Test JODI scraper."""
    print("=" * 70)
    print("TESTING JODI SCRAPER")
    print("=" * 70)
    print()
    
    try:
        registry = get_source_registry()
        config = registry.get_source('JODI')
        
        if not config:
            print("❌ JODI source not found in config")
            return False
        
        print(f"✅ Found JODI config: {config.name}")
        print(f"   Base URL: {config.base_url}")
        print(f"   Rate Limit: {config.rate_limit} req/sec")
        print()
        
        # Create connector
        connector = JODIConnector(config)
        print("✅ JODI connector created")
        print()
        
        # Test 1: Try to fetch data for Nigeria
        print("Test 1: Fetching data for Nigeria (NGA)...")
        result = await connector.fetch_data(country="NGA", start_date="2023-01", end_date="2024-12")
        
        if result.success:
            print("✅ Successfully fetched JODI data!")
            if isinstance(result.data, list):
                print(f"   Records found: {len(result.data)}")
                if result.data:
                    print(f"   Sample record keys: {list(result.data[0].keys())[:5]}")
            elif isinstance(result.data, dict):
                print(f"   Data keys: {list(result.data.keys())[:5]}")
            print(f"   Metadata: {result.metadata}")
        else:
            print(f"⚠️  Could not fetch data: {result.error}")
        print()
        
        # Test 2: Try API endpoint
        print("Test 2: Testing API endpoint...")
        result2 = await connector._try_api_endpoint("NGA", "2023-01", "2024-12", "oil")
        
        if result2.success:
            print("✅ API endpoint accessible!")
            print(f"   Metadata: {result2.metadata}")
        else:
            print(f"⚠️  API endpoint not accessible: {result2.error}")
        print()
        
        # Test 3: Normalize data
        print("Test 3: Testing normalization...")
        if result.success and result.data:
            normalized = connector.normalize_data(result.data)
            print(f"✅ Normalized {len(normalized)} records")
            if normalized:
                print(f"   Sample normalized record: {list(normalized[0].keys())[:5]}")
        else:
            print("⚠️  No data to normalize")
        print()
        
        # Cleanup
        await connector.close()
        print("✅ Connector closed")
        
        return True
    
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_jodi_scraper())
    sys.exit(0 if success else 1)



