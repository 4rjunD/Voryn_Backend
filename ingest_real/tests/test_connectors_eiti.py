"""
Tests for EITI connector
"""

import pytest
from ingest_real.connectors.eiti import EITIConnector

class TestEITIConnector:
    """Test cases for EITI connector"""
    
    def test_connector_initialization(self, mock_db_session):
        """Test connector initialization"""
        connector = EITIConnector(mock_db_session)
        assert connector.source_name == "EITI"
        assert connector.client is not None
        assert connector.tax_mapper is not None
        assert connector.companies_mapper is not None
    
    def test_fetch_mock_data(self, mock_db_session, sample_eiti_data):
        """Test fetching mock EITI data"""
        connector = EITIConnector(mock_db_session)
        
        connector.fetch = lambda **kwargs: sample_eiti_data
        
        result = connector.fetch(country="Nigeria", start_year=2023, end_year=2023)
        assert result["country"] == "Nigeria"
        assert len(result["payments"]) == 1
        assert result["payments"][0]["company_name"] == "Nigerian National Petroleum Corporation"
    
    def test_normalize_eiti_data(self, mock_db_session, sample_eiti_data):
        """Test normalizing EITI data"""
        connector = EITIConnector(mock_db_session)
        
        normalized_rows = list(connector.normalize(sample_eiti_data))
        
        # Should have both tax and company records
        assert len(normalized_rows) == 2  # 1 tax + 1 company record
        
        # Check tax record
        tax_records = [r for r in normalized_rows if "reported_tax_usd" in r]
        assert len(tax_records) == 1
        
        tax_record = tax_records[0]
        assert tax_record["country"] == "NGA"
        assert tax_record["fiscal_year"] == 2023
        assert tax_record["reported_tax_usd"] == 2500000000
        assert tax_record["payment_type"] == "royalties"
        
        # Check company record
        company_records = [r for r in normalized_rows if "legal_name" in r]
        assert len(company_records) == 1
        
        company_record = company_records[0]
        assert company_record["legal_name"] == "Nigerian National Petroleum Corporation"
        assert company_record["country"] == "NGA"
        assert company_record["sector"] == "Oil & Gas"
    
    def test_map_to_db(self, mock_db_session, sample_eiti_data):
        """Test mapping to database"""
        connector = EITIConnector(mock_db_session)
        
        normalized_rows = list(connector.normalize(sample_eiti_data))
        result = connector.map_to_db(normalized_rows)
        
        assert result >= 0
    
    def test_run_ingestion(self, mock_db_session, sample_eiti_data):
        """Test complete ingestion pipeline"""
        connector = EITIConnector(mock_db_session)
        
        connector.fetch = lambda **kwargs: sample_eiti_data
        
        result = connector.run_ingestion(country="Nigeria", start_year=2023, end_year=2023)
        
        assert result["source"] == "EITI"
        assert result["status"] == "success"
        assert result["records_processed"] >= 0



