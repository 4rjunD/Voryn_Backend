"""
UN Comtrade Connector

Fetches international trade data from UN Comtrade API for use as FEATURE data.
"""

import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone, timedelta
import logging

from .base import FeatureConnector, ConnectorResult
from ..config import SourceConfig

logger = logging.getLogger(__name__)

class ComtradeConnector(FeatureConnector):
    """Connector for UN Comtrade data sources."""
    
    def __init__(self, source_config: SourceConfig, **kwargs):
        super().__init__(source_config, **kwargs)
        self.api_key = self._get_api_key()
        # API key is now required for UN Comtrade subscription API
        if not self.api_key and source_config.api_key_env:
            logger.warning(f"COMTRADE_API_KEY not found. UN Comtrade now requires subscription key from https://comtradedeveloper.un.org/")
    
    def _get_api_key(self) -> Optional[str]:
        """Get Comtrade subscription key from environment."""
        import os
        if not self.source_config.api_key_env:
            return None
        return os.getenv(self.source_config.api_key_env)
    
    async def fetch_data(self,
                        reporter_codes: Optional[List[str]] = None,
                        partner_codes: Optional[List[str]] = None,
                        commodity_codes: Optional[List[str]] = None,
                        trade_flow: str = "X",  # X = Export, M = Import
                        start_year: Optional[int] = None,
                        end_year: Optional[int] = None,
                        **kwargs) -> ConnectorResult:
        """
        Fetch trade data from UN Comtrade API.
        
        Args:
            reporter_codes: List of reporter country codes (ISO 3-letter)
            partner_codes: List of partner country codes
            commodity_codes: List of HS commodity codes
            trade_flow: X for exports, M for imports
            start_year: Start year for data
            end_year: End year for data
            
        Returns:
            ConnectorResult with Comtrade data
        """
        if not reporter_codes:
            reporter_codes = self._get_default_reporter_codes()
        
        if not commodity_codes:
            commodity_codes = self._get_default_commodity_codes()
        
        if not start_year:
            start_year = datetime.now().year - 2
        if not end_year:
            end_year = datetime.now().year
        
        all_data = []
        errors = []
        
        for reporter in reporter_codes:
            try:
                result = await self._fetch_trade_data(
                    reporter_codes=[reporter],
                    partner_codes=partner_codes,
                    commodity_codes=commodity_codes,
                    trade_flow=trade_flow,
                    start_year=start_year,
                    end_year=end_year
                )
                
                if result.success:
                    all_data.extend(result.data or [])
                else:
                    errors.append(f"Reporter {reporter}: {result.error}")
            except Exception as e:
                errors.append(f"Reporter {reporter}: {str(e)}")
                logger.error(f"Failed to fetch Comtrade data for {reporter}: {e}")
        
        if errors:
            logger.warning(f"Comtrade fetch completed with errors: {errors}")
        
        return ConnectorResult(
            success=len(all_data) > 0,
            data=all_data,
            error="; ".join(errors) if errors else None,
            metadata={
                "reporter_count": len(reporter_codes),
                "successful_reporters": len(reporter_codes) - len(errors),
                "total_records": len(all_data),
                "trade_flow": trade_flow,
                "year_range": f"{start_year}-{end_year}"
            }
        )
    
    async def _fetch_trade_data(self,
                               reporter_codes: List[str],
                               partner_codes: Optional[List[str]],
                               commodity_codes: List[str],
                               trade_flow: str,
                               start_year: int,
                               end_year: int) -> ConnectorResult:
        """
        Fetch trade data for specific parameters.
        
        Note: UN Comtrade API may now require registration at https://comtradedeveloper.un.org/
        The connector will try public API first, then use API key if available.
        """
        # Use the documented UN Comtrade API format
        # Format: /data/v1/get/{typeCode}/{freqCode}/{clCode}
        # typeCode: C (commodities) or S (services)
        # freqCode: A (annual) or M (monthly)
        # clCode: HS, SITC, BEC, or EBOPS
        
        url = f"{self.source_config.base_url}/get/C/A/HS"  # Commodities, Annual, Harmonized System
        
        # Build parameters according to documented format
        params = {}
        
        # Reporter codes (M49 country codes, comma-separated)
        if reporter_codes:
            params["reporterCode"] = ",".join(reporter_codes)
        
        # Period (years, comma-separated)
        periods = []
        for year in range(start_year, end_year + 1):
            periods.append(str(year))
        params["period"] = ",".join(periods)
        
        # Partner codes (omit if "all" - API doesn't accept "all" as value)
        # If specific partners requested, include them
        if partner_codes:
            params["partnerCode"] = ",".join(partner_codes)
        # If None/empty, omit partnerCode to get all partners
        
        # Commodity codes (comma-separated)
        if commodity_codes:
            params["cmdCode"] = ",".join(commodity_codes)
        
        # Trade flow (X=exports, M=imports)
        params["flowCode"] = trade_flow
        
        # Include descriptions
        params["includeDesc"] = "true"
        
        # Add subscription key in header (required)
        headers = {}
        if self.api_key:
            # UN Comtrade uses Ocp-Apim-Subscription-Key header
            headers["Ocp-Apim-Subscription-Key"] = self.api_key
        
        result = await self.make_request("GET", url, params=params, headers=headers if headers else None)
        
        if not result.success:
            return result
        
        # Parse Comtrade response
        normalized_data = self.normalize_data(result.data)
        
        # Create provenance record
        provenance_record = self.create_provenance_record(
            source_url=url,
            data=result.data,
            original_unit="USD",
            original_currency="USD",
            confidence=0.90,  # Comtrade is reliable but may have reporting delays
            metadata={
                "reporter_codes": reporter_codes,
                "partner_codes": partner_codes,
                "commodity_codes": commodity_codes,
                "trade_flow": trade_flow,
                "start_year": start_year,
                "end_year": end_year
            }
        )
        
        return ConnectorResult(
            success=True,
            data=normalized_data,
            metadata=result.metadata,
            provenance_record=provenance_record
        )
    
    def normalize_data(self, raw_data: Any) -> List[Dict[str, Any]]:
        """Normalize Comtrade data to standard format."""
        if not isinstance(raw_data, dict):
            return []
        
        # UN Comtrade API returns data in 'data' field (not 'dataset')
        # Handle both formats for compatibility
        dataset = raw_data.get("data", []) or raw_data.get("dataset", [])
        if not dataset:
            return []
        
        normalized_records = []
        
        for record in dataset:
            try:
                # Extract key fields (handle both string and numeric codes)
                reporter_code = str(record.get("reporterCode", "") or record.get("reporterISO", ""))
                partner_code = str(record.get("partnerCode", "") or record.get("partnerISO", ""))
                commodity_code = str(record.get("cmdCode", "") or record.get("classificationCode", ""))
                trade_flow = record.get("flowCode", "")
                
                # Period can be string or number
                period = record.get("period") or record.get("refYear") or record.get("refPeriodId")
                if period:
                    # Extract year from period
                    if isinstance(period, str):
                        year = int(period[:4]) if len(period) >= 4 else int(period)
                    elif isinstance(period, int):
                        year = period if period < 3000 else int(str(period)[:4])
                    else:
                        year = 0
                else:
                    year = 0
                
                # Extract trade values
                trade_value_usd = record.get("tradeValue", 0) or record.get("primaryValue", 0)
                netweight_kg = record.get("netweight", 0) or record.get("netWgt", 0)
                quantity = record.get("qty", 0)
                quantity_unit = record.get("qtyUnit", "") or record.get("qtyUnitCode", "")
                
                # Convert to numeric
                try:
                    trade_value_usd = float(trade_value_usd) if trade_value_usd else 0
                    netweight_kg = float(netweight_kg) if netweight_kg else 0
                    quantity = float(quantity) if quantity else 0
                    year = int(year) if year else 0
                except (ValueError, TypeError):
                    continue
                
                if trade_value_usd <= 0 or year <= 0:
                    continue
                
                # Create normalized record
                normalized_record = {
                    "year": year,
                    "reporter_code": reporter_code,
                    "partner_code": partner_code,
                    "commodity_code": commodity_code,
                    "trade_flow": trade_flow,
                    "trade_value_usd": trade_value_usd,
                    "netweight_kg": netweight_kg,
                    "quantity": quantity,
                    "quantity_unit": quantity_unit,
                    "currency": "USD",
                    "source": "UN_COMTRADE",
                    "reporter_name": record.get("reporterDesc", ""),
                    "partner_name": record.get("partnerDesc", ""),
                    "commodity_name": record.get("cmdDesc", "")
                }
                
                normalized_records.append(normalized_record)
                
            except Exception as e:
                logger.warning(f"Failed to normalize Comtrade record: {e}")
                continue
        
        return normalized_records
    
    def _get_default_reporter_codes(self) -> List[str]:
        """Get default reporter country codes for oil trade."""
        return [
            "NGA",  # Nigeria
            "AGO",  # Angola
            "DZA",  # Algeria
            "LBY",  # Libya
            "GAB",  # Gabon
            "GNQ",  # Equatorial Guinea
            "COG",  # Republic of the Congo
            "CMR",  # Cameroon
            "TCD",  # Chad
            "SSD"   # South Sudan
        ]
    
    def _get_default_commodity_codes(self) -> List[str]:
        """Get default commodity codes for oil trade."""
        return [
            "2709",  # Petroleum oils and oils obtained from bituminous minerals, crude
            "2710"   # Petroleum oils and oils obtained from bituminous minerals, other than crude
        ]
    
    async def get_oil_exports(self,
                             countries: Optional[List[str]] = None,
                             start_year: Optional[int] = None,
                             end_year: Optional[int] = None) -> ConnectorResult:
        """Get oil export data for specified countries."""
        return await self.fetch_data(
            reporter_codes=countries,
            commodity_codes=self._get_default_commodity_codes(),
            trade_flow="X",
            start_year=start_year,
            end_year=end_year
        )
    
    async def get_oil_imports(self,
                             countries: Optional[List[str]] = None,
                             start_year: Optional[int] = None,
                             end_year: Optional[int] = None) -> ConnectorResult:
        """Get oil import data for specified countries."""
        return await self.fetch_data(
            reporter_codes=countries,
            commodity_codes=self._get_default_commodity_codes(),
            trade_flow="M",
            start_year=start_year,
            end_year=end_year
        )

