"""
Tests for OPEC connector
"""

import pytest
from ingest_real.connectors.opec import OPECConnector
from ingest_real.provenance import new_run, provenance_fields

class TestOPECConnector:
    """Test cases for OPEC connector"""
    
    def test_connector_initialization(self, mock_db_session):
        """Test connector initialization"""
        connector = OPECConnector(mock_db_session)
        assert connector.source_name == "OPEC"
        assert connector.client is not None
        assert connector.mapper is not None
    
    def test_fetch_mock_data(self, mock_db_session, sample_opec_data):
        """Test fetching mock OPEC data"""
        connector = OPECConnector(mock_db_session)
        
        # Mock the fetch method to return sample data
        connector.fetch = lambda **kwargs: sample_opec_data
        
        result = connector.fetch()
        assert result["report_type"] == "MOMR"
        assert len(result["data"]) == 2
        assert result["data"][0]["Country"] == "Nigeria"
    
    def test_normalize_opec_data(self, mock_db_session, sample_opec_data):
        """Test normalizing OPEC data"""
        connector = OPECConnector(mock_db_session)
        
        # Generate provenance
        run = new_run("OPEC", "Test run")
        provenance = provenance_fields(
            source_name="OPEC",
            run_id=run.run_id,
            url="https://www.opec.org/",
            unit="bbl"
        )
        
        # Test normalization
        normalized_rows = list(connector.normalize(sample_opec_data))
        
        assert len(normalized_rows) == 2
        
        # Check first record
        first_record = normalized_rows[0]
        assert first_record["country"] == "Nigeria"
        assert first_record["year_month"] == "2024-01"
        assert first_record["volume_bbl"] == 1500000
        assert first_record["product_type"] == "crude_oil"
        assert first_record["source_name"] == "OPEC"
        assert first_record["confidence_score"] == 0.9
    
    def test_map_to_db(self, mock_db_session, sample_opec_data):
        """Test mapping to database"""
        connector = OPECConnector(mock_db_session)
        
        # Normalize data first
        normalized_rows = list(connector.normalize(sample_opec_data))
        
        # Test mapping (would use actual DB in real implementation)
        result = connector.map_to_db(normalized_rows)
        
        # In mock implementation, this would return the count
        assert result >= 0
    
    def test_run_ingestion(self, mock_db_session, sample_opec_data):
        """Test complete ingestion pipeline"""
        connector = OPECConnector(mock_db_session)
        
        # Mock the fetch method
        connector.fetch = lambda **kwargs: sample_opec_data
        
        result = connector.run_ingestion()
        
        assert result["source"] == "OPEC"
        assert result["status"] == "success"
        assert result["records_processed"] >= 0
        assert result["error"] is None
    
    def test_error_handling(self, mock_db_session):
        """Test error handling in ingestion"""
        connector = OPECConnector(mock_db_session)
        
        # Mock fetch to raise exception
        connector.fetch = lambda **kwargs: (_ for _ in ()).throw(Exception("Test error"))
        
        result = connector.run_ingestion()
        
        assert result["source"] == "OPEC"
        assert result["status"] == "failed"
        assert result["error"] is not None



