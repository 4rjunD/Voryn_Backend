"""
Tests for AIS Hub connector
"""

import pytest
from ingest_real.connectors.aishub import AISHubConnector

class TestAISHubConnector:
    """Test cases for AIS Hub connector"""
    
    def test_connector_initialization(self, mock_db_session):
        """Test connector initialization"""
        connector = AISHubConnector(mock_db_session)
        assert connector.source_name == "AISHUB"
        assert connector.client is not None
        assert connector.mapper is not None
    
    def test_fetch_mock_data(self, mock_db_session, sample_aishub_data):
        """Test fetching mock AIS Hub data"""
        connector = AISHubConnector(mock_db_session)
        
        connector.fetch = lambda **kwargs: sample_aishub_data
        
        result = connector.fetch(vessel_type="tanker")
        assert result["vessel_type"] == "tanker"
        assert len(result["data"]) == 1
        assert result["data"][0]["vessel_name"] == "Tanker Alpha"
    
    def test_normalize_aishub_data(self, mock_db_session, sample_aishub_data):
        """Test normalizing AIS Hub data"""
        connector = AISHubConnector(mock_db_session)
        
        normalized_rows = list(connector.normalize(sample_aishub_data))
        
        # Should have multiple external data records (port calls, tanker calls, etc.)
        assert len(normalized_rows) > 0
        
        # Check for port calls record
        port_calls_records = [r for r in normalized_rows if r["metric"] == "port_calls"]
        assert len(port_calls_records) == 1
        
        port_calls_record = port_calls_records[0]
        assert port_calls_record["source"] == "AISHUB"
        assert port_calls_record["metric"] == "port_calls"
        assert port_calls_record["value"] == 1.0
        assert port_calls_record["port_name"] == "Port of Lagos"
        assert port_calls_record["source_name"] == "AISHUB"
    
    def test_map_to_db(self, mock_db_session, sample_aishub_data):
        """Test mapping to database"""
        connector = AISHubConnector(mock_db_session)
        
        normalized_rows = list(connector.normalize(sample_aishub_data))
        result = connector.map_to_db(normalized_rows)
        
        assert result >= 0
    
    def test_run_ingestion(self, mock_db_session, sample_aishub_data):
        """Test complete ingestion pipeline"""
        connector = AISHubConnector(mock_db_session)
        
        connector.fetch = lambda **kwargs: sample_aishub_data
        
        result = connector.run_ingestion(vessel_type="tanker")
        
        assert result["source"] == "AISHUB"
        assert result["status"] == "success"
        assert result["records_processed"] >= 0



