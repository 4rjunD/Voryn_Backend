"""
Tests for JODI connector
"""

import pytest
from ingest_real.connectors.jodi import JODIConnector

class TestJODIConnector:
    """Test cases for JODI connector"""
    
    def test_connector_initialization(self, mock_db_session):
        """Test connector initialization"""
        connector = JODIConnector(mock_db_session)
        assert connector.source_name == "JODI"
        assert connector.client is not None
        assert connector.production_mapper is not None
        assert connector.external_mapper is not None
    
    def test_fetch_mock_data(self, mock_db_session, sample_jodi_data):
        """Test fetching mock JODI data"""
        connector = JODIConnector(mock_db_session)
        
        # Mock the fetch method
        connector.fetch = lambda **kwargs: sample_jodi_data
        
        result = connector.fetch(country="NGA", start_date="2024-01", end_date="2024-01")
        assert result["country"] == "NGA"
        assert len(result["data"]) == 1
        assert result["data"][0]["period"] == "2024-01"
    
    def test_normalize_jodi_data(self, mock_db_session, sample_jodi_data):
        """Test normalizing JODI data"""
        connector = JODIConnector(mock_db_session)
        
        normalized_rows = list(connector.normalize(sample_jodi_data))
        
        # Should have production and external data records
        assert len(normalized_rows) > 0
        
        # Check for production record
        production_records = [r for r in normalized_rows if "volume_bbl" in r]
        assert len(production_records) > 0
        
        # Check for external data records
        external_records = [r for r in normalized_rows if "metric" in r]
        assert len(external_records) > 0
        
        # Verify data structure
        first_record = normalized_rows[0]
        assert "source_name" in first_record
        assert "ingestion_run_id" in first_record
        assert first_record["source_name"] == "JODI"
    
    def test_map_to_db(self, mock_db_session, sample_jodi_data):
        """Test mapping to database"""
        connector = JODIConnector(mock_db_session)
        
        normalized_rows = list(connector.normalize(sample_jodi_data))
        result = connector.map_to_db(normalized_rows)
        
        assert result >= 0
    
    def test_run_ingestion(self, mock_db_session, sample_jodi_data):
        """Test complete ingestion pipeline"""
        connector = JODIConnector(mock_db_session)
        
        connector.fetch = lambda **kwargs: sample_jodi_data
        
        result = connector.run_ingestion(country="NGA", start_date="2024-01", end_date="2024-01")
        
        assert result["source"] == "JODI"
        assert result["status"] == "success"
        assert result["records_processed"] >= 0



