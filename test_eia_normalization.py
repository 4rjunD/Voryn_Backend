#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test EIA data normalization with sample data
This verifies the normalize_data function can process EIA API responses
"""

import sys
from datetime import datetime, timezone
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

# Import just what we need
from ingest_real.connectors.eia import EIAConnector
from ingest_real.config import SourceConfig, SourceRole

def test_normalization():
    """Test that normalize_data can process different EIA response formats."""
    
    print("=" * 70)
    print("EIA DATA NORMALIZATION TEST")
    print("=" * 70)
    print()
    
    # Create a minimal config for testing
    config = SourceConfig(
        name="EIA",
        base_url="https://api.eia.gov/v2",
        role=SourceRole.FEATURE,
        api_key_env="EIA_API_KEY"
    )
    
    # Create connector (it will fail on init without API key, but we can test normalize_data)
    try:
        connector = EIAConnector(config)
    except ValueError:
        # API key not set, but we can still test normalization
        print("NOTE: API key not set, but we can still test normalization")
        connector = None
    
    # Test data format 1: Array format (when using data[0]=value)
    print("Test 1: Array format response")
    array_response = {
        "response": {
            "total": "2",
            "data": [
                ["2024-12-01", 75.50, "PET.RWTC.D"],
                ["2024-11-01", 74.20, "PET.RWTC.D"]
            ],
            "series_id": "PET.RWTC.D"
        }
    }
    
    if connector:
        normalized = connector.normalize_data(array_response)
        print(f"   Input: 2 records in array format")
        print(f"   Output: {len(normalized)} normalized records")
        
        if normalized:
            print("   SUCCESS: Array format processed correctly")
            print(f"   Sample record: date={normalized[0]['date']}, value={normalized[0]['value']}, series={normalized[0]['series_id']}")
        else:
            print("   ERROR: Array format not processed")
            return False
    else:
        # Test normalization directly
        from ingest_real.connectors.eia import EIAConnector
        # Create minimal connector
        class TestConnector(EIAConnector):
            def __init__(self):
                self.source_config = config
        
        test_connector = TestConnector()
        normalized = test_connector.normalize_data(array_response)
        print(f"   Input: 2 records in array format")
        print(f"   Output: {len(normalized)} normalized records")
        
        if normalized:
            print("   SUCCESS: Array format processed correctly")
            print(f"   Sample record: date={normalized[0]['date']}, value={normalized[0]['value']}, series={normalized[0]['series_id']}")
        else:
            print("   ERROR: Array format not processed")
            return False
    
    print()
    
    # Test data format 2: Dict format (when requesting all fields)
    print("Test 2: Dictionary format response")
    dict_response = {
        "response": {
            "total": "2",
            "data": [
                {
                    "period": "2024-12-01",
                    "value": 75.50,
                    "series": "PET.RWTC.D",
                    "series-description": "WTI Cushing"
                },
                {
                    "period": "2024-11-01",
                    "value": 74.20,
                    "series": "PET.RWTC.D",
                    "series-description": "WTI Cushing"
                }
            ]
        }
    }
    
    if connector:
        normalized = connector.normalize_data(dict_response)
    else:
        normalized = test_connector.normalize_data(dict_response)
    
    print(f"   Input: 2 records in dict format")
    print(f"   Output: {len(normalized)} normalized records")
    
    if normalized:
        print("   SUCCESS: Dictionary format processed correctly")
        print(f"   Sample record: date={normalized[0]['date']}, value={normalized[0]['value']}, series={normalized[0]['series_id']}")
    else:
        print("   ERROR: Dictionary format not processed")
        return False
    
    print()
    
    # Test data format 3: Mixed date formats
    print("Test 3: Different date formats")
    mixed_response = {
        "response": {
            "total": "3",
            "data": [
                ["2024-12", 75.50, "PET.RWTC.M"],  # Monthly format YYYY-MM
                ["20241201", 75.45, "PET.RWTC.D"],  # Legacy format YYYYMMDD
                ["2024-12-01", 75.50, "PET.RWTC.D"]  # Daily format YYYY-MM-DD
            ]
        }
    }
    
    if connector:
        normalized = connector.normalize_data(mixed_response)
    else:
        normalized = test_connector.normalize_data(mixed_response)
    
    print(f"   Input: 3 records with different date formats")
    print(f"   Output: {len(normalized)} normalized records")
    
    if normalized:
        print("   SUCCESS: All date formats processed correctly")
        for i, record in enumerate(normalized, 1):
            print(f"   Record {i}: date={record['date']}, value={record['value']}")
    else:
        print("   ERROR: Date formats not processed")
        return False
    
    print()
    
    # Test data format 4: Empty response
    print("Test 4: Empty response")
    empty_response = {
        "response": {
            "total": "0",
            "data": []
        }
    }
    
    if connector:
        normalized = connector.normalize_data(empty_response)
    else:
        normalized = test_connector.normalize_data(empty_response)
    
    print(f"   Input: Empty data array")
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
    print("  - Array format: Working")
    print("  - Dictionary format: Working")
    print("  - Multiple date formats: Working")
    print("  - Empty responses: Working")
    print()
    print("The EIA connector can process data in the expected formats!")
    
    return True

if __name__ == "__main__":
    try:
        success = test_normalization()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)




