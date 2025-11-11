#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate comprehensive test report from test results
"""

import json
from datetime import datetime
from pathlib import Path

def generate_report(test_results: dict, output_file: str = "PHASE_4_TEST_REPORT.md"):
    """Generate markdown test report."""
    
    report = f"""# Phase 4: Comprehensive Testing Report

Generated: {datetime.now().isoformat()}

## Executive Summary

This report documents the comprehensive testing of all connectors and scrapers in the Voryn Backend system.

---

## Test Results Overview

"""
    
    # Calculate statistics
    total_tests = len(test_results)
    passed = sum(1 for r in test_results.values() if r.get("success", False))
    failed = total_tests - passed
    success_rate = (passed / total_tests * 100) if total_tests > 0 else 0
    
    report += f"""
- **Total Tests**: {total_tests}
- **Passed**: {passed}
- **Failed**: {failed}
- **Success Rate**: {success_rate:.1f}%

---

## Detailed Results

"""
    
    # Group by category
    api_tests = [k for k in test_results.keys() if any(x in k.upper() for x in ['EIA', 'UKCH', 'COMTRADE', 'SEC', 'LEI', 'AISHUB'])]
    scraper_tests = [k for k in test_results.keys() if any(x in k.upper() for x in ['OPEC', 'JODI', 'NUPRC'])]
    integration_tests = [k for k in test_results.keys() if any(x in k.upper() for x in ['INSTANTIATION', 'HTTP', 'CONCURRENT'])]
    
    if api_tests:
        report += "### API Connectors\n\n"
        for test_name in api_tests:
            result = test_results[test_name]
            status = "✅ PASS" if result.get("success") else "❌ FAIL"
            report += f"- **{test_name}**: {status}\n"
            if result.get("message"):
                report += f"  - {result.get('message')}\n"
            if result.get("data"):
                for key, value in result.get("data", {}).items():
                    report += f"  - {key}: {value}\n"
        report += "\n"
    
    if scraper_tests:
        report += "### Web Scrapers\n\n"
        for test_name in scraper_tests:
            result = test_results[test_name]
            status = "✅ PASS" if result.get("success") else "❌ FAIL"
            report += f"- **{test_name}**: {status}\n"
            if result.get("message"):
                report += f"  - {result.get('message')}\n"
            if result.get("data"):
                for key, value in result.get("data", {}).items():
                    report += f"  - {key}: {value}\n"
        report += "\n"
    
    if integration_tests:
        report += "### Integration Tests\n\n"
        for test_name in integration_tests:
            result = test_results[test_name]
            status = "✅ PASS" if result.get("success") else "❌ FAIL"
            report += f"- **{test_name}**: {status}\n"
            if result.get("message"):
                report += f"  - {result.get('message')}\n"
        report += "\n"
    
    # Issues and recommendations
    report += "---\n\n## Issues Identified\n\n"
    
    issues = []
    for test_name, result in test_results.items():
        if not result.get("success"):
            issues.append({
                "test": test_name,
                "message": result.get("message", "Unknown error")
            })
    
    if issues:
        for issue in issues:
            report += f"- **{issue['test']}**: {issue['message']}\n"
    else:
        report += "No issues identified.\n"
    
    report += "\n---\n\n## Recommendations\n\n"
    
    # Generate recommendations based on failures
    if any("Connection closed" in r.get("message", "") for r in test_results.values()):
        report += "- **Async HTTP Client**: Fix connection lifecycle issues in `make_request` method\n"
        report += "  - Ensure response data is read before connection closes\n"
        report += "  - Implement proper session management\n\n"
    
    if any("BeautifulSoup" in r.get("message", "") for r in test_results.values()):
        report += "- **BeautifulSoup4**: Install BeautifulSoup4 for full web scraping functionality\n"
        report += "  - Run: `pip install beautifulsoup4 --break-system-packages`\n\n"
    
    if any("API Key" in r.get("message", "") or "NOT SET" in r.get("message", "") for r in test_results.values()):
        report += "- **API Keys**: Verify all required API keys are set in `.env` file\n"
        report += "  - Check API_KEYS_SETUP_GUIDE.md for required keys\n\n"
    
    report += "\n---\n\n## Next Steps\n\n"
    
    if failed > 0:
        report += "1. Address identified issues\n"
        report += "2. Re-run tests to verify fixes\n"
        report += "3. Continue with Phase 5 (Production Readiness) once all tests pass\n"
    else:
        report += "✅ All tests passed! Ready to proceed with Phase 5 (Production Readiness).\n"
    
    report += "\n---\n\n*Report generated automatically by Phase 4 testing suite*\n"
    
    # Write report
    with open(output_file, 'w') as f:
        f.write(report)
    
    print(f"✅ Test report generated: {output_file}")
    return output_file

if __name__ == "__main__":
    # Example usage
    sample_results = {
        "EIA Fetch": {"success": False, "message": "HTTP 400: Bad Request"},
        "LEI Fetch": {"success": False, "message": "Connection closed"}
    }
    generate_report(sample_results)



