#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test all connectors individually one by one
"""

import os
import sys
import asyncio
from pathlib import Path

# Load .env
env_file = Path('.env')
if env_file.exists():
    with open(env_file, 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                value = value.strip().strip('"').strip("'")
                os.environ[key.strip()] = value

from ingest_real.config import get_source_registry
from ingest_real.connectors.eia import EIAConnector
from ingest_real.connectors.companies_house import CompaniesHouseConnector
from ingest_real.connectors.comtrade import ComtradeConnector
from ingest_real.connectors.sec_edgar import SECEdgarConnector
from ingest_real.connectors.lei_gleif import LEIConnector

async def test_connector(name, connector_class, test_func):
    """Test a single connector."""
    print(f"\n{'='*70}")
    print(f"Testing {name}")
    print(f"{'='*70}")
    
    try:
        registry = get_source_registry()
        config = registry.get_source(name)
        
        if not config:
            print(f"❌ Config not found for {name}")
            return False
        
        connector = connector_class(config)
        success = await test_func(connector)
        await connector.close()
        
        print(f"\n{'='*70}")
        print(f"{name}: {'✅ PASS' if success else '❌ FAIL'}")
        print(f"{'='*70}")
        
        return success
    except Exception as e:
        print(f"❌ Exception: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_eia(connector):
    """Test EIA connector."""
    result = await connector.fetch_data(
        series_ids=['PET.RWTC.D'],
        start_date='2024-01',
        end_date='2024-12'
    )
    print(f"Success: {result.success}")
    print(f"Records: {len(result.data) if result.data else 0}")
    return result.success and result.data and len(result.data) > 0

async def test_ukch(connector):
    """Test UK Companies House connector."""
    result = await connector.fetch_data(search_term="Shell")
    print(f"Success: {result.success}")
    print(f"Records: {len(result.data) if result.data else 0}")
    return result.success

async def test_comtrade(connector):
    """Test UN Comtrade connector."""
    result = await connector.fetch_data(
        reporter_codes=["566"],  # Nigeria
        commodity_codes=["2709"],  # Crude oil
        trade_flow="X",  # Exports
        start_year=2022,
        end_year=2022
    )
    print(f"Success: {result.success}")
    print(f"Records: {len(result.data) if result.data else 0}")
    return result.success

async def test_sec_edgar(connector):
    """Test SEC EDGAR connector."""
    cik = await connector.get_cik_by_ticker("XOM")
    if not cik:
        print("❌ Could not find CIK for XOM")
        return False
    
    print(f"✅ Found CIK: {cik}")
    
    result = await connector.fetch_data(
        company_ticker="XOM",
        form_types=["10-K"],
        start_date="2022-01-01",
        end_date="2023-12-31"
    )
    print(f"Success: {result.success}")
    print(f"Records: {len(result.data) if result.data else 0}")
    return result.success

async def test_lei(connector):
    """Test LEI connector."""
    result = await connector.fetch_data(country="NG")
    print(f"Success: {result.success}")
    print(f"Records: {len(result.data) if result.data else 0}")
    return result.success

async def main():
    """Run all connector tests."""
    print("="*70)
    print("INDIVIDUAL CONNECTOR TESTS")
    print("="*70)
    
    tests = [
        ("EIA", EIAConnector, test_eia),
        ("UKCH", CompaniesHouseConnector, test_ukch),
        ("UN_COMTRADE", ComtradeConnector, test_comtrade),
        ("SEC_EDGAR", SECEdgarConnector, test_sec_edgar),
        ("LEI", LEIConnector, test_lei),
    ]
    
    results = {}
    for name, connector_class, test_func in tests:
        results[name] = await test_connector(name, connector_class, test_func)
    
    # Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    
    for name, success in results.items():
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{name:20s}: {status}")
    
    total = len(results)
    passed = sum(results.values())
    
    print(f"\nTotal: {total}, Passed: {passed}, Failed: {total - passed}")
    print(f"Success Rate: {passed/total*100:.1f}%")
    
    return 0 if passed == total else 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)


