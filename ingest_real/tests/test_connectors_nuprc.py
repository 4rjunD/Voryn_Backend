"""
Tests for NUPRC connector
"""

import pytest
from ingest_real.connectors.nuprc import NUPRCConnector

class TestNUPRCConnector:
    """Test cases for NUPRC connector"""
    
    def test_connector_initialization(self, mock_db_session):
        """Test connector initialization"""
        connector = NUPRCConnector(mock_db_session)
        assert connector.source_name == "NUPRC"
        assert connector.client is not None
        assert connector.production_mapper is not None
        assert connector.trade_mapper is not None
    
    def test_fetch_mock_data(self, mock_db_session, sample_nuprc_data):
        """Test fetching mock NUPRC data"""
        connector = NUPRCConnector(mock_db_session)
        
        connector.fetch = lambda **kwargs: sample_nuprc_data
        
        result = connector.fetch(report_type="monthly_production")
        assert result["report_type"] == "monthly_production"
        assert result["country"] == "Nigeria"
        assert len(result["data"]) == 1
        assert result["data"][0]["field_name"] == "Bonny Terminal"
    
    def test_normalize_nuprc_data(self, mock_db_session, sample_nuprc_data):
        """Test normalizing NUPRC data"""
        connector = NUPRCConnector(mock_db_session)
        
        normalized_rows = list(connector.normalize(sample_nuprc_data))
        
        assert len(normalized_rows) == 1
        
        record = normalized_rows[0]
        assert record["country"] == "NGA"
        assert record["year_month"] == "2024-01"
        assert record["volume_bbl"] == 30000000
        assert record["field_name"] == "Bonny Terminal"
        assert record["product_type"] == "crude_oil"
        assert record["source_name"] == "NUPRC"
    
    def test_map_to_db(self, mock_db_session, sample_nuprc_data):
        """Test mapping to database"""
        connector = NUPRCConnector(mock_db_session)
        
        normalized_rows = list(connector.normalize(sample_nuprc_data))
        result = connector.map_to_db(normalized_rows)
        
        assert result >= 0
    
    def test_run_ingestion(self, mock_db_session, sample_nuprc_data):
        """Test complete ingestion pipeline"""
        connector = NUPRCConnector(mock_db_session)
        
        connector.fetch = lambda **kwargs: sample_nuprc_data
        
        result = connector.run_ingestion(report_type="monthly_production")
        
        assert result["source"] == "NUPRC"
        assert result["status"] == "success"
        assert result["records_processed"] >= 0



