"""
Tests for UN Comtrade connector.
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, date
import json

from ..discoverers.comtrade import ComtradeDiscoverer
from ..provenance import ProvenanceTracker
from ..mappers.trade_data import TradeDataMapper


class TestComtradeDiscoverer:
    """Test cases for ComtradeDiscoverer."""
    
    @pytest.fixture
    def mock_config(self):
        """Mock configuration for testing."""
        return {
            'base_url': 'https://comtradeapi.un.org/data',
            'rate_limit': 1.0,
            'timeout': 30,
            'retry_attempts': 3,
            'user_agent': 'Voryn-DataIngestion/1.0'
        }
    
    @pytest.fixture
    def mock_provenance_tracker(self):
        """Mock provenance tracker for testing."""
        tracker = Mock(spec=ProvenanceTracker)
        tracker.record_provenance = Mock()
        return tracker
    
    @pytest.fixture
    def discoverer(self, mock_config, mock_provenance_tracker):
        """Create ComtradeDiscoverer instance for testing."""
        return ComtradeDiscoverer(mock_config, mock_provenance_tracker)
    
    def test_init(self, discoverer):
        """Test ComtradeDiscoverer initialization."""
        assert discoverer.config == mock_config
        assert discoverer.provenance_tracker == mock_provenance_tracker
        assert discoverer.currency_converter is not None
        assert discoverer.unit_converter is not None
    
    def test_oil_hs_codes(self, discoverer):
        """Test that oil HS codes are properly defined."""
        assert '270900' in discoverer.OIL_HS_CODES
        assert '271000' in discoverer.OIL_HS_CODES
        assert discoverer.OIL_HS_CODES['270900'] == 'Crude petroleum oils'
        assert discoverer.OIL_HS_CODES['271000'] == 'Petroleum oils, not crude'
    
    @pytest.mark.asyncio
    async def test_discover_trade_flows_success(self, discoverer):
        """Test successful trade flow discovery."""
        # Mock HTTP client response
        mock_response = {
            'status_code': 200,
            'data': {
                'data': [
                    {
                        'tradeFlow': '1',
                        'reporterCode': 'NGA',
                        'partnerCode': 'USA',
                        'period': '202301',
                        'tradeValue': 1000000,
                        'netweight': 1000,
                        'quantity': 1000,
                        'qtyUnit': 'kg',
                        'currency': 'USD'
                    },
                    {
                        'tradeFlow': '2',
                        'reporterCode': 'NGA',
                        'partnerCode': 'USA',
                        'period': '202301',
                        'tradeValue': 500000,
                        'netweight': 500,
                        'quantity': 500,
                        'qtyUnit': 'kg',
                        'currency': 'USD'
                    }
                ]
            }
        }
        
        with patch.object(discoverer.http_client, 'get', new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_response
            
            result = await discoverer.discover_trade_flows(
                reporter_countries=['NGA'],
                hs_codes=['270900'],
                start_date='2023-01',
                end_date='2023-01'
            )
            
            assert len(result) == 2
            assert all(record['hs_code'] == '270900' for record in result)
            assert all(record['reporter_country'] == 'NGA' for record in result)
            assert any(record['trade_flow'] == 'import' for record in result)
            assert any(record['trade_flow'] == 'export' for record in result)
    
    @pytest.mark.asyncio
    async def test_discover_trade_flows_api_error(self, discoverer):
        """Test handling of API errors."""
        mock_response = {
            'status_code': 400,
            'error': 'Invalid parameters'
        }
        
        with patch.object(discoverer.http_client, 'get', new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_response
            
            result = await discoverer.discover_trade_flows(
                reporter_countries=['NGA'],
                hs_codes=['270900'],
                start_date='2023-01',
                end_date='2023-01'
            )
            
            assert result == []
    
    @pytest.mark.asyncio
    async def test_discover_trade_flows_exception(self, discoverer):
        """Test handling of exceptions during discovery."""
        with patch.object(discoverer.http_client, 'get', new_callable=AsyncMock) as mock_get:
            mock_get.side_effect = Exception("Network error")
            
            result = await discoverer.discover_trade_flows(
                reporter_countries=['NGA'],
                hs_codes=['270900'],
                start_date='2023-01',
                end_date='2023-01'
            )
            
            assert result == []
    
    def test_generate_periods(self, discoverer):
        """Test period generation for API calls."""
        periods = discoverer._generate_periods('2023-01', '2023-03')
        expected_periods = ['202301', '202302', '202303']
        assert periods == ','.join(expected_periods)
    
    def test_normalize_trade_record(self, discoverer):
        """Test trade record normalization."""
        raw_record = {
            'tradeFlow': '1',
            'reporterCode': 'NGA',
            'partnerCode': 'USA',
            'period': '202301',
            'tradeValue': 1000000,
            'netweight': 1000,
            'quantity': 1000,
            'qtyUnit': 'kg',
            'currency': 'USD'
        }
        
        normalized = discoverer._normalize_trade_record(raw_record, '270900')
        
        assert normalized is not None
        assert normalized['year_month'] == '2023-01'
        assert normalized['hs_code'] == '270900'
        assert normalized['trade_flow'] == 'import'
        assert normalized['reporter_country'] == 'NGA'
        assert normalized['partner_country'] == 'USA'
        assert normalized['trade_value_usd'] == 1000000
        assert normalized['quantity_kg'] == 1000
        assert normalized['original_currency'] == 'USD'
        assert normalized['original_units'] == 'kg'
        assert normalized['confidence_score'] == 0.9
        assert normalized['data_completeness'] == 1.0
        assert normalized['imputation_flag'] == False
    
    def test_normalize_trade_record_invalid(self, discoverer):
        """Test normalization of invalid trade record."""
        invalid_record = {
            'tradeFlow': '1',
            'reporterCode': 'NGA',
            # Missing required fields
        }
        
        normalized = discoverer._normalize_trade_record(invalid_record, '270900')
        assert normalized is None
    
    @pytest.mark.asyncio
    async def test_get_available_countries(self, discoverer):
        """Test fetching available countries."""
        mock_response = {
            'status_code': 200,
            'data': {
                'results': [
                    {'id': 'NGA', 'text': 'Nigeria', 'iso3': 'NGA'},
                    {'id': 'GHA', 'text': 'Ghana', 'iso3': 'GHA'},
                    {'id': 'KEN', 'text': 'Kenya', 'iso3': 'KEN'}
                ]
            }
        }
        
        with patch.object(discoverer.http_client, 'get', new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_response
            
            countries = await discoverer.get_available_countries()
            
            assert len(countries) == 3
            assert countries[0]['code'] == 'NGA'
            assert countries[0]['name'] == 'Nigeria'
            assert countries[0]['iso3'] == 'NGA'
    
    @pytest.mark.asyncio
    async def test_get_available_products(self, discoverer):
        """Test fetching available products."""
        mock_response = {
            'status_code': 200,
            'data': {
                'results': [
                    {'id': '270900', 'text': 'Crude petroleum oils', 'level': 4},
                    {'id': '271000', 'text': 'Petroleum oils, not crude', 'level': 4},
                    {'id': '271112', 'text': 'Propane', 'level': 4}
                ]
            }
        }
        
        with patch.object(discoverer.http_client, 'get', new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_response
            
            products = await discoverer.get_available_products('27')
            
            assert len(products) == 3
            assert products[0]['code'] == '270900'
            assert products[0]['name'] == 'Crude petroleum oils'
            assert products[0]['level'] == 4
    
    def test_create_provenance(self, discoverer, mock_provenance_tracker):
        """Test provenance record creation."""
        run_id = 'test-run-123'
        source_url = 'https://comtradeapi.un.org/data/get'
        
        provenance = discoverer.create_provenance(run_id, source_url)
        
        assert provenance is not None
        mock_provenance_tracker.record_provenance.assert_called_once_with(
            run_id=run_id,
            source_name='UN Comtrade',
            source_url=source_url,
            raw_blob_path=None,
            license_terms='https://comtrade.un.org/terms/',
            original_currency='USD',
            original_units='kg',
            confidence_score=0.9,
            data_completeness=1.0,
            imputation_flag=False
        )


class TestTradeDataMapper:
    """Test cases for TradeDataMapper."""
    
    @pytest.fixture
    def mapper(self):
        """Create TradeDataMapper instance for testing."""
        return TradeDataMapper()
    
    @pytest.fixture
    def sample_comtrade_records(self):
        """Sample Comtrade records for testing."""
        return [
            {
                'year_month': '2023-01',
                'hs_code': '270900',
                'trade_flow': 'import',
                'reporter_country': 'NGA',
                'partner_country': 'USA',
                'trade_value_usd': 1000000,
                'quantity_kg': 1000,
                'netweight_kg': 1000,
                'original_currency': 'USD',
                'original_units': 'kg',
                'confidence_score': 0.9,
                'data_completeness': 1.0,
                'imputation_flag': False
            },
            {
                'year_month': '2023-01',
                'hs_code': '271000',
                'trade_flow': 'export',
                'reporter_country': 'NGA',
                'partner_country': 'USA',
                'trade_value_usd': 500000,
                'quantity_kg': 500,
                'netweight_kg': 500,
                'original_currency': 'USD',
                'original_units': 'kg',
                'confidence_score': 0.9,
                'data_completeness': 1.0,
                'imputation_flag': False
            }
        ]
    
    @pytest.fixture
    def sample_provenance(self):
        """Sample provenance data for testing."""
        return {
            'source_name': 'UN Comtrade',
            'source_url': 'https://comtradeapi.un.org/data/get',
            'fetch_timestamp': datetime.utcnow().isoformat(),
            'run_id': 'test-run-123',
            'raw_blob_path': None,
            'license_terms': 'https://comtrade.un.org/terms/'
        }
    
    def test_map_comtrade_data(self, mapper, sample_comtrade_records, sample_provenance):
        """Test mapping Comtrade data to Voryn schema."""
        mapped_records = mapper.map_comtrade_data(sample_comtrade_records, sample_provenance)
        
        assert len(mapped_records) == 2
        
        # Check first record
        record1 = mapped_records[0]
        assert record1['year_month'] == '2023-01'
        assert record1['hs_code'] == '270900'
        assert record1['trade_flow'] == 'import'
        assert record1['reporter_country'] == 'NGA'
        assert record1['partner_country'] == 'USA'
        assert record1['trade_value_usd'] == 1000000
        assert record1['quantity_kg'] == 1000
        assert record1['source_name'] == 'UN Comtrade'
        assert record1['run_id'] == 'test-run-123'
        assert record1['confidence_score'] == 0.9
        assert record1['hs_code_description'] == 'Crude petroleum oils'
        
        # Check second record
        record2 = mapped_records[1]
        assert record2['hs_code'] == '271000'
        assert record2['trade_flow'] == 'export'
        assert record2['hs_code_description'] == 'Petroleum oils, not crude'
    
    def test_map_comtrade_data_invalid(self, mapper, sample_provenance):
        """Test mapping with invalid records."""
        invalid_records = [
            {
                'year_month': '2023-01',
                'hs_code': '270900',
                # Missing required fields
            }
        ]
        
        mapped_records = mapper.map_comtrade_data(invalid_records, sample_provenance)
        assert len(mapped_records) == 0
    
    def test_map_aggregated_data(self, mapper, sample_provenance):
        """Test mapping aggregated data."""
        aggregated_records = [
            {
                'year_month': '2023-01',
                'hs_code': '270900',
                'trade_flow': 'import',
                'reporter_country': 'NGA',
                'partner_country': 'USA',
                'trade_value_usd': 1000000,
                'quantity_kg': 1000,
                'netweight_kg': 1000,
                'original_currency': 'USD',
                'original_units': 'kg',
                'confidence_score': 0.7,  # Lower confidence for aggregated
                'data_completeness': 0.8,
                'imputation_flag': False
            }
        ]
        
        mapped_records = mapper.map_aggregated_data(aggregated_records, sample_provenance)
        
        assert len(mapped_records) == 1
        record = mapped_records[0]
        assert record['company_id'] is None  # No specific company for aggregated data
        assert record['confidence_score'] == 0.7
        assert record['data_completeness'] == 0.8
    
    def test_validate_record_valid(self, mapper):
        """Test validation of valid record."""
        valid_record = {
            'year_month': '2023-01',
            'hs_code': '270900',
            'trade_flow': 'import',
            'reporter_country': 'NGA',
            'trade_value_usd': 1000000,
            'source_name': 'UN Comtrade',
            'run_id': 'test-run-123'
        }
        
        assert mapper._validate_record(valid_record) == True
    
    def test_validate_record_invalid(self, mapper):
        """Test validation of invalid record."""
        invalid_record = {
            'year_month': '2023-01',
            'hs_code': '270900',
            # Missing required fields
        }
        
        assert mapper._validate_record(invalid_record) == False
    
    def test_validate_record_invalid_trade_value(self, mapper):
        """Test validation with invalid trade value."""
        invalid_record = {
            'year_month': '2023-01',
            'hs_code': '270900',
            'trade_flow': 'import',
            'reporter_country': 'NGA',
            'trade_value_usd': 'invalid',  # Invalid type
            'source_name': 'UN Comtrade',
            'run_id': 'test-run-123'
        }
        
        assert mapper._validate_record(invalid_record) == False
    
    def test_create_summary_statistics(self, mapper, sample_comtrade_records):
        """Test creation of summary statistics."""
        mapped_records = [
            {
                'year_month': '2023-01',
                'hs_code': '270900',
                'trade_flow': 'import',
                'reporter_country': 'NGA',
                'partner_country': 'USA',
                'trade_value_usd': 1000000,
                'quantity_kg': 1000,
                'netweight_kg': 1000,
                'source_name': 'UN Comtrade',
                'run_id': 'test-run-123'
            },
            {
                'year_month': '2023-01',
                'hs_code': '271000',
                'trade_flow': 'export',
                'reporter_country': 'NGA',
                'partner_country': 'USA',
                'trade_value_usd': 500000,
                'quantity_kg': 500,
                'netweight_kg': 500,
                'source_name': 'UN Comtrade',
                'run_id': 'test-run-123'
            }
        ]
        
        summary = mapper.create_summary_statistics(mapped_records)
        
        assert summary['total_records'] == 2
        assert summary['total_value_usd'] == 1500000
        assert summary['total_quantity_kg'] == 1500
        assert summary['import_records'] == 1
        assert summary['export_records'] == 1
        assert summary['hs_code_distribution']['270900'] == 1
        assert summary['hs_code_distribution']['271000'] == 1
        assert summary['country_distribution']['NGA'] == 2
        assert summary['date_range']['start'] == '2023-01'
        assert summary['date_range']['end'] == '2023-01'
    
    def test_create_summary_statistics_empty(self, mapper):
        """Test summary statistics for empty records."""
        summary = mapper.create_summary_statistics([])
        assert summary == {}


if __name__ == '__main__':
    pytest.main([__file__])
