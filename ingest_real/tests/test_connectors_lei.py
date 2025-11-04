"""
Tests for LEI connector
"""

import pytest
from ingest_real.connectors.lei_gleif import LEIConnector

class TestLEIConnector:
    """Test cases for LEI connector"""
    
    def test_connector_initialization(self, mock_db_session):
        """Test connector initialization"""
        connector = LEIConnector(mock_db_session)
        assert connector.source_name == "LEI"
        assert connector.client is not None
        assert connector.mapper is not None
    
    def test_fetch_mock_data(self, mock_db_session, sample_lei_data):
        """Test fetching mock LEI data"""
        connector = LEIConnector(mock_db_session)
        
        connector.fetch = lambda **kwargs: sample_lei_data
        
        result = connector.fetch()
        assert "lei-records" in result
        assert len(result["lei-records"]) == 1
        assert result["lei-records"][0]["lei"] == "2138001A2B3C4D5E6F7G8H"
    
    def test_normalize_lei_data(self, mock_db_session, sample_lei_data):
        """Test normalizing LEI data"""
        connector = LEIConnector(mock_db_session)
        
        normalized_rows = list(connector.normalize(sample_lei_data))
        
        assert len(normalized_rows) == 1
        
        record = normalized_rows[0]
        assert record["identifier"] == "2138001A2B3C4D5E6F7G8H"
        assert record["lei"] == "2138001A2B3C4D5E6F7G8H"
        assert record["legal_name"] == "Nigerian National Petroleum Corporation"
        assert record["country"] == "NG"
        assert record["entity_status"] == "ACTIVE"
        assert record["source_name"] == "LEI"
    
    def test_map_to_db(self, mock_db_session, sample_lei_data):
        """Test mapping to database"""
        connector = LEIConnector(mock_db_session)
        
        normalized_rows = list(connector.normalize(sample_lei_data))
        result = connector.map_to_db(normalized_rows)
        
        assert result >= 0
    
    def test_run_ingestion(self, mock_db_session, sample_lei_data):
        """Test complete ingestion pipeline"""
        connector = LEIConnector(mock_db_session)
        
        connector.fetch = lambda **kwargs: sample_lei_data
        
        result = connector.run_ingestion()
        
        assert result["source"] == "LEI"
        assert result["status"] == "success"
        assert result["records_processed"] >= 0



