"""
Tests for UK Companies House connector
"""

import pytest
from ingest_real.connectors.companies_house import CompaniesHouseConnector

class TestCompaniesHouseConnector:
    """Test cases for UK Companies House connector"""
    
    def test_connector_initialization(self, mock_db_session):
        """Test connector initialization"""
        connector = CompaniesHouseConnector(mock_db_session)
        assert connector.source_name == "UKCH"
        assert connector.client is not None
        assert connector.mapper is not None
    
    def test_fetch_mock_data(self, mock_db_session, sample_companies_house_data):
        """Test fetching mock Companies House data"""
        connector = CompaniesHouseConnector(mock_db_session)
        
        connector.fetch = lambda **kwargs: sample_companies_house_data
        
        result = connector.fetch(company_number="00123456")
        assert result["company_number"] == "00123456"
        assert result["company_name"] == "Shell UK Limited"
        assert result["company_status"] == "active"
    
    def test_normalize_companies_house_data(self, mock_db_session, sample_companies_house_data):
        """Test normalizing Companies House data"""
        connector = CompaniesHouseConnector(mock_db_session)
        
        normalized_rows = list(connector.normalize(sample_companies_house_data))
        
        assert len(normalized_rows) == 1
        
        record = normalized_rows[0]
        assert record["identifier"] == "00123456"
        assert record["legal_name"] == "Shell UK Limited"
        assert record["country"] == "GBR"
        assert record["registration_number"] == "00123456"
        assert record["company_status"] == "active"
        assert record["source_name"] == "UKCH"
    
    def test_map_to_db(self, mock_db_session, sample_companies_house_data):
        """Test mapping to database"""
        connector = CompaniesHouseConnector(mock_db_session)
        
        normalized_rows = list(connector.normalize(sample_companies_house_data))
        result = connector.map_to_db(normalized_rows)
        
        assert result >= 0
    
    def test_run_ingestion(self, mock_db_session, sample_companies_house_data):
        """Test complete ingestion pipeline"""
        connector = CompaniesHouseConnector(mock_db_session)
        
        connector.fetch = lambda **kwargs: sample_companies_house_data
        
        result = connector.run_ingestion(company_number="00123456")
        
        assert result["source"] == "UKCH"
        assert result["status"] == "success"
        assert result["records_processed"] >= 0



