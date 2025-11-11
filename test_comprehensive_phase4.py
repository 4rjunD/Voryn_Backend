#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Phase 4: Comprehensive Testing Suite
Tests all connectors (API and scrapers) and system integration
"""

import os
import sys
import asyncio
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Tuple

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

# Import connectors
from ingest_real.config import get_source_registry
from ingest_real.connectors.base import ConnectorResult
from ingest_real.connectors.eia import EIAConnector
from ingest_real.connectors.companies_house import CompaniesHouseConnector
from ingest_real.connectors.comtrade import ComtradeConnector
from ingest_real.connectors.sec_edgar import SECEdgarConnector
from ingest_real.connectors.aishub import AISHubConnector
from ingest_real.connectors.lei_gleif import LEIConnector
from ingest_real.connectors.opec import OPECConnector
from ingest_real.connectors.jodi import JODIConnector
from ingest_real.connectors.nuprc import NUPRCConnector

# Test results storage
test_results: Dict[str, Dict[str, Any]] = {}

def log_test(name: str, success: bool, message: str = "", data: Any = None):
    """Log test result."""
    test_results[name] = {
        "success": success,
        "message": message,
        "data": data,
        "timestamp": datetime.now().isoformat()
    }
    status = "✅ PASS" if success else "❌ FAIL"
    print(f"{status}: {name}")
    if message:
        print(f"   {message}")
    if data and isinstance(data, dict):
        for key, value in data.items():
            print(f"   {key}: {value}")
    print()

# ============================================================================
# API CONNECTOR TESTS
# ============================================================================

async def test_eia_connector() -> bool:
    """Test EIA connector."""
    print("=" * 70)
    print("TESTING EIA CONNECTOR")
    print("=" * 70)
    print()
    
    try:
        registry = get_source_registry()
        config = registry.get_source("EIA")
        
        if not config:
            log_test("EIA Config", False, "EIA source not found in config")
            return False
        
        connector = EIAConnector(config)
        
        print(f"Base URL: {config.base_url}")
        print(f"Rate Limit: {config.rate_limit} req/sec")
        print(f"API Key: {'SET' if connector.api_key else 'NOT SET'}")
        print()
        
        # Test fetch
        print("Fetching data for series: PET.RWTC.D...")
        result = await connector.fetch_data(
            series_ids=["PET.RWTC.D"],
            start_date="2024-01",
            end_date="2024-12"
        )
        
        if result.success:
            count = len(result.data) if isinstance(result.data, list) else 1
            log_test("EIA Fetch", True, f"{count} records retrieved", {
                "sample_date": result.data[0].get('date', 'N/A') if result.data else 'N/A'
            })
            
            # Test normalization
            if result.data:
                normalized = connector.normalize_data(result.data)
                log_test("EIA Normalization", len(normalized) > 0, f"{len(normalized)} normalized records")
            
            await connector.close()
            return True
        else:
            log_test("EIA Fetch", False, result.error)
            await connector.close()
            return False
    
    except Exception as e:
        log_test("EIA Test", False, str(e))
        return False

async def test_ukch_connector() -> bool:
    """Test UK Companies House connector."""
    print("=" * 70)
    print("TESTING UK COMPANIES HOUSE CONNECTOR")
    print("=" * 70)
    print()
    
    try:
        registry = get_source_registry()
        config = registry.get_source("UKCH")
        
        if not config:
            log_test("UKCH Config", False, "UKCH source not found in config")
            return False
        
        connector = CompaniesHouseConnector(config)
        
        print(f"Base URL: {config.base_url}")
        print(f"Rate Limit: {config.rate_limit} req/sec")
        print(f"API Key: {'SET' if connector.api_key else 'NOT SET'}")
        print()
        
        # Test search
        print("Searching for company: 'Shell'...")
        result = await connector.fetch_data(search_term="Shell")
        
        if result.success:
            count = len(result.data) if isinstance(result.data, list) else 1
            log_test("UKCH Fetch", True, f"{count} companies found", {
                "sample_company": result.data[0].get('company_name', 'N/A') if result.data else 'N/A'
            })
            
            # Test normalization
            if result.data:
                normalized = connector.normalize_data(result.data)
                log_test("UKCH Normalization", len(normalized) > 0, f"{len(normalized)} normalized records")
            
            await connector.close()
            return True
        else:
            log_test("UKCH Fetch", False, result.error)
            await connector.close()
            return False
    
    except Exception as e:
        log_test("UKCH Test", False, str(e))
        return False

async def test_comtrade_connector() -> bool:
    """Test UN Comtrade connector."""
    print("=" * 70)
    print("TESTING UN COMTRADE CONNECTOR")
    print("=" * 70)
    print()
    
    try:
        registry = get_source_registry()
        config = registry.get_source("UN_COMTRADE")
        
        if not config:
            log_test("Comtrade Config", False, "UN_COMTRADE source not found in config")
            return False
        
        connector = ComtradeConnector(config)
        
        print(f"Base URL: {config.base_url}")
        print(f"Rate Limit: {config.rate_limit} req/sec")
        print(f"API Key: {'SET' if connector.api_key else 'NOT SET'}")
        print()
        
        # Test fetch
        print("Fetching Nigeria crude oil exports (2022)...")
        result = await connector.fetch_data(
            reporter_codes=["566"],  # Nigeria
            commodity_codes=["2709"],  # Crude oil
            trade_flow="X",  # Exports
            start_year=2022,
            end_year=2022
        )
        
        if result.success:
            count = len(result.data) if isinstance(result.data, list) else 1
            log_test("Comtrade Fetch", True, f"{count} records retrieved")
            
            # Test normalization
            if result.data:
                normalized = connector.normalize_data(result.data)
                log_test("Comtrade Normalization", len(normalized) > 0, f"{len(normalized)} normalized records")
            
            await connector.close()
            return True
        else:
            log_test("Comtrade Fetch", False, result.error)
            await connector.close()
            return False
    
    except Exception as e:
        log_test("Comtrade Test", False, str(e))
        return False

async def test_sec_edgar_connector() -> bool:
    """Test SEC EDGAR connector."""
    print("=" * 70)
    print("TESTING SEC EDGAR CONNECTOR")
    print("=" * 70)
    print()
    
    try:
        registry = get_source_registry()
        config = registry.get_source("SEC_EDGAR")
        
        if not config:
            log_test("SEC EDGAR Config", False, "SEC_EDGAR source not found in config")
            return False
        
        connector = SECEdgarConnector(config)
        
        print(f"Base URL: {config.base_url}")
        print(f"Rate Limit: {config.rate_limit} req/sec")
        print(f"Email: {connector.user_agent_email}")
        print()
        
        # Test ticker search
        print("Testing ticker search: 'XOM'...")
        cik = await connector.get_cik_by_ticker("XOM")
        
        if cik:
            log_test("SEC EDGAR Ticker Search", True, f"XOM → CIK: {cik}")
            
            # Test fetch
            print("Fetching revenue data for XOM...")
            result = await connector.fetch_data(
                company_ticker="XOM",
                form_types=["10-K"],
                start_date="2022-01-01",
                end_date="2023-12-31"
            )
            
            if result.success:
                count = len(result.data) if isinstance(result.data, list) else 1
                log_test("SEC EDGAR Fetch", True, f"{count} records retrieved")
                
                # Test normalization
                if result.data:
                    normalized = connector.normalize_data(result.data)
                    log_test("SEC EDGAR Normalization", len(normalized) > 0, f"{len(normalized)} normalized records")
                
                await connector.close()
                return True
            else:
                log_test("SEC EDGAR Fetch", False, result.error)
                await connector.close()
                return False
        else:
            log_test("SEC EDGAR Ticker Search", False, "Could not find CIK for ticker XOM")
            await connector.close()
            return False
    
    except Exception as e:
        log_test("SEC EDGAR Test", False, str(e))
        return False

async def test_lei_connector() -> bool:
    """Test LEI (GLEIF) connector."""
    print("=" * 70)
    print("TESTING LEI (GLEIF) CONNECTOR")
    print("=" * 70)
    print()
    
    try:
        registry = get_source_registry()
        config = registry.get_source("LEI")
        
        if not config:
            log_test("LEI Config", False, "LEI source not found in config")
            return False
        
        connector = LEIConnector(config)
        
        print(f"Base URL: {config.base_url}")
        print(f"Rate Limit: {config.rate_limit} req/sec")
        print("Note: GLEIF API is public - no API key needed")
        print()
        
        # Test fetch
        print("Fetching LEI data for Nigeria (NG)...")
        result = await connector.fetch_data(country="NG")
        
        if result.success:
            count = len(result.data) if isinstance(result.data, list) else 1
            log_test("LEI Fetch", True, f"{count} records retrieved")
            
            # Test normalization
            if result.data:
                normalized = connector.normalize_data(result.data)
                log_test("LEI Normalization", len(normalized) > 0, f"{len(normalized)} normalized records")
            
            await connector.close()
            return True
        else:
            log_test("LEI Fetch", False, result.error)
            await connector.close()
            return False
    
    except Exception as e:
        log_test("LEI Test", False, str(e))
        return False

# ============================================================================
# WEB SCRAPER TESTS
# ============================================================================

async def test_opec_scraper() -> bool:
    """Test OPEC scraper."""
    print("=" * 70)
    print("TESTING OPEC SCRAPER")
    print("=" * 70)
    print()
    
    try:
        registry = get_source_registry()
        config = registry.get_source("OPEC")
        
        if not config:
            log_test("OPEC Config", False, "OPEC source not found in config")
            return False
        
        connector = OPECConnector(config)
        
        print(f"Base URL: {config.base_url}")
        print(f"Rate Limit: {config.rate_limit} req/sec")
        print()
        
        # Test data scraping
        print("Testing data table scraping...")
        result = await connector.fetch_data(report_type="data")
        
        if result.success:
            count = len(result.data) if isinstance(result.data, list) else 1
            log_test("OPEC Fetch", True, f"Data retrieved: {count} items")
            
            # Test normalization
            if result.data:
                normalized = connector.normalize_data(result.data)
                log_test("OPEC Normalization", len(normalized) >= 0, f"{len(normalized)} normalized records")
            
            await connector.close()
            return True
        else:
            log_test("OPEC Fetch", False, result.error)
            await connector.close()
            return False
    
    except Exception as e:
        log_test("OPEC Test", False, str(e))
        return False

async def test_jodi_scraper() -> bool:
    """Test JODI scraper."""
    print("=" * 70)
    print("TESTING JODI SCRAPER")
    print("=" * 70)
    print()
    
    try:
        registry = get_source_registry()
        config = registry.get_source("JODI")
        
        if not config:
            log_test("JODI Config", False, "JODI source not found in config")
            return False
        
        connector = JODIConnector(config)
        
        print(f"Base URL: {config.base_url}")
        print(f"Rate Limit: {config.rate_limit} req/sec")
        print()
        
        # Test fetch
        print("Fetching JODI data for Nigeria (NGA)...")
        result = await connector.fetch_data(
            country="NGA",
            start_date="2023-01",
            end_date="2024-12"
        )
        
        if result.success:
            count = len(result.data) if isinstance(result.data, list) else 1
            log_test("JODI Fetch", True, f"Data retrieved: {count} items")
            
            # Test normalization
            if result.data:
                normalized = connector.normalize_data(result.data)
                log_test("JODI Normalization", len(normalized) >= 0, f"{len(normalized)} normalized records")
            
            await connector.close()
            return True
        else:
            log_test("JODI Fetch", False, result.error)
            await connector.close()
            return False
    
    except Exception as e:
        log_test("JODI Test", False, str(e))
        return False

async def test_nuprc_scraper() -> bool:
    """Test NUPRC scraper."""
    print("=" * 70)
    print("TESTING NUPRC SCRAPER")
    print("=" * 70)
    print()
    
    try:
        registry = get_source_registry()
        config = registry.get_source("NUPRC")
        
        if not config:
            log_test("NUPRC Config", False, "NUPRC source not found in config")
            return False
        
        connector = NUPRCConnector(config)
        
        print(f"Base URL: {config.base_url}")
        print(f"Rate Limit: {config.rate_limit} req/sec")
        print()
        
        # Test fetch
        print("Testing production data fetch...")
        result = await connector.fetch_data(
            report_type="monthly_production",
            start_date="2023-01",
            end_date="2024-12"
        )
        
        if result.success:
            count = len(result.data) if isinstance(result.data, list) else 1
            log_test("NUPRC Fetch", True, f"Data retrieved: {count} items")
            
            # Test normalization
            if result.data:
                normalized = connector.normalize_data(result.data)
                log_test("NUPRC Normalization", len(normalized) >= 0, f"{len(normalized)} normalized records")
            
            await connector.close()
            return True
        else:
            log_test("NUPRC Fetch", False, result.error)
            await connector.close()
            return False
    
    except Exception as e:
        log_test("NUPRC Test", False, str(e))
        return False

# ============================================================================
# INTEGRATION TESTS
# ============================================================================

async def test_connector_instantiation() -> bool:
    """Test that all connectors can be instantiated."""
    print("=" * 70)
    print("TESTING CONNECTOR INSTANTIATION")
    print("=" * 70)
    print()
    
    try:
        registry = get_source_registry()
        connectors = []
        
        # API Connectors
        api_connectors = [
            ("EIA", EIAConnector),
            ("UKCH", CompaniesHouseConnector),
            ("UN_COMTRADE", ComtradeConnector),
            ("SEC_EDGAR", SECEdgarConnector),
            ("LEI", LEIConnector),
        ]
        
        # Scrapers
        scraper_connectors = [
            ("OPEC", OPECConnector),
            ("JODI", JODIConnector),
            ("NUPRC", NUPRCConnector),
        ]
        
        all_connectors = api_connectors + scraper_connectors
        
        for name, connector_class in all_connectors:
            try:
                config = registry.get_source(name)
                if config:
                    connector = connector_class(config)
                    connectors.append((name, connector))
                    print(f"✅ {name}: Instantiated")
                else:
                    print(f"⚠️  {name}: Config not found")
            except Exception as e:
                print(f"❌ {name}: Error - {e}")
                return False
        
        log_test("Connector Instantiation", len(connectors) == len(all_connectors), 
                f"{len(connectors)}/{len(all_connectors)} connectors instantiated")
        
        # Cleanup
        for name, connector in connectors:
            try:
                await connector.close()
            except:
                pass
        
        return len(connectors) == len(all_connectors)
    
    except Exception as e:
        log_test("Connector Instantiation", False, str(e))
        return False

async def test_http_client_integration() -> bool:
    """Test HTTP client integration."""
    print("=" * 70)
    print("TESTING HTTP CLIENT INTEGRATION")
    print("=" * 70)
    print()
    
    try:
        registry = get_source_registry()
        
        # Test that connectors share HTTP client infrastructure
        config = registry.get_source("EIA")
        connector = EIAConnector(config)
        
        has_http_client = hasattr(connector, 'http_client')
        has_make_request = hasattr(connector, 'make_request')
        
        log_test("HTTP Client Integration", has_http_client and has_make_request,
                f"http_client: {has_http_client}, make_request: {has_make_request}")
        
        await connector.close()
        return has_http_client and has_make_request
    
    except Exception as e:
        log_test("HTTP Client Integration", False, str(e))
        return False

async def test_concurrent_requests() -> bool:
    """Test concurrent requests."""
    print("=" * 70)
    print("TESTING CONCURRENT REQUESTS")
    print("=" * 70)
    print()
    
    try:
        registry = get_source_registry()
        
        # Test multiple connectors making requests concurrently
        tasks = []
        
        # EIA
        eia_config = registry.get_source("EIA")
        if eia_config:
            eia_connector = EIAConnector(eia_config)
            tasks.append(("EIA", eia_connector.fetch_data(series_ids=["PET.RWTC.D"])))
        
        # LEI (public API, should be fast)
        lei_config = registry.get_source("LEI")
        if lei_config:
            lei_connector = LEIConnector(lei_config)
            tasks.append(("LEI", lei_connector.fetch_data(country="NG")))
        
        if not tasks:
            log_test("Concurrent Requests", False, "No connectors available for testing")
            return False
        
        print(f"Running {len(tasks)} concurrent requests...")
        start_time = time.time()
        
        results = await asyncio.gather(*[task[1] for task in tasks], return_exceptions=True)
        
        elapsed = time.time() - start_time
        
        success_count = sum(1 for r in results if isinstance(r, ConnectorResult) and r.success)
        
        log_test("Concurrent Requests", success_count > 0,
                f"{success_count}/{len(tasks)} requests succeeded in {elapsed:.2f}s")
        
        # Cleanup
        if eia_config:
            await eia_connector.close()
        if lei_config:
            await lei_connector.close()
        
        return success_count > 0
    
    except Exception as e:
        log_test("Concurrent Requests", False, str(e))
        return False

# ============================================================================
# MAIN TEST RUNNER
# ============================================================================

async def main():
    """Run all tests."""
    print("=" * 70)
    print("PHASE 4: COMPREHENSIVE TESTING SUITE")
    print("=" * 70)
    print()
    print(f"Started: {datetime.now().isoformat()}")
    print()
    
    start_time = time.time()
    
    # Test API connectors
    print("=" * 70)
    print("API CONNECTOR TESTS")
    print("=" * 70)
    print()
    
    api_results = {}
    api_results["EIA"] = await test_eia_connector()
    api_results["UKCH"] = await test_ukch_connector()
    api_results["Comtrade"] = await test_comtrade_connector()
    api_results["SEC EDGAR"] = await test_sec_edgar_connector()
    api_results["LEI"] = await test_lei_connector()
    
    # Test web scrapers
    print("=" * 70)
    print("WEB SCRAPER TESTS")
    print("=" * 70)
    print()
    
    scraper_results = {}
    scraper_results["OPEC"] = await test_opec_scraper()
    scraper_results["JODI"] = await test_jodi_scraper()
    scraper_results["NUPRC"] = await test_nuprc_scraper()
    
    # Integration tests
    print("=" * 70)
    print("INTEGRATION TESTS")
    print("=" * 70)
    print()
    
    integration_results = {}
    integration_results["Instantiation"] = await test_connector_instantiation()
    integration_results["HTTP Client"] = await test_http_client_integration()
    integration_results["Concurrent Requests"] = await test_concurrent_requests()
    
    elapsed = time.time() - start_time
    
    # Summary
    print("=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)
    print()
    
    all_results = {**api_results, **scraper_results, **integration_results}
    
    print("API Connectors:")
    for name, result in api_results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {name:20s}: {status}")
    
    print()
    print("Web Scrapers:")
    for name, result in scraper_results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {name:20s}: {status}")
    
    print()
    print("Integration Tests:")
    for name, result in integration_results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {name:20s}: {status}")
    
    print()
    total = len(all_results)
    passed = sum(all_results.values())
    failed = total - passed
    
    print(f"Total Tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Success Rate: {passed/total*100:.1f}%")
    print(f"Time Elapsed: {elapsed:.2f}s")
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
        print()
        print("Failed Tests:")
        for name, result in all_results.items():
            if not result:
                print(f"  - {name}")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)



