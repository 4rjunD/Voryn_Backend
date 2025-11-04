"""
Tests for GHGRP connector
"""

import pytest
from ingest_real.connectors.ghgrp import GHGRPConnector

class TestGHGRPConnector:
    """Test cases for GHGRP connector"""
    
    def test_connector_initialization(self, mock_db_session):
        """Test connector initialization"""
        connector = GHGRPConnector(mock_db_session)
        assert connector.source_name == "GHGRP"
        assert connector.client is not None
        assert connector.external_mapper is not None
        assert connector.companies_mapper is not None
    
    def test_fetch_mock_data(self, mock_db_session, sample_ghgrp_data):
        """Test fetching mock GHGRP data"""
        connector = GHGRPConnector(mock_db_session)
        
        connector.fetch = lambda **kwargs: sample_ghgrp_data
        
        result = connector.fetch(year=2023, facility_type="refinery")
        assert result["year"] == 2023
        assert result["facility_type"] == "refinery"
        assert len(result["facilities"]) == 1
        assert result["facilities"][0]["facility_name"] == "ExxonMobil Baytown Refinery"
    
    def test_normalize_ghgrp_data(self, mock_db_session, sample_ghgrp_data):
        """Test normalizing GHGRP data"""
        connector = GHGRPConnector(mock_db_session)
        
        normalized_rows = list(connector.normalize(sample_ghgrp_data))
        
        # Should have external data and company records
        assert len(normalized_rows) > 0
        
        # Check for external data records
        external_records = [r for r in normalized_rows if "metric" in r]
        assert len(external_records) > 0
        
        # Check for company records
        company_records = [r for r in normalized_rows if "legal_name" in r]
        assert len(company_records) > 0
        
        # Verify external data structure
        external_record = external_records[0]
        assert external_record["source"] == "GHGRP"
        assert external_record["metric"] in ["ghg_emissions", "co2_emissions", "refinery_throughput"]
        assert external_record["facility_name"] == "ExxonMobil Baytown Refinery"
        assert external_record["source_name"] == "GHGRP"
    
    def test_map_to_db(self, mock_db_session, sample_ghgrp_data):
        """Test mapping to database"""
        connector = GHGRPConnector(mock_db_session)
        
        normalized_rows = list(connector.normalize(sample_ghgrp_data))
        result = connector.map_to_db(normalized_rows)
        
        assert result >= 0
    
    def test_run_ingestion(self, mock_db_session, sample_ghgrp_data):
        """Test complete ingestion pipeline"""
        connector = GHGRPConnector(mock_db_session)
        
        connector.fetch = lambda **kwargs: sample_ghgrp_data
        
        result = connector.run_ingestion(year=2023, facility_type="refinery")
        
        assert result["source"] == "GHGRP"
        assert result["status"] == "success"
        assert result["records_processed"] >= 0



