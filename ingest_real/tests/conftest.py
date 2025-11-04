"""
Pytest configuration and fixtures for Voryn ingestion tests
"""

import pytest
import json
from pathlib import Path
from typing import Dict, Any, Optional

@pytest.fixture
def mock_db_session():
    """Mock database session for testing"""
    return None

@pytest.fixture
def sample_opec_data():
    """Sample OPEC data for testing"""
    return {
        "report_type": "MOMR",
        "data": [
            {
                "Country": "Nigeria",
                "Period": "2024-01",
                "Production_bbl": 1500000,
                "Field": "Bonny Terminal"
            },
            {
                "Country": "Angola", 
                "Period": "2024-01",
                "Production_bbl": 1200000,
                "Field": "Cabinda Terminal"
            }
        ]
    }

@pytest.fixture
def sample_jodi_data():
    """Sample JODI data for testing"""
    return {
        "country": "NGA",
        "data": [
            {
                "period": "2024-01",
                "crude_oil_production": 1500000,
                "crude_oil_consumption": 800000,
                "crude_oil_exports": 700000,
                "unit": "bbl"
            }
        ]
    }

@pytest.fixture
def sample_eiti_data():
    """Sample EITI data for testing"""
    return {
        "country": "Nigeria",
        "payments": [
            {
                "company_name": "Nigerian National Petroleum Corporation",
                "payment_type": "royalties",
                "fiscal_year": 2023,
                "amount_usd": 2500000000,
                "currency": "USD",
                "government_entity": "Federal Government of Nigeria"
            }
        ]
    }

@pytest.fixture
def sample_lei_data():
    """Sample LEI data for testing"""
    return {
        "lei-records": [
            {
                "lei": "2138001A2B3C4D5E6F7G8H",
                "entity": {
                    "legalName": {"name": "Nigerian National Petroleum Corporation"},
                    "legalAddress": {
                        "country": "NG",
                        "region": "Lagos",
                        "city": "Lagos"
                    },
                    "legalJurisdiction": "NG",
                    "entityStatus": "ACTIVE"
                }
            }
        ]
    }

@pytest.fixture
def sample_companies_house_data():
    """Sample UK Companies House data for testing"""
    return {
        "company_number": "00123456",
        "company_name": "Shell UK Limited",
        "company_status": "active",
        "registered_office_address": {
            "address_line_1": "Shell Centre",
            "locality": "London",
            "postal_code": "SE1 7NA",
            "country": "England"
        }
    }

@pytest.fixture
def sample_nuprc_data():
    """Sample NUPRC data for testing"""
    return {
        "report_type": "monthly_production",
        "country": "Nigeria",
        "data": [
            {
                "period": "2024-01",
                "field_name": "Bonny Terminal",
                "company": "Shell Petroleum Development Company",
                "total_production_bbl": 30000000,
                "unit": "bbl"
            }
        ]
    }

@pytest.fixture
def sample_ghgrp_data():
    """Sample GHGRP data for testing"""
    return {
        "year": 2023,
        "facility_type": "refinery",
        "facilities": [
            {
                "facility_id": "1000001",
                "facility_name": "ExxonMobil Baytown Refinery",
                "parent_company": "ExxonMobil Corporation",
                "state": "TX",
                "emissions": {
                    "total_emissions_mtco2e": 8635000
                }
            }
        ]
    }

@pytest.fixture
def sample_opensanctions_data():
    """Sample OpenSanctions data for testing"""
    return {
        "entity_type": "entity",
        "results": [
            {
                "id": "os-001",
                "name": "Rosneft Oil Company",
                "entity_type": "entity",
                "country": "RU",
                "sanctions": [
                    {
                        "authority": "US Treasury",
                        "program": "Russia Sanctions",
                        "status": "active"
                    }
                ]
            }
        ]
    }

@pytest.fixture
def sample_aishub_data():
    """Sample AIS Hub data for testing"""
    return {
        "vessel_type": "tanker",
        "data": [
            {
                "vessel_id": "AIS001",
                "vessel_name": "Tanker Alpha",
                "port_name": "Port of Lagos",
                "country": "Nigeria",
                "arrival_date": "2024-01-15",
                "dwt": 150000,
                "cargo_type": "crude_oil"
            }
        ]
    }



