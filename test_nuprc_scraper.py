#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script for NUPRC scraper
"""

import asyncio
import sys
from ingest_real.config import get_source_registry
from ingest_real.connectors.nuprc import NUPRCConnector

async def test_nuprc_scraper():
    """Test NUPRC scraper."""
    print("=" * 70)
    print("TESTING NUPRC SCRAPER")
    print("=" * 70)
    print()
    
    try:
        registry = get_source_registry()
        config = registry.get_source('NUPRC')
        
        if not config:
            print("❌ NUPRC source not found in config")
            return False
        
        print(f"✅ Found NUPRC config: {config.name}")
        print(f"   Base URL: {config.base_url}")
        print(f"   Rate Limit: {config.rate_limit} req/sec")
        print()
        
        # Create connector
        connector = NUPRCConnector(config)
        print("✅ NUPRC connector created")
        print()
        
        # Test 1: Try to fetch production data
        print("Test 1: Fetching production data...")
        result = await connector.fetch_data(
            report_type="monthly_production",
            start_date="2023-01",
            end_date="2024-12"
        )
        
        if result.success:
            print("✅ Successfully fetched NUPRC data!")
            if isinstance(result.data, list):
                print(f"   Records found: {len(result.data)}")
                if result.data:
                    print(f"   Sample record keys: {list(result.data[0].keys())[:5]}")
            elif isinstance(result.data, dict):
                if "pdf_url" in result.data:
                    print(f"   Found PDF: {result.data['pdf_url']}")
                print(f"   Data keys: {list(result.data.keys())[:5]}")
            print(f"   Metadata: {result.metadata}")
        else:
            print(f"⚠️  Could not fetch data: {result.error}")
        print()
        
        # Test 2: Try to fetch export data
        print("Test 2: Fetching export data...")
        result2 = await connector.fetch_data(
            report_type="exports",
            start_date="2023-01",
            end_date="2024-12"
        )
        
        if result2.success:
            print("✅ Successfully fetched export data!")
            if isinstance(result2.data, list):
                print(f"   Records found: {len(result2.data)}")
        else:
            print(f"⚠️  Could not fetch export data: {result2.error}")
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
    success = asyncio.run(test_nuprc_scraper())
    sys.exit(0 if success else 1)



