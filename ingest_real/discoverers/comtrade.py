"""
UN Comtrade API discoverer for global trade data.
"""

import asyncio
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, date
import logging

from ..fetchers import HTTPClient
from ..provenance import ProvenanceTracker, DataProvenance
from ..normalizers.currency import CurrencyConverter
from ..normalizers.units import UnitConverter

logger = logging.getLogger(__name__)


class ComtradeDiscoverer:
    """Discovers and fetches trade data from UN Comtrade API."""
    
    # HS codes for oil and gas products
    OIL_HS_CODES = {
        '270900': 'Crude petroleum oils',
        '271000': 'Petroleum oils, not crude',
        '271112': 'Propane',
        '271113': 'Butane',
        '271311': 'Petroleum coke',
        '271320': 'Petroleum bitumen',
        '271390': 'Other petroleum products'
    }
    
    def __init__(self, config: Dict[str, Any], provenance_tracker: ProvenanceTracker):
        self.config = config
        self.provenance_tracker = provenance_tracker
        self.currency_converter = CurrencyConverter()
        self.unit_converter = UnitConverter()
        
        # Initialize HTTP client
        self.http_client = HTTPClient(
            base_url=config.get('base_url', 'https://comtradeapi.un.org/data'),
            rate_limit=config.get('rate_limit', 1.0),
            timeout=config.get('timeout', 30),
            retry_attempts=config.get('retry_attempts', 3),
            user_agent=config.get('user_agent', 'Voryn-DataIngestion/1.0')
        )
    
    async def discover_trade_flows(self, reporter_countries: List[str], 
                                 partner_countries: List[str] = None,
                                 start_date: str = None, end_date: str = None,
                                 hs_codes: List[str] = None) -> List[Dict[str, Any]]:
        """
        Discover trade flows for specified countries and products.
        
        Args:
            reporter_countries: List of reporter country codes (ISO 3-letter)
            partner_countries: List of partner country codes (optional)
            start_date: Start date in YYYY-MM format
            end_date: End date in YYYY-MM format
            hs_codes: List of HS codes to query (defaults to oil & gas codes)
        
        Returns:
            List of trade flow records
        """
        if hs_codes is None:
            hs_codes = list(self.OIL_HS_CODES.keys())
        
        if start_date is None:
            start_date = "2020-01"
        if end_date is None:
            end_date = datetime.now().strftime("%Y-%m")
        
        logger.info(f"Discovering trade flows for {len(reporter_countries)} reporters, "
                   f"{len(hs_codes)} HS codes, {start_date} to {end_date}")
        
        all_trade_flows = []
        
        async with self.http_client:
            for reporter in reporter_countries:
                for hs_code in hs_codes:
                    try:
                        trade_data = await self._fetch_trade_data(
                            reporter=reporter,
                            partner_countries=partner_countries,
                            hs_code=hs_code,
                            start_date=start_date,
                            end_date=end_date
                        )
                        
                        if trade_data:
                            all_trade_flows.extend(trade_data)
                            logger.info(f"Fetched {len(trade_data)} records for {reporter}-{hs_code}")
                    
                    except Exception as e:
                        logger.error(f"Error fetching data for {reporter}-{hs_code}: {e}")
                        continue
        
        logger.info(f"Total trade flows discovered: {len(all_trade_flows)}")
        return all_trade_flows
    
    async def _fetch_trade_data(self, reporter: str, partner_countries: List[str] = None,
                               hs_code: str = None, start_date: str = None, 
                               end_date: str = None) -> List[Dict[str, Any]]:
        """Fetch trade data from Comtrade API."""
        
        # Build API parameters
        params = {
            'reporterCode': reporter,
            'period': self._generate_periods(start_date, end_date),
            'tradeFlow': '1,2',  # 1=Import, 2=Export
            'cmdCode': hs_code,
            'fmt': 'json'
        }
        
        if partner_countries:
            params['partnerCode'] = ','.join(partner_countries)
        
        # Add API key if available
        if self.config.get('api_key'):
            params['subscription-key'] = self.config['api_key']
        
        try:
            response = await self.http_client.get('/get', params=params)
            
            if response['status_code'] != 200:
                logger.error(f"Comtrade API error: {response.get('error', 'Unknown error')}")
                return []
            
            data = response['data']
            if not data or 'data' not in data:
                logger.warning(f"No data returned for {reporter}-{hs_code}")
                return []
            
            # Process and normalize the data
            trade_flows = []
            for record in data['data']:
                normalized_record = self._normalize_trade_record(record, hs_code)
                if normalized_record:
                    trade_flows.append(normalized_record)
            
            return trade_flows
        
        except Exception as e:
            logger.error(f"Error fetching Comtrade data: {e}")
            return []
    
    def _generate_periods(self, start_date: str, end_date: str) -> str:
        """Generate period string for Comtrade API."""
        start_year, start_month = start_date.split('-')
        end_year, end_month = end_date.split('-')
        
        periods = []
        current_year = int(start_year)
        current_month = int(start_month)
        end_year_int = int(end_year)
        end_month_int = int(end_month)
        
        while (current_year < end_year_int or 
               (current_year == end_year_int and current_month <= end_month_int)):
            periods.append(f"{current_year}{current_month:02d}")
            
            current_month += 1
            if current_month > 12:
                current_month = 1
                current_year += 1
        
        return ','.join(periods)
    
    def _normalize_trade_record(self, record: Dict[str, Any], hs_code: str) -> Optional[Dict[str, Any]]:
        """Normalize a Comtrade record to Voryn schema."""
        try:
            # Extract basic fields
            trade_flow = record.get('tradeFlow', '')
            reporter_code = record.get('reporterCode', '')
            partner_code = record.get('partnerCode', '')
            period = record.get('period', '')
            trade_value = record.get('tradeValue', 0)
            netweight = record.get('netweight', 0)
            quantity = record.get('quantity', 0)
            quantity_unit = record.get('qtyUnit', '')
            
            # Convert period to proper format
            if len(period) == 6:  # YYYYMM format
                year = period[:4]
                month = period[4:6]
                period_formatted = f"{year}-{month}"
            else:
                period_formatted = period
            
            # Normalize trade value to USD
            original_currency = record.get('currency', 'USD')
            if original_currency != 'USD':
                try:
                    trade_value_usd = self.currency_converter.convert(
                        amount=trade_value,
                        from_currency=original_currency,
                        to_currency='USD',
                        date=datetime.strptime(period_formatted, '%Y-%m').date()
                    )
                except Exception as e:
                    logger.warning(f"Currency conversion failed: {e}")
                    trade_value_usd = trade_value
            else:
                trade_value_usd = trade_value
            
            # Normalize units
            if quantity_unit and quantity > 0:
                try:
                    quantity_kg = self.unit_converter.convert_to_kg(
                        value=quantity,
                        unit=quantity_unit
                    )
                except Exception as e:
                    logger.warning(f"Unit conversion failed: {e}")
                    quantity_kg = quantity
            else:
                quantity_kg = quantity
            
            # Create normalized record
            normalized_record = {
                'year_month': period_formatted,
                'hs_code': hs_code,
                'trade_flow': 'import' if trade_flow == '1' else 'export',
                'reporter_country': reporter_code,
                'partner_country': partner_code,
                'trade_value_usd': trade_value_usd,
                'quantity_kg': quantity_kg,
                'netweight_kg': netweight,
                'original_currency': original_currency,
                'original_units': quantity_unit,
                'confidence_score': 0.9,  # High confidence for official trade data
                'data_completeness': 1.0 if trade_value > 0 else 0.5,
                'imputation_flag': False
            }
            
            return normalized_record
        
        except Exception as e:
            logger.error(f"Error normalizing trade record: {e}")
            return None
    
    async def get_available_countries(self) -> List[Dict[str, str]]:
        """Get list of available countries from Comtrade API."""
        try:
            response = await self.http_client.get('/get/reporterAreas')
            
            if response['status_code'] == 200:
                data = response['data']
                if 'results' in data:
                    return [
                        {
                            'code': country.get('id', ''),
                            'name': country.get('text', ''),
                            'iso3': country.get('iso3', '')
                        }
                        for country in data['results']
                    ]
            
            return []
        
        except Exception as e:
            logger.error(f"Error fetching countries: {e}")
            return []
    
    async def get_available_products(self, hs_code_prefix: str = '27') -> List[Dict[str, str]]:
        """Get list of available products for a given HS code prefix."""
        try:
            response = await self.http_client.get('/get/classificationHS', 
                                                params={'level': '4'})
            
            if response['status_code'] == 200:
                data = response['data']
                if 'results' in data:
                    return [
                        {
                            'code': product.get('id', ''),
                            'name': product.get('text', ''),
                            'level': product.get('level', 4)
                        }
                        for product in data['results']
                        if product.get('id', '').startswith(hs_code_prefix)
                    ]
            
            return []
        
        except Exception as e:
            logger.error(f"Error fetching products: {e}")
            return []
    
    def create_provenance(self, run_id: str, source_url: str, 
                         raw_blob_path: Optional[str] = None) -> DataProvenance:
        """Create provenance record for Comtrade data."""
        return self.provenance_tracker.record_provenance(
            run_id=run_id,
            source_name='UN Comtrade',
            source_url=source_url,
            raw_blob_path=raw_blob_path,
            license_terms='https://comtrade.un.org/terms/',
            original_currency='USD',
            original_units='kg',
            confidence_score=0.9,
            data_completeness=1.0,
            imputation_flag=False
        )
