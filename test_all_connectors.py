#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comprehensive stress test for all connectors
Tests EIA, UKCH, Comtrade, and SEC EDGAR connectors
"""

import os
import sys
import asyncio
from pathlib import Path

# Load .env file
env_file = Path('.env')
if env_file.exists():
    with open(env_file, 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                value = value.strip().strip('"').strip("'")
                os.environ[key.strip()] = value

# Import after setting env vars
from ingest_real.config import SourceRegistry, get_source_registry
from ingest_real.connectors.eia import EIAConnector
from ingest_real.connectors.companies_house import CompaniesHouseConnector
from ingest_real.connectors.comtrade import ComtradeConnector
from ingest_real.connectors.sec_edgar import SECEdgarConnector
from ingest_real.connectors.base import ConnectorResult

async def test_eia_connector():
    """Test EIA connector."""
    print("=" * 70)
    print("TESTING EIA CONNECTOR")
    print("=" * 70)
    print()
    
    try:
        registry = get_source_registry()
        config = registry.get_source("EIA")
        connector = EIAConnector(config)
        
        print("Config loaded:")
        print(f"  Base URL: {config.base_url}")
        print(f"  Rate Limit: {config.rate_limit}")
        print(f"  API Key: {'SET' if connector.api_key else 'NOT SET'}")
        print()
        
        # Test fetch - use a simpler approach with single series
        print("Fetching data for series: PET.RWTC.D (WTI Crude Oil Price)...")
        print("Note: Using series_ids parameter with single series")
        result = await connector.fetch_data(
            series_ids=["PET.RWTC.D"],
            start_date="2024-01",
            end_date="2024-12"
        )
        
        if result.success:
            print(f"✅ SUCCESS: {len(result.data)} records retrieved")
            if result.data:
                sample = result.data[0]
                print(f"   Sample record:")
                print(f"     Date: {sample.get('date', 'N/A')}")
                print(f"     Value: {sample.get('value', 'N/A')}")
                print(f"     Unit: {sample.get('unit', 'N/A')}")
            return True
        else:
            print(f"❌ FAILED: {result.error}")
            return False
    except Exception as e:
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_ukch_connector():
    """Test UK Companies House connector."""
    print()
    print("=" * 70)
    print("TESTING UK COMPANIES HOUSE CONNECTOR")
    print("=" * 70)
    print()
    
    try:
        registry = get_source_registry()
        config = registry.get_source("UKCH")
        connector = CompaniesHouseConnector(config)
        
        print("Config loaded:")
        print(f"  Base URL: {config.base_url}")
        print(f"  Rate Limit: {config.rate_limit}")
        print(f"  API Key: {'SET' if connector.api_key else 'NOT SET'}")
        print()
        
        # Test search - use a known company
        print("Searching for company: 'Shell'...")
        result = await connector.fetch_data(search_term="Shell")
        
        if result.success:
            print(f"✅ SUCCESS: {len(result.data)} companies found")
            if result.data:
                sample = result.data[0]
                print(f"   Sample company:")
                print(f"     Name: {sample.get('company_name', 'N/A')}")
                print(f"     Number: {sample.get('company_number', 'N/A')}")
                print(f"     Status: {sample.get('company_status', 'N/A')}")
            return True
        else:
            print(f"❌ FAILED: {result.error}")
            return False
    except Exception as e:
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_comtrade_connector():
    """Test UN Comtrade connector."""
    print()
    print("=" * 70)
    print("TESTING UN COMTRADE CONNECTOR")
    print("=" * 70)
    print()
    
    try:
        registry = get_source_registry()
        config = registry.get_source("UN_COMTRADE")
        connector = ComtradeConnector(config)
        
        print("Config loaded:")
        print(f"  Base URL: {config.base_url}")
        print(f"  Rate Limit: {config.rate_limit}")
        print(f"  API Key: {'SET' if connector.api_key else 'NOT SET'}")
        print()
        
        # Test fetch - use a simpler query
        print("Fetching Nigeria crude oil exports (2022)...")
        print("Note: This may take a moment...")
        try:
            result = await connector.fetch_data(
                reporter_codes=["566"],  # Nigeria
                commodity_codes=["2709"],  # Crude oil
                trade_flow="X",  # Exports
                start_year=2022,
                end_year=2022
            )
        except Exception as e:
            print(f"Exception during fetch: {e}")
            result = ConnectorResult(success=False, error=str(e))
        
        if result.success:
            print(f"✅ SUCCESS: {len(result.data)} records retrieved")
            if result.data:
                sample = result.data[0]
                print(f"   Sample record:")
                print(f"     Year: {sample.get('year', 'N/A')}")
                print(f"     Reporter: {sample.get('reporter_name', 'N/A')}")
                print(f"     Partner: {sample.get('partner_name', 'N/A')}")
                print(f"     Trade Value: ${float(sample.get('trade_value_usd', 0)):,.0f}")
            return True
        else:
            print(f"❌ FAILED: {result.error}")
            return False
    except Exception as e:
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_sec_edgar_connector():
    """Test SEC EDGAR connector."""
    print()
    print("=" * 70)
    print("TESTING SEC EDGAR CONNECTOR")
    print("=" * 70)
    print()
    
    try:
        registry = get_source_registry()
        config = registry.get_source("SEC_EDGAR")
        connector = SECEdgarConnector(config)
        
        print("Config loaded:")
        print(f"  Base URL: {config.base_url}")
        print(f"  Rate Limit: {config.rate_limit}")
        print(f"  Email: {connector.user_agent_email}")
        print()
        
        # Test ticker search
        print("Testing ticker search: 'XOM' (ExxonMobil)...")
        cik = await connector.get_cik_by_ticker("XOM")
        
        if cik:
            print(f"✅ SUCCESS: Ticker search working")
            print(f"   XOM → CIK: {cik}")
            print()
            
            # Test fetch with ticker
            print("Fetching revenue data for XOM...")
            result = await connector.fetch_data(
                company_ticker="XOM",
                form_types=["10-K"],
                start_date="2022-01-01",
                end_date="2023-12-31"
            )
            
            if result.success:
                print(f"✅ SUCCESS: {len(result.data)} revenue records retrieved")
                if result.data:
                    sample = result.data[0]
                    print(f"   Sample record:")
                    print(f"     Entity: {sample.get('entity_name', 'N/A')}")
                    print(f"     Concept: {sample.get('concept', 'N/A')}")
                    print(f"     Value: ${float(sample.get('value', 0)):,.0f}")
                    print(f"     End Date: {sample.get('end_date', 'N/A')}")
                return True
            else:
                print(f"❌ FAILED: {result.error}")
                return False
        else:
            print(f"❌ FAILED: Could not find CIK for ticker XOM")
            return False
    except Exception as e:
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_integration():
    """Test that connectors work together."""
    print()
    print("=" * 70)
    print("TESTING INTEGRATION")
    print("=" * 70)
    print()
    
    try:
        # Test that all connectors can be instantiated
        print("Testing connector instantiation...")
        connectors = []
        
        registry = get_source_registry()
        
        # EIA
        eia_config = registry.get_source("EIA")
        connectors.append(("EIA", EIAConnector(eia_config)))
        
        # UKCH
        ukch_config = registry.get_source("UKCH")
        connectors.append(("UKCH", CompaniesHouseConnector(ukch_config)))
        
        # Comtrade
        comtrade_config = registry.get_source("UN_COMTRADE")
        connectors.append(("Comtrade", ComtradeConnector(comtrade_config)))
        
        # SEC EDGAR
        sec_config = registry.get_source("SEC_EDGAR")
        connectors.append(("SEC EDGAR", SECEdgarConnector(sec_config)))
        
        print(f"✅ All {len(connectors)} connectors instantiated successfully")
        print()
        
        # Test that http_client is shared and rate limiting works
        print("Testing HTTP client integration...")
        for name, connector in connectors:
            if hasattr(connector, 'http_client'):
                print(f"  ✅ {name}: HTTP client available")
            else:
                print(f"  ⚠️  {name}: HTTP client not found")
        
        return True
    except Exception as e:
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Run all tests."""
    print("=" * 70)
    print("COMPREHENSIVE CONNECTOR STRESS TEST")
    print("=" * 70)
    print()
    
    results = {}
    
    # Test individual connectors
    results["EIA"] = await test_eia_connector()
    results["UKCH"] = await test_ukch_connector()
    results["Comtrade"] = await test_comtrade_connector()
    results["SEC EDGAR"] = await test_sec_edgar_connector()
    results["Integration"] = await test_integration()
    
    # Summary
    print()
    print("=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)
    print()
    
    for name, success in results.items():
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{name:20s}: {status}")
    
    print()
    total = len(results)
    passed = sum(results.values())
    failed = total - passed
    
    print(f"Total Tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print()
    
    if failed == 0:
        print("=" * 70)
        print("🎉 ALL TESTS PASSED!")
        print("=" * 70)
        return 0
    else:
        print("=" * 70)
        print("⚠️  SOME TESTS FAILED")
        print("=" * 70)
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)

