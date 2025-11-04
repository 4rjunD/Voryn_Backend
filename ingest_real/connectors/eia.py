"""
EIA (U.S. Energy Information Administration) Connector

Fetches oil and gas pricing data from EIA API for use as FEATURE data.
"""

import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
import logging

from .base import FeatureConnector, ConnectorResult
from ..config import SourceConfig

logger = logging.getLogger(__name__)

class EIAConnector(FeatureConnector):
    """Connector for EIA data sources."""
    
    def __init__(self, source_config: SourceConfig, **kwargs):
        super().__init__(source_config, **kwargs)
        self.api_key = self._get_api_key()
        if not self.api_key:
            raise ValueError("EIA API key is required")
    
    def _get_api_key(self) -> Optional[str]:
        """Get EIA API key from environment."""
        import os
        return os.getenv(self.source_config.api_key_env or "EIA_API_KEY")
    
    async def fetch_data(self, 
                        series_ids: Optional[List[str]] = None,
                        start_date: Optional[str] = None,
                        end_date: Optional[str] = None,
                        **kwargs) -> ConnectorResult:
        """
        Fetch data from EIA API.
        
        Args:
            series_ids: List of EIA series IDs to fetch
            start_date: Start date in YYYY-MM format
            end_date: End date in YYYY-MM format
            
        Returns:
            ConnectorResult with EIA data
        """
        if not series_ids:
            series_ids = self._get_default_series_ids()
        
        all_data = []
        errors = []
        
        for series_id in series_ids:
            try:
                result = await self._fetch_series(series_id, start_date, end_date)
                if result.success:
                    all_data.extend(result.data or [])
                else:
                    errors.append(f"Series {series_id}: {result.error}")
            except Exception as e:
                errors.append(f"Series {series_id}: {str(e)}")
                logger.error(f"Failed to fetch EIA series {series_id}: {e}")
        
        if errors:
            logger.warning(f"EIA fetch completed with errors: {errors}")
        
        return ConnectorResult(
            success=len(all_data) > 0,
            data=all_data,
            error="; ".join(errors) if errors else None,
            metadata={
                "series_count": len(series_ids),
                "successful_series": len(series_ids) - len(errors),
                "total_records": len(all_data)
            }
        )
    
    async def _fetch_series(self, 
                           series_id: str,
                           start_date: Optional[str] = None,
                           end_date: Optional[str] = None) -> ConnectorResult:
        """Fetch a single EIA series."""
        url = f"{self.source_config.base_url}/petroleum/pri/spt/data"
        
        params = {
            "api_key": self.api_key,
            "series_id": series_id,
            "sort": [{"column": "period", "direction": "desc"}],
            "offset": 0,
            "length": 5000
        }
        
        if start_date:
            params["start"] = start_date
        if end_date:
            params["end"] = end_date
        
        result = await self.make_request("GET", url, params=params)
        
        if not result.success:
            return result
        
        # Parse EIA response
        normalized_data = self.normalize_data(result.data)
        
        # Create provenance record
        provenance_record = self.create_provenance_record(
            source_url=url,
            data=result.data,
            original_unit="USD/bbl",
            original_currency="USD",
            confidence=0.95,  # EIA is highly reliable
            metadata={
                "series_id": series_id,
                "start_date": start_date,
                "end_date": end_date
            }
        )
        
        return ConnectorResult(
            success=True,
            data=normalized_data,
            metadata=result.metadata,
            provenance_record=provenance_record
        )
    
    def normalize_data(self, raw_data: Any) -> List[Dict[str, Any]]:
        """Normalize EIA data to standard format."""
        if not isinstance(raw_data, dict):
            return []
        
        response_data = raw_data.get("response", {})
        data_records = response_data.get("data", [])
        
        normalized_records = []
        
        for record in data_records:
            if len(record) < 2:
                continue
            
            period, value = record[0], record[1]
            
            # Parse period (EIA uses YYYYMM format)
            try:
                if len(period) == 6:  # YYYYMM
                    year = int(period[:4])
                    month = int(period[4:])
                    date = datetime(year, month, 1, tzinfo=timezone.utc)
                elif len(period) == 8:  # YYYYMMDD
                    year = int(period[:4])
                    month = int(period[4:6])
                    day = int(period[6:8])
                    date = datetime(year, month, day, tzinfo=timezone.utc)
                else:
                    continue
            except (ValueError, TypeError):
                continue
            
            # Convert value to float
            try:
                numeric_value = float(value) if value is not None else None
            except (ValueError, TypeError):
                continue
            
            if numeric_value is None:
                continue
            
            normalized_record = {
                "date": date.isoformat(),
                "year": date.year,
                "month": date.month,
                "value": numeric_value,
                "unit": "USD/bbl",
                "currency": "USD",
                "source": "EIA",
                "series_id": raw_data.get("response", {}).get("series_id", "unknown")
            }
            
            normalized_records.append(normalized_record)
        
        return normalized_records
    
    def _get_default_series_ids(self) -> List[str]:
        """Get default EIA series IDs for oil pricing."""
        return [
            "PET.RWTC.D",  # WTI Cushing, OK
            "PET.RBRTE.D",  # Brent Europe
            "PET.RNGWHHD.D",  # Henry Hub Natural Gas
            "PET.EER_EPJK_PF4_Y35NY_DPG.D",  # Gasoline Regular
            "PET.EER_EPD2DXL0_PF4_Y35NY_DPG.D",  # Diesel
            "PET.EER_EPJK_PF4_Y35NY_DPG.D"  # Jet Fuel
        ]
    
    async def get_current_prices(self) -> ConnectorResult:
        """Get current oil and gas prices."""
        return await self.fetch_data(
            series_ids=self._get_default_series_ids(),
            start_date=(datetime.now().replace(day=1) - timedelta(days=30)).strftime("%Y-%m"),
            end_date=datetime.now().strftime("%Y-%m")
        )
    
    async def get_historical_prices(self, 
                                   start_date: str,
                                   end_date: str) -> ConnectorResult:
        """Get historical oil and gas prices."""
        return await self.fetch_data(
            series_ids=self._get_default_series_ids(),
            start_date=start_date,
            end_date=end_date
        )


