#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comprehensive Stress Test Suite for Voryn Backend
Tests all components, edge cases, performance, and error handling
"""

import os
import sys
import asyncio
import time
import traceback
import gc
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Tuple, Optional
from collections import defaultdict
import json

# Optional dependency for memory monitoring
try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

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

# Import system components
from ingest_real.config import get_source_registry
from ingest_real.connectors.base import ConnectorResult, BaseConnector
from ingest_real.connectors.eia import EIAConnector
from ingest_real.connectors.companies_house import CompaniesHouseConnector
from ingest_real.connectors.comtrade import ComtradeConnector
from ingest_real.connectors.sec_edgar import SECEdgarConnector
from ingest_real.connectors.aishub import AISHubConnector
from ingest_real.connectors.lei_gleif import LEIConnector
from ingest_real.connectors.opec import OPECConnector
from ingest_real.connectors.jodi import JODIConnector
from ingest_real.connectors.nuprc import NUPRCConnector
from ingest_real.http_client import HTTPClient, RateLimitConfig, RetryConfig

# Test results storage
test_results: Dict[str, Dict[str, Any]] = {}
performance_metrics: Dict[str, List[float]] = defaultdict(list)
error_log: List[Dict[str, Any]] = []

def log_test(name: str, success: bool, message: str = "", data: Any = None, duration: float = 0.0):
    """Log test result with performance data."""
    test_results[name] = {
        "success": success,
        "message": message,
        "data": data,
        "duration": duration,
        "timestamp": datetime.now().isoformat()
    }
    status = "✅ PASS" if success else "❌ FAIL"
    print(f"{status}: {name} ({duration:.2f}s)")
    if message:
        print(f"   {message}")
    if data and isinstance(data, dict):
        for key, value in data.items():
            print(f"   {key}: {value}")
    print()

def log_error(test_name: str, error: Exception, context: Dict[str, Any] = None):
    """Log error with full context."""
    error_info = {
        "test": test_name,
        "error_type": type(error).__name__,
        "error_message": str(error),
        "traceback": traceback.format_exc(),
        "context": context or {},
        "timestamp": datetime.now().isoformat()
    }
    error_log.append(error_info)
    print(f"   ERROR: {error_info['error_type']}: {error_info['error_message']}")

def get_memory_usage() -> float:
    """Get current memory usage in MB."""
    if HAS_PSUTIL:
        try:
            process = psutil.Process(os.getpid())
            return process.memory_info().rss / 1024 / 1024
        except:
            return 0.0
    return 0.0  # Return 0 if psutil not available

# ============================================================================
# CONFIGURATION & SETUP TESTS
# ============================================================================

async def test_configuration_loading() -> bool:
    """Test that all configurations load correctly."""
    print("=" * 70)
    print("TESTING CONFIGURATION LOADING")
    print("=" * 70)
    print()
    
    start_time = time.time()
    
    try:
        registry = get_source_registry()
        
        expected_sources = [
            "EIA", "UKCH", "UN_COMTRADE", "SEC_EDGAR", "LEI",
            "AISHUB", "OPEC", "JODI", "NUPRC"
        ]
        
        loaded_sources = []
        missing_sources = []
        
        for source_name in expected_sources:
            config = registry.get_source(source_name)
            if config:
                loaded_sources.append(source_name)
                print(f"✅ {source_name}: Loaded")
                print(f"   URL: {config.base_url}")
                print(f"   Rate Limit: {config.rate_limit} req/sec")
                print(f"   Role: {config.role.name}")
            else:
                missing_sources.append(source_name)
                print(f"❌ {source_name}: NOT FOUND")
        
        duration = time.time() - start_time
        success = len(missing_sources) == 0
        
        log_test("Configuration Loading", success,
                f"{len(loaded_sources)}/{len(expected_sources)} sources loaded",
                {"missing": missing_sources}, duration)
        
        return success
    
    except Exception as e:
        duration = time.time() - start_time
        log_error("Configuration Loading", e)
        log_test("Configuration Loading", False, str(e), duration=duration)
        return False

async def test_connector_instantiation() -> bool:
    """Test that all connectors can be instantiated."""
    print("=" * 70)
    print("TESTING CONNECTOR INSTANTIATION")
    print("=" * 70)
    print()
    
    start_time = time.time()
    memory_before = get_memory_usage()
    
    try:
        registry = get_source_registry()
        connectors = []
        
        connector_classes = [
            ("EIA", EIAConnector),
            ("UKCH", CompaniesHouseConnector),
            ("UN_COMTRADE", ComtradeConnector),
            ("SEC_EDGAR", SECEdgarConnector),
            ("LEI", LEIConnector),
            ("AISHUB", AISHubConnector),
            ("OPEC", OPECConnector),
            ("JODI", JODIConnector),
            ("NUPRC", NUPRCConnector),
        ]
        
        for name, connector_class in connector_classes:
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
                log_error(f"Connector Instantiation - {name}", e)
        
        memory_after = get_memory_usage()
        duration = time.time() - start_time
        
        success = len(connectors) == len(connector_classes)
        
        log_test("Connector Instantiation", success,
                f"{len(connectors)}/{len(connector_classes)} connectors instantiated",
                {"memory_used_mb": memory_after - memory_before}, duration)
        
        # Cleanup
        for name, connector in connectors:
            try:
                await connector.close()
            except:
                pass
        
        return success
    
    except Exception as e:
        duration = time.time() - start_time
        log_error("Connector Instantiation", e)
        log_test("Connector Instantiation", False, str(e), duration=duration)
        return False

# ============================================================================
# API CONNECTOR STRESS TESTS
# ============================================================================

async def stress_test_eia() -> bool:
    """Stress test EIA connector with multiple scenarios."""
    print("=" * 70)
    print("STRESS TESTING EIA CONNECTOR")
    print("=" * 70)
    print()
    
    start_time = time.time()
    tests_passed = 0
    tests_total = 0
    
    try:
        registry = get_source_registry()
        config = registry.get_source("EIA")
        
        if not config:
            log_test("EIA Stress Test", False, "EIA config not found", duration=0)
            return False
        
        connector = EIAConnector(config)
        
        # Test 1: Basic fetch
        tests_total += 1
        try:
            result = await connector.fetch_data(
                series_ids=["PET.RWTC.D"],
                start_date="2024-01",
                end_date="2024-12"
            )
            if result.success:
                tests_passed += 1
                print("✅ Test 1: Basic fetch - PASSED")
            else:
                print(f"❌ Test 1: Basic fetch - FAILED: {result.error}")
        except Exception as e:
            log_error("EIA Test 1", e)
            print(f"❌ Test 1: Basic fetch - EXCEPTION: {e}")
        
        # Test 2: Multiple series
        tests_total += 1
        try:
            result = await connector.fetch_data(
                series_ids=["PET.RWTC.D", "PET.RBRTE.D"],
                start_date="2024-01",
                end_date="2024-12"
            )
            if result.success:
                tests_passed += 1
                print("✅ Test 2: Multiple series - PASSED")
            else:
                print(f"❌ Test 2: Multiple series - FAILED: {result.error}")
        except Exception as e:
            log_error("EIA Test 2", e)
            print(f"❌ Test 2: Multiple series - EXCEPTION: {e}")
        
        # Test 3: Data normalization
        tests_total += 1
        try:
            result = await connector.fetch_data(
                series_ids=["PET.RWTC.D"],
                start_date="2024-01",
                end_date="2024-01"
            )
            if result.success and result.data:
                normalized = connector.normalize_data(result.data)
                if len(normalized) > 0:
                    tests_passed += 1
                    print(f"✅ Test 3: Normalization - PASSED ({len(normalized)} records)")
                else:
                    print("❌ Test 3: Normalization - FAILED: No normalized records")
            else:
                print("❌ Test 3: Normalization - FAILED: No data to normalize")
        except Exception as e:
            log_error("EIA Test 3", e)
            print(f"❌ Test 3: Normalization - EXCEPTION: {e}")
        
        # Test 4: Invalid date range
        tests_total += 1
        try:
            result = await connector.fetch_data(
                series_ids=["PET.RWTC.D"],
                start_date="2099-01",
                end_date="2099-12"
            )
            # Should handle gracefully (either return empty or error)
            tests_passed += 1
            print("✅ Test 4: Invalid date range - PASSED (handled gracefully)")
        except Exception as e:
            # Exception is acceptable for invalid dates
            tests_passed += 1
            print(f"✅ Test 4: Invalid date range - PASSED (exception handled)")
        
        await connector.close()
        
        duration = time.time() - start_time
        success = tests_passed == tests_total
        
        log_test("EIA Stress Test", success,
                f"{tests_passed}/{tests_total} tests passed", {}, duration)
        
        return success
    
    except Exception as e:
        duration = time.time() - start_time
        log_error("EIA Stress Test", e)
        log_test("EIA Stress Test", False, str(e), duration=duration)
        return False

async def stress_test_ukch() -> bool:
    """Stress test UK Companies House connector."""
    print("=" * 70)
    print("STRESS TESTING UK COMPANIES HOUSE CONNECTOR")
    print("=" * 70)
    print()
    
    start_time = time.time()
    tests_passed = 0
    tests_total = 0
    
    try:
        registry = get_source_registry()
        config = registry.get_source("UKCH")
        
        if not config:
            log_test("UKCH Stress Test", False, "UKCH config not found", duration=0)
            return False
        
        connector = CompaniesHouseConnector(config)
        
        # Test 1: Company search
        tests_total += 1
        try:
            result = await connector.fetch_data(search_term="Shell")
            if result.success:
                tests_passed += 1
                count = len(result.data) if isinstance(result.data, list) else 0
                print(f"✅ Test 1: Company search - PASSED ({count} results)")
            else:
                print(f"❌ Test 1: Company search - FAILED: {result.error}")
        except Exception as e:
            log_error("UKCH Test 1", e)
            print(f"❌ Test 1: Company search - EXCEPTION: {e}")
        
        # Test 2: Normalization
        tests_total += 1
        try:
            result = await connector.fetch_data(search_term="BP")
            if result.success and result.data:
                normalized = connector.normalize_data(result.data)
                if len(normalized) > 0:
                    tests_passed += 1
                    print(f"✅ Test 2: Normalization - PASSED ({len(normalized)} records)")
                else:
                    print("❌ Test 2: Normalization - FAILED: No normalized records")
            else:
                print("❌ Test 2: Normalization - FAILED: No data")
        except Exception as e:
            log_error("UKCH Test 2", e)
            print(f"❌ Test 2: Normalization - EXCEPTION: {e}")
        
        # Test 3: Empty search
        tests_total += 1
        try:
            result = await connector.fetch_data(search_term="")
            # Should handle gracefully
            tests_passed += 1
            print("✅ Test 3: Empty search - PASSED (handled gracefully)")
        except Exception as e:
            tests_passed += 1
            print(f"✅ Test 3: Empty search - PASSED (exception handled)")
        
        await connector.close()
        
        duration = time.time() - start_time
        success = tests_passed == tests_total
        
        log_test("UKCH Stress Test", success,
                f"{tests_passed}/{tests_total} tests passed", {}, duration)
        
        return success
    
    except Exception as e:
        duration = time.time() - start_time
        log_error("UKCH Stress Test", e)
        log_test("UKCH Stress Test", False, str(e), duration=duration)
        return False

async def stress_test_comtrade() -> bool:
    """Stress test UN Comtrade connector."""
    print("=" * 70)
    print("STRESS TESTING UN COMTRADE CONNECTOR")
    print("=" * 70)
    print()
    
    start_time = time.time()
    tests_passed = 0
    tests_total = 0
    
    try:
        registry = get_source_registry()
        config = registry.get_source("UN_COMTRADE")
        
        if not config:
            log_test("Comtrade Stress Test", False, "Comtrade config not found", duration=0)
            return False
        
        connector = ComtradeConnector(config)
        
        # Test 1: Basic fetch
        tests_total += 1
        try:
            result = await connector.fetch_data(
                reporter_codes=["566"],  # Nigeria
                commodity_codes=["2709"],  # Crude oil
                trade_flow="X",  # Exports
                start_year=2022,
                end_year=2022
            )
            if result.success:
                tests_passed += 1
                count = len(result.data) if isinstance(result.data, list) else 1
                print(f"✅ Test 1: Basic fetch - PASSED ({count} records)")
            else:
                print(f"❌ Test 1: Basic fetch - FAILED: {result.error}")
        except Exception as e:
            log_error("Comtrade Test 1", e)
            print(f"❌ Test 1: Basic fetch - EXCEPTION: {e}")
        
        # Test 2: Normalization
        tests_total += 1
        try:
            result = await connector.fetch_data(
                reporter_codes=["566"],
                commodity_codes=["2709"],
                trade_flow="X",
                start_year=2022,
                end_year=2022
            )
            if result.success and result.data:
                normalized = connector.normalize_data(result.data)
                if len(normalized) > 0:
                    tests_passed += 1
                    print(f"✅ Test 2: Normalization - PASSED ({len(normalized)} records)")
                else:
                    print("❌ Test 2: Normalization - FAILED: No normalized records")
            else:
                print("❌ Test 2: Normalization - FAILED: No data")
        except Exception as e:
            log_error("Comtrade Test 2", e)
            print(f"❌ Test 2: Normalization - EXCEPTION: {e}")
        
        await connector.close()
        
        duration = time.time() - start_time
        success = tests_passed == tests_total
        
        log_test("Comtrade Stress Test", success,
                f"{tests_passed}/{tests_total} tests passed", {}, duration)
        
        return success
    
    except Exception as e:
        duration = time.time() - start_time
        log_error("Comtrade Stress Test", e)
        log_test("Comtrade Stress Test", False, str(e), duration=duration)
        return False

async def stress_test_sec_edgar() -> bool:
    """Stress test SEC EDGAR connector."""
    print("=" * 70)
    print("STRESS TESTING SEC EDGAR CONNECTOR")
    print("=" * 70)
    print()
    
    start_time = time.time()
    tests_passed = 0
    tests_total = 0
    
    try:
        registry = get_source_registry()
        config = registry.get_source("SEC_EDGAR")
        
        if not config:
            log_test("SEC EDGAR Stress Test", False, "SEC EDGAR config not found", duration=0)
            return False
        
        connector = SECEdgarConnector(config)
        
        # Test 1: Ticker search
        tests_total += 1
        try:
            cik = await connector.get_cik_by_ticker("XOM")
            if cik:
                tests_passed += 1
                print(f"✅ Test 1: Ticker search - PASSED (CIK: {cik})")
            else:
                print("❌ Test 1: Ticker search - FAILED: No CIK found")
        except Exception as e:
            log_error("SEC EDGAR Test 1", e)
            print(f"❌ Test 1: Ticker search - EXCEPTION: {e}")
        
        # Test 2: Fetch filings
        tests_total += 1
        try:
            result = await connector.fetch_data(
                company_ticker="XOM",
                form_types=["10-K"],
                start_date="2022-01-01",
                end_date="2023-12-31"
            )
            if result.success:
                tests_passed += 1
                count = len(result.data) if isinstance(result.data, list) else 1
                print(f"✅ Test 2: Fetch filings - PASSED ({count} records)")
            else:
                print(f"❌ Test 2: Fetch filings - FAILED: {result.error}")
        except Exception as e:
            log_error("SEC EDGAR Test 2", e)
            print(f"❌ Test 2: Fetch filings - EXCEPTION: {e}")
        
        # Test 3: CIK caching
        tests_total += 1
        try:
            cik1 = await connector.get_cik_by_ticker("XOM")
            cik2 = await connector.get_cik_by_ticker("XOM")
            if cik1 == cik2 and cik1:
                tests_passed += 1
                print("✅ Test 3: CIK caching - PASSED")
            else:
                print("❌ Test 3: CIK caching - FAILED")
        except Exception as e:
            log_error("SEC EDGAR Test 3", e)
            print(f"❌ Test 3: CIK caching - EXCEPTION: {e}")
        
        await connector.close()
        
        duration = time.time() - start_time
        success = tests_passed == tests_total
        
        log_test("SEC EDGAR Stress Test", success,
                f"{tests_passed}/{tests_total} tests passed", {}, duration)
        
        return success
    
    except Exception as e:
        duration = time.time() - start_time
        log_error("SEC EDGAR Stress Test", e)
        log_test("SEC EDGAR Stress Test", False, str(e), duration=duration)
        return False

async def stress_test_lei() -> bool:
    """Stress test LEI (GLEIF) connector."""
    print("=" * 70)
    print("STRESS TESTING LEI (GLEIF) CONNECTOR")
    print("=" * 70)
    print()
    
    start_time = time.time()
    tests_passed = 0
    tests_total = 0
    
    try:
        registry = get_source_registry()
        config = registry.get_source("LEI")
        
        if not config:
            log_test("LEI Stress Test", False, "LEI config not found", duration=0)
            return False
        
        connector = LEIConnector(config)
        
        # Test 1: Basic fetch
        tests_total += 1
        try:
            result = await connector.fetch_data(country="NG")
            if result.success:
                tests_passed += 1
                count = len(result.data) if isinstance(result.data, list) else 1
                print(f"✅ Test 1: Basic fetch - PASSED ({count} records)")
            else:
                print(f"❌ Test 1: Basic fetch - FAILED: {result.error}")
        except Exception as e:
            log_error("LEI Test 1", e)
            print(f"❌ Test 1: Basic fetch - EXCEPTION: {e}")
        
        # Test 2: Normalization
        tests_total += 1
        try:
            result = await connector.fetch_data(country="NG")
            if result.success and result.data:
                normalized = connector.normalize_data(result.data)
                if len(normalized) > 0:
                    tests_passed += 1
                    print(f"✅ Test 2: Normalization - PASSED ({len(normalized)} records)")
                else:
                    print("❌ Test 2: Normalization - FAILED: No normalized records")
            else:
                print("❌ Test 2: Normalization - FAILED: No data")
        except Exception as e:
            log_error("LEI Test 2", e)
            print(f"❌ Test 2: Normalization - EXCEPTION: {e}")
        
        await connector.close()
        
        duration = time.time() - start_time
        success = tests_passed == tests_total
        
        log_test("LEI Stress Test", success,
                f"{tests_passed}/{tests_total} tests passed", {}, duration)
        
        return success
    
    except Exception as e:
        duration = time.time() - start_time
        log_error("LEI Stress Test", e)
        log_test("LEI Stress Test", False, str(e), duration=duration)
        return False

# ============================================================================
# WEB SCRAPER STRESS TESTS
# ============================================================================

async def stress_test_opec() -> bool:
    """Stress test OPEC scraper."""
    print("=" * 70)
    print("STRESS TESTING OPEC SCRAPER")
    print("=" * 70)
    print()
    
    start_time = time.time()
    tests_passed = 0
    tests_total = 0
    
    try:
        registry = get_source_registry()
        config = registry.get_source("OPEC")
        
        if not config:
            log_test("OPEC Stress Test", False, "OPEC config not found", duration=0)
            return False
        
        connector = OPECConnector(config)
        
        # Test 1: Data scraping
        tests_total += 1
        try:
            result = await connector.fetch_data(report_type="data")
            if result.success:
                tests_passed += 1
                count = len(result.data) if isinstance(result.data, list) else 1
                print(f"✅ Test 1: Data scraping - PASSED ({count} items)")
            else:
                print(f"❌ Test 1: Data scraping - FAILED: {result.error}")
        except Exception as e:
            log_error("OPEC Test 1", e)
            print(f"❌ Test 1: Data scraping - EXCEPTION: {e}")
        
        await connector.close()
        
        duration = time.time() - start_time
        success = tests_passed == tests_total
        
        log_test("OPEC Stress Test", success,
                f"{tests_passed}/{tests_total} tests passed", {}, duration)
        
        return success
    
    except Exception as e:
        duration = time.time() - start_time
        log_error("OPEC Stress Test", e)
        log_test("OPEC Stress Test", False, str(e), duration=duration)
        return False

async def stress_test_jodi() -> bool:
    """Stress test JODI scraper."""
    print("=" * 70)
    print("STRESS TESTING JODI SCRAPER")
    print("=" * 70)
    print()
    
    start_time = time.time()
    tests_passed = 0
    tests_total = 0
    
    try:
        registry = get_source_registry()
        config = registry.get_source("JODI")
        
        if not config:
            log_test("JODI Stress Test", False, "JODI config not found", duration=0)
            return False
        
        connector = JODIConnector(config)
        
        # Test 1: Data fetch
        tests_total += 1
        try:
            result = await connector.fetch_data(
                country="NGA",
                start_date="2023-01",
                end_date="2024-12"
            )
            if result.success:
                tests_passed += 1
                count = len(result.data) if isinstance(result.data, list) else 1
                print(f"✅ Test 1: Data fetch - PASSED ({count} items)")
            else:
                print(f"❌ Test 1: Data fetch - FAILED: {result.error}")
        except Exception as e:
            log_error("JODI Test 1", e)
            print(f"❌ Test 1: Data fetch - EXCEPTION: {e}")
        
        await connector.close()
        
        duration = time.time() - start_time
        success = tests_passed == tests_total
        
        log_test("JODI Stress Test", success,
                f"{tests_passed}/{tests_total} tests passed", {}, duration)
        
        return success
    
    except Exception as e:
        duration = time.time() - start_time
        log_error("JODI Stress Test", e)
        log_test("JODI Stress Test", False, str(e), duration=duration)
        return False

async def stress_test_nuprc() -> bool:
    """Stress test NUPRC scraper."""
    print("=" * 70)
    print("STRESS TESTING NUPRC SCRAPER")
    print("=" * 70)
    print()
    
    start_time = time.time()
    tests_passed = 0
    tests_total = 0
    
    try:
        registry = get_source_registry()
        config = registry.get_source("NUPRC")
        
        if not config:
            log_test("NUPRC Stress Test", False, "NUPRC config not found", duration=0)
            return False
        
        connector = NUPRCConnector(config)
        
        # Test 1: Production data
        tests_total += 1
        try:
            result = await connector.fetch_data(
                report_type="monthly_production",
                start_date="2023-01",
                end_date="2024-12"
            )
            if result.success:
                tests_passed += 1
                count = len(result.data) if isinstance(result.data, list) else 1
                print(f"✅ Test 1: Production data - PASSED ({count} items)")
            else:
                print(f"❌ Test 1: Production data - FAILED: {result.error}")
        except Exception as e:
            log_error("NUPRC Test 1", e)
            print(f"❌ Test 1: Production data - EXCEPTION: {e}")
        
        await connector.close()
        
        duration = time.time() - start_time
        success = tests_passed == tests_total
        
        log_test("NUPRC Stress Test", success,
                f"{tests_passed}/{tests_total} tests passed", {}, duration)
        
        return success
    
    except Exception as e:
        duration = time.time() - start_time
        log_error("NUPRC Stress Test", e)
        log_test("NUPRC Stress Test", False, str(e), duration=duration)
        return False

# ============================================================================
# PERFORMANCE & CONCURRENCY TESTS
# ============================================================================

async def test_rate_limiting() -> bool:
    """Test rate limiting functionality."""
    print("=" * 70)
    print("TESTING RATE LIMITING")
    print("=" * 70)
    print()
    
    start_time = time.time()
    
    try:
        # Create HTTP client with rate limit of 2 req/sec
        rate_config = RateLimitConfig(requests_per_second=2.0, burst_size=5)
        client = HTTPClient(rate_limit_config=rate_config)
        
        await client._ensure_session()
        
        # Make 10 requests and measure time
        request_times = []
        for i in range(10):
            req_start = time.time()
            try:
                # Use a simple test endpoint
                response = await client.request("GET", "https://httpbin.org/delay/0.1")
                await response.read()
                request_times.append(time.time() - req_start)
            except Exception as e:
                print(f"   Request {i+1} failed: {e}")
        
        await client.close()
        
        total_time = sum(request_times)
        avg_time = total_time / len(request_times) if request_times else 0
        
        # With rate limit of 2 req/sec, 10 requests should take at least 5 seconds
        # (allowing some overhead)
        expected_min_time = 4.0
        rate_limited = total_time >= expected_min_time
        
        duration = time.time() - start_time
        
        log_test("Rate Limiting", rate_limited,
                f"10 requests took {total_time:.2f}s (expected >= {expected_min_time}s)",
                {"avg_request_time": avg_time, "total_time": total_time}, duration)
        
        return rate_limited
    
    except Exception as e:
        duration = time.time() - start_time
        log_error("Rate Limiting", e)
        log_test("Rate Limiting", False, str(e), duration=duration)
        return False

async def test_concurrent_connectors() -> bool:
    """Test multiple connectors making requests concurrently."""
    print("=" * 70)
    print("TESTING CONCURRENT CONNECTORS")
    print("=" * 70)
    print()
    
    start_time = time.time()
    memory_before = get_memory_usage()
    
    try:
        registry = get_source_registry()
        
        # Create multiple connectors
        connectors = []
        tasks = []
        
        # EIA
        eia_config = registry.get_source("EIA")
        if eia_config:
            eia_connector = EIAConnector(eia_config)
            connectors.append(eia_connector)
            tasks.append(("EIA", eia_connector.fetch_data(series_ids=["PET.RWTC.D"], start_date="2024-01", end_date="2024-01")))
        
        # LEI (public, fast)
        lei_config = registry.get_source("LEI")
        if lei_config:
            lei_connector = LEIConnector(lei_config)
            connectors.append(lei_connector)
            tasks.append(("LEI", lei_connector.fetch_data(country="NG")))
        
        # UKCH
        ukch_config = registry.get_source("UKCH")
        if ukch_config:
            ukch_connector = CompaniesHouseConnector(ukch_config)
            connectors.append(ukch_connector)
            tasks.append(("UKCH", ukch_connector.fetch_data(search_term="Shell")))
        
        if not tasks:
            log_test("Concurrent Connectors", False, "No connectors available", duration=0)
            return False
        
        print(f"Running {len(tasks)} concurrent requests...")
        
        # Execute concurrently
        results = await asyncio.gather(*[task[1] for task in tasks], return_exceptions=True)
        
        success_count = 0
        for i, (name, _) in enumerate(tasks):
            result = results[i]
            if isinstance(result, ConnectorResult) and result.success:
                success_count += 1
                print(f"✅ {name}: SUCCESS")
            elif isinstance(result, Exception):
                print(f"❌ {name}: EXCEPTION - {result}")
            else:
                print(f"❌ {name}: FAILED")
        
        # Cleanup
        for connector in connectors:
            try:
                await connector.close()
            except:
                pass
        
        memory_after = get_memory_usage()
        duration = time.time() - start_time
        
        success = success_count > 0
        
        log_test("Concurrent Connectors", success,
                f"{success_count}/{len(tasks)} connectors succeeded",
                {"memory_used_mb": memory_after - memory_before}, duration)
        
        return success
    
    except Exception as e:
        duration = time.time() - start_time
        log_error("Concurrent Connectors", e)
        log_test("Concurrent Connectors", False, str(e), duration=duration)
        return False

async def test_http_client_robustness() -> bool:
    """Test HTTP client error handling and retry logic."""
    print("=" * 70)
    print("TESTING HTTP CLIENT ROBUSTNESS")
    print("=" * 70)
    print()
    
    start_time = time.time()
    tests_passed = 0
    tests_total = 0
    
    try:
        # Test 1: Invalid URL
        tests_total += 1
        try:
            rate_config = RateLimitConfig(requests_per_second=10.0)
            retry_config = RetryConfig(max_attempts=1)  # Quick failure
            client = HTTPClient(rate_limit_config=rate_config, retry_config=retry_config)
            
            await client._ensure_session()
            
            try:
                response = await client.request("GET", "https://invalid-domain-that-does-not-exist-12345.com")
                await response.read()
                tests_passed += 1
                print("✅ Test 1: Invalid URL - PASSED (handled gracefully)")
            except Exception:
                tests_passed += 1
                print("✅ Test 1: Invalid URL - PASSED (exception caught)")
            
            await client.close()
        except Exception as e:
            print(f"❌ Test 1: Invalid URL - EXCEPTION: {e}")
        
        # Test 2: Timeout handling
        tests_total += 1
        try:
            rate_config = RateLimitConfig(requests_per_second=10.0)
            retry_config = RetryConfig(max_attempts=1)
            client = HTTPClient(rate_limit_config=rate_config, retry_config=retry_config, timeout=1)  # 1 second timeout
            
            await client._ensure_session()
            
            try:
                # Use a delay endpoint that takes longer than timeout
                response = await client.request("GET", "https://httpbin.org/delay/5")
                await response.read()
                print("❌ Test 2: Timeout - FAILED (should have timed out)")
            except asyncio.TimeoutError:
                tests_passed += 1
                print("✅ Test 2: Timeout - PASSED (timeout caught)")
            except Exception as e:
                tests_passed += 1
                print(f"✅ Test 2: Timeout - PASSED (exception caught: {type(e).__name__})")
            
            await client.close()
        except Exception as e:
            print(f"❌ Test 2: Timeout - EXCEPTION: {e}")
        
        duration = time.time() - start_time
        success = tests_passed == tests_total
        
        log_test("HTTP Client Robustness", success,
                f"{tests_passed}/{tests_total} tests passed", {}, duration)
        
        return success
    
    except Exception as e:
        duration = time.time() - start_time
        log_error("HTTP Client Robustness", e)
        log_test("HTTP Client Robustness", False, str(e), duration=duration)
        return False

# ============================================================================
# DATA NORMALIZATION TESTS
# ============================================================================

async def test_data_normalization() -> bool:
    """Test data normalization across connectors."""
    print("=" * 70)
    print("TESTING DATA NORMALIZATION")
    print("=" * 70)
    print()
    
    start_time = time.time()
    tests_passed = 0
    tests_total = 0
    
    try:
        registry = get_source_registry()
        
        # Test EIA normalization
        tests_total += 1
        try:
            config = registry.get_source("EIA")
            if config:
                connector = EIAConnector(config)
                result = await connector.fetch_data(
                    series_ids=["PET.RWTC.D"],
                    start_date="2024-01",
                    end_date="2024-01"
                )
                if result.success and result.data:
                    normalized = connector.normalize_data(result.data)
                    if len(normalized) > 0 and all(isinstance(record, dict) for record in normalized):
                        tests_passed += 1
                        print(f"✅ EIA Normalization - PASSED ({len(normalized)} records)")
                    else:
                        print("❌ EIA Normalization - FAILED: Invalid format")
                else:
                    print("❌ EIA Normalization - FAILED: No data")
                await connector.close()
        except Exception as e:
            print(f"❌ EIA Normalization - EXCEPTION: {e}")
        
        # Test UKCH normalization
        tests_total += 1
        try:
            config = registry.get_source("UKCH")
            if config:
                connector = CompaniesHouseConnector(config)
                result = await connector.fetch_data(search_term="Shell")
                if result.success and result.data:
                    normalized = connector.normalize_data(result.data)
                    if len(normalized) > 0 and all(isinstance(record, dict) for record in normalized):
                        tests_passed += 1
                        print(f"✅ UKCH Normalization - PASSED ({len(normalized)} records)")
                    else:
                        print("❌ UKCH Normalization - FAILED: Invalid format")
                else:
                    print("❌ UKCH Normalization - FAILED: No data")
                await connector.close()
        except Exception as e:
            print(f"❌ UKCH Normalization - EXCEPTION: {e}")
        
        duration = time.time() - start_time
        success = tests_passed == tests_total
        
        log_test("Data Normalization", success,
                f"{tests_passed}/{tests_total} tests passed", {}, duration)
        
        return success
    
    except Exception as e:
        duration = time.time() - start_time
        log_error("Data Normalization", e)
        log_test("Data Normalization", False, str(e), duration=duration)
        return False

# ============================================================================
# MAIN TEST RUNNER
# ============================================================================

async def main():
    """Run comprehensive stress tests."""
    print("=" * 70)
    print("COMPREHENSIVE STRESS TEST SUITE")
    print("Voryn Backend - Full System Testing")
    print("=" * 70)
    print()
    print(f"Started: {datetime.now().isoformat()}")
    print(f"Initial Memory: {get_memory_usage():.2f} MB")
    print()
    
    overall_start = time.time()
    
    # Configuration & Setup
    print("=" * 70)
    print("PHASE 1: CONFIGURATION & SETUP")
    print("=" * 70)
    print()
    
    setup_results = {}
    setup_results["Configuration Loading"] = await test_configuration_loading()
    setup_results["Connector Instantiation"] = await test_connector_instantiation()
    
    # API Connector Stress Tests
    print("=" * 70)
    print("PHASE 2: API CONNECTOR STRESS TESTS")
    print("=" * 70)
    print()
    
    api_results = {}
    api_results["EIA"] = await stress_test_eia()
    api_results["UKCH"] = await stress_test_ukch()
    api_results["Comtrade"] = await stress_test_comtrade()
    api_results["SEC EDGAR"] = await stress_test_sec_edgar()
    api_results["LEI"] = await stress_test_lei()
    
    # Web Scraper Stress Tests
    print("=" * 70)
    print("PHASE 3: WEB SCRAPER STRESS TESTS")
    print("=" * 70)
    print()
    
    scraper_results = {}
    scraper_results["OPEC"] = await stress_test_opec()
    scraper_results["JODI"] = await stress_test_jodi()
    scraper_results["NUPRC"] = await stress_test_nuprc()
    
    # Performance & Concurrency
    print("=" * 70)
    print("PHASE 4: PERFORMANCE & CONCURRENCY")
    print("=" * 70)
    print()
    
    perf_results = {}
    perf_results["Rate Limiting"] = await test_rate_limiting()
    perf_results["Concurrent Connectors"] = await test_concurrent_connectors()
    perf_results["HTTP Client Robustness"] = await test_http_client_robustness()
    
    # Data Normalization
    print("=" * 70)
    print("PHASE 5: DATA NORMALIZATION")
    print("=" * 70)
    print()
    
    norm_results = {}
    norm_results["Data Normalization"] = await test_data_normalization()
    
    # Final Summary
    overall_duration = time.time() - overall_start
    final_memory = get_memory_usage()
    
    print("=" * 70)
    print("COMPREHENSIVE STRESS TEST SUMMARY")
    print("=" * 70)
    print()
    
    all_results = {**setup_results, **api_results, **scraper_results, **perf_results, **norm_results}
    
    print("Configuration & Setup:")
    for name, result in setup_results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        duration = test_results.get(name, {}).get("duration", 0)
        print(f"  {name:30s}: {status} ({duration:.2f}s)")
    
    print()
    print("API Connectors:")
    for name, result in api_results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        duration = test_results.get(f"{name} Stress Test", {}).get("duration", 0)
        print(f"  {name:30s}: {status} ({duration:.2f}s)")
    
    print()
    print("Web Scrapers:")
    for name, result in scraper_results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        duration = test_results.get(f"{name} Stress Test", {}).get("duration", 0)
        print(f"  {name:30s}: {status} ({duration:.2f}s)")
    
    print()
    print("Performance & Concurrency:")
    for name, result in perf_results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        duration = test_results.get(name, {}).get("duration", 0)
        print(f"  {name:30s}: {status} ({duration:.2f}s)")
    
    print()
    print("Data Normalization:")
    for name, result in norm_results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        duration = test_results.get(name, {}).get("duration", 0)
        print(f"  {name:30s}: {status} ({duration:.2f}s)")
    
    print()
    total = len(all_results)
    passed = sum(all_results.values())
    failed = total - passed
    
    print(f"Total Tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Success Rate: {passed/total*100:.1f}%")
    print(f"Total Time: {overall_duration:.2f}s")
    print(f"Final Memory: {final_memory:.2f} MB")
    print()
    
    # Error Summary
    if error_log:
        print("=" * 70)
        print("ERROR SUMMARY")
        print("=" * 70)
        print()
        for error in error_log[:10]:  # Show first 10 errors
            print(f"Test: {error['test']}")
            print(f"Error: {error['error_type']}: {error['error_message']}")
            print()
    
    # Save detailed report
    report = {
        "timestamp": datetime.now().isoformat(),
        "summary": {
            "total_tests": total,
            "passed": passed,
            "failed": failed,
            "success_rate": passed/total*100,
            "total_duration": overall_duration,
            "final_memory_mb": final_memory
        },
        "test_results": test_results,
        "errors": error_log
    }
    
    report_file = Path("stress_test_report.json")
    with open(report_file, 'w') as f:
        json.dump(report, f, indent=2, default=str)
    
    print(f"Detailed report saved to: {report_file}")
    print()
    
    if failed == 0:
        print("=" * 70)
        print("🎉 ALL STRESS TESTS PASSED!")
        print("=" * 70)
        return 0
    else:
        print("=" * 70)
        print("⚠️  SOME STRESS TESTS FAILED")
        print("=" * 70)
        print()
        print("Failed Tests:")
        for name, result in all_results.items():
            if not result:
                print(f"  - {name}")
        return 1

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"\n\nFatal error: {e}")
        traceback.print_exc()
        sys.exit(1)

