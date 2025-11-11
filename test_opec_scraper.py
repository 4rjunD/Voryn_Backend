#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script for OPEC scraper
"""

import asyncio
import sys
from ingest_real.config import get_source_registry
from ingest_real.connectors.opec import OPECConnector

async def test_opec_scraper():
    """Test OPEC scraper."""
    print("=" * 70)
    print("TESTING OPEC SCRAPER")
    print("=" * 70)
    print()
    
    try:
        registry = get_source_registry()
        config = registry.get_source('OPEC')
        
        if not config:
            print("❌ OPEC source not found in config")
            return False
        
        print(f"✅ Found OPEC config: {config.name}")
        print(f"   Base URL: {config.base_url}")
        print(f"   Rate Limit: {config.rate_limit} req/sec")
        print()
        
        # Create connector
        connector = OPECConnector(config)
        print("✅ OPEC connector created")
        print()
        
        # Test 1: Try to fetch MOMR report
        print("Test 1: Fetching MOMR report...")
        result = await connector.fetch_data(report_type="MOMR")
        
        if result.success:
            print("✅ Successfully fetched MOMR data!")
            if isinstance(result.data, dict):
                if "pdf_url" in result.data:
                    print(f"   Found PDF: {result.data['pdf_url']}")
                if "pdf_data" in result.data:
                    print(f"   PDF size: {len(result.data['pdf_data'])} bytes")
            print(f"   Metadata: {result.metadata}")
        else:
            print(f"⚠️  Could not fetch MOMR: {result.error}")
        print()
        
        # Test 2: Try to scrape data tables
        print("Test 2: Scraping data tables...")
        result2 = await connector.fetch_data(report_type="data")
        
        if result2.success:
            print("✅ Successfully scraped data tables!")
            if isinstance(result2.data, list):
                print(f"   Records found: {len(result2.data)}")
                if result2.data:
                    print(f"   Sample record keys: {list(result2.data[0].keys())[:5]}")
        else:
            print(f"⚠️  Could not scrape tables: {result2.error}")
        print()
        
        # Test 3: Normalize data
        print("Test 3: Testing normalization...")
        if result2.success and result2.data:
            normalized = connector.normalize_data(result2.data)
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
    success = asyncio.run(test_opec_scraper())
    sys.exit(0 if success else 1)



