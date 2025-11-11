#!/usr/bin/env python3
"""
Test script for EIA Connector implementation
Tests the actual connector class to ensure it works correctly
"""

import os
import asyncio
import sys
from pathlib import Path

# Add parent directory to path to import modules
sys.path.insert(0, str(Path(__file__).parent))

from ingest_real.config import get_source_registry
from ingest_real.connectors.eia import EIAConnector

async def test_eia_connector():
    """Test EIA Connector with actual API."""
    
    # Get API key from environment
    api_key = os.getenv('EIA_API_KEY')
    
    if not api_key:
        print("❌ EIA_API_KEY not found in environment")
        print("💡 Set it with: export EIA_API_KEY=your_key_here")
        print("   Or add it to your .env file")
        return False
    
    print(f"🔑 Testing EIA Connector with key: {api_key[:10]}...")
    print()
    
    try:
        # Get source config
        source_registry = get_source_registry()
        eia_config = source_registry.get_source("EIA")
        
        if not eia_config:
            print("❌ EIA source not found in registry")
            return False
        
        # Create connector
        connector = EIAConnector(eia_config)
        print("✅ Connector created successfully")
        print()
        
        # Test 1: Fetch a single series (WTI Crude)
        print("📊 Test 1: Fetching WTI Crude Oil prices (PET.RWTC.D)...")
        result = await connector._fetch_series(
            series_id="PET.RWTC.D",
            start_date="2024-01",
            end_date="2024-12"
        )
        
        if result.success:
            print(f"   ✅ Success! Retrieved {len(result.data)} records")
            if result.data:
                # Show first record
                first_record = result.data[0]
                print(f"   📅 Latest record: {first_record.get('date')}")
                print(f"   💰 Value: ${first_record.get('value'):.2f} {first_record.get('unit')}")
                print(f"   🏷️  Series ID: {first_record.get('series_id')}")
        else:
            print(f"   ❌ Failed: {result.error}")
            return False
        
        print()
        
        # Test 2: Fetch multiple series
        print("📊 Test 2: Fetching multiple series...")
        result = await connector.fetch_data(
            series_ids=["PET.RWTC.D", "PET.RBRTE.D"],  # WTI and Brent
            start_date="2024-01",
            end_date="2024-12"
        )
        
        if result.success:
            print(f"   ✅ Success! Retrieved {len(result.data)} total records")
            print(f"   📊 Series count: {result.metadata.get('series_count', 0)}")
            print(f"   ✅ Successful series: {result.metadata.get('successful_series', 0)}")
        else:
            print(f"   ❌ Failed: {result.error}")
            return False
        
        print()
        
        # Test 3: Get current prices
        print("📊 Test 3: Getting current prices...")
        result = await connector.get_current_prices()
        
        if result.success:
            print(f"   ✅ Success! Retrieved {len(result.data)} records")
            if result.data:
                # Group by series
                from collections import defaultdict
                by_series = defaultdict(list)
                for record in result.data:
                    by_series[record.get('series_id')].append(record)
                
                print(f"   📊 Series retrieved: {len(by_series)}")
                for series_id, records in list(by_series.items())[:3]:  # Show first 3
                    latest = max(records, key=lambda x: x.get('date', ''))
                    print(f"      - {series_id}: ${latest.get('value'):.2f} ({latest.get('date')})")
        else:
            print(f"   ❌ Failed: {result.error}")
            return False
        
        print()
        print("=" * 70)
        print("✅ All EIA Connector tests passed!")
        print("=" * 70)
        return True
        
    except Exception as e:
        print(f"❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("=" * 70)
    print("EIA CONNECTOR TEST")
    print("=" * 70)
    print()
    
    success = asyncio.run(test_eia_connector())
    sys.exit(0 if success else 1)




