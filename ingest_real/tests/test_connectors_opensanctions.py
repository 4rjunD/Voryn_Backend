"""
Tests for OpenSanctions connector
"""

import pytest
from ingest_real.connectors.opensanctions import OpenSanctionsConnector

class TestOpenSanctionsConnector:
    """Test cases for OpenSanctions connector"""
    
    def test_connector_initialization(self, mock_db_session):
        """Test connector initialization"""
        connector = OpenSanctionsConnector(mock_db_session)
        assert connector.source_name == "OSAN"
        assert connector.client is not None
        assert connector.companies_mapper is not None
        assert connector.external_mapper is not None
    
    def test_fetch_mock_data(self, mock_db_session, sample_opensanctions_data):
        """Test fetching mock OpenSanctions data"""
        connector = OpenSanctionsConnector(mock_db_session)
        
        connector.fetch = lambda **kwargs: sample_opensanctions_data
        
        result = connector.fetch(entity_type="entity")
        assert result["entity_type"] == "entity"
        assert len(result["results"]) == 1
        assert result["results"][0]["name"] == "Rosneft Oil Company"
    
    def test_normalize_opensanctions_data(self, mock_db_session, sample_opensanctions_data):
        """Test normalizing OpenSanctions data"""
        connector = OpenSanctionsConnector(mock_db_session)
        
        normalized_rows = list(connector.normalize(sample_opensanctions_data))
        
        # Should have company and external data records
        assert len(normalized_rows) == 2  # 1 company + 1 external record
        
        # Check company record
        company_records = [r for r in normalized_rows if "legal_name" in r]
        assert len(company_records) == 1
        
        company_record = company_records[0]
        assert company_record["identifier"] == "os-001"
        assert company_record["legal_name"] == "Rosneft Oil Company"
        assert company_record["country"] == "RU"
        assert len(company_record["sanctions_flags"]) == 1
        assert company_record["source_name"] == "OSAN"
        
        # Check external record
        external_records = [r for r in normalized_rows if "metric" in r]
        assert len(external_records) == 1
        
        external_record = external_records[0]
        assert external_record["source"] == "OSAN"
        assert external_record["metric"] == "sanctions_status"
        assert external_record["value"] == 1.0
        assert external_record["facility_name"] == "Rosneft Oil Company"
    
    def test_map_to_db(self, mock_db_session, sample_opensanctions_data):
        """Test mapping to database"""
        connector = OpenSanctionsConnector(mock_db_session)
        
        normalized_rows = list(connector.normalize(sample_opensanctions_data))
        result = connector.map_to_db(normalized_rows)
        
        assert result >= 0
    
    def test_run_ingestion(self, mock_db_session, sample_opensanctions_data):
        """Test complete ingestion pipeline"""
        connector = OpenSanctionsConnector(mock_db_session)
        
        connector.fetch = lambda **kwargs: sample_opensanctions_data
        
        result = connector.run_ingestion(entity_type="entity")
        
        assert result["source"] == "OSAN"
        assert result["status"] == "success"
        assert result["records_processed"] >= 0



