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
        """Fetch a single EIA series using EIA API v2 format."""
        
        # EIA API v2 uses different series ID format
        # Extract base series ID from formats like "PET.RWTC.D" -> "RWTC"
        # Map common series IDs
        series_id_map = {
            "PET.RWTC.D": "RWTC",
            "PET.RBRTE.D": "RBRTE",
            "PET.RNGWHHD.D": "RNGWHHD",
        }
        
        # Use mapped ID if available, otherwise try to extract base ID
        api_series_id = series_id_map.get(series_id, series_id)
        if api_series_id == series_id and "." in series_id:
            # Try to extract base ID (e.g., "PET.RWTC.D" -> "RWTC")
            parts = series_id.split(".")
            if len(parts) >= 2:
                # Take the middle part (usually the base ID)
                api_series_id = parts[1]
        
        # Determine endpoint based on series type
        # Price series use /petroleum/pri/spt/data/
        # Other series use /petroleum/sum/sndw/data/
        if series_id.startswith("PET.RWTC") or series_id.startswith("PET.RBRTE") or "PRI" in series_id.upper() or api_series_id in ["RWTC", "RBRTE"]:
            endpoint = "/petroleum/pri/spt/data/"
            default_frequency = "daily"
        else:
            endpoint = "/petroleum/sum/sndw/data/"
            default_frequency = "monthly"
        
        url = f"{self.source_config.base_url}{endpoint}"
        
        # Extract frequency from series ID if possible (e.g., .D = daily, .M = monthly)
        if series_id.endswith(".D"):
            frequency = "daily"
        elif series_id.endswith(".W"):
            frequency = "weekly"
        elif series_id.endswith(".M"):
            frequency = "monthly"
        elif series_id.endswith(".A"):
            frequency = "annual"
        else:
            frequency = default_frequency
        
        # EIA v2 API uses different parameter format
        params = {
            "api_key": self.api_key,
            "frequency": frequency,
            "data[0]": "value",
            "facets[series][]": api_series_id,  # Use mapped/extracted series ID
            "sort[0][column]": "period",
            "sort[0][direction]": "desc",
            "length": 5000
        }
        
        # Format dates properly for EIA API
        # EIA API accepts: 'YYYY-MM', 'YYYY-MM-DD', 'YYYY', 'YYYY-QQ'
        # For daily frequency, use YYYY-MM-DD format
        # For monthly/weekly/annual, use YYYY-MM format
        if start_date:
            if frequency == "daily":
                # Daily requires YYYY-MM-DD format (with dashes)
                if len(start_date) == 7:  # YYYY-MM
                    # Use first day of month for daily
                    params["start"] = start_date + "-01"
                elif len(start_date) == 10:  # YYYY-MM-DD
                    params["start"] = start_date
                else:
                    params["start"] = start_date
            else:
                # Monthly/weekly/annual use YYYY-MM format
                if len(start_date) == 7:  # YYYY-MM
                    params["start"] = start_date
                elif len(start_date) == 10:  # YYYY-MM-DD, extract YYYY-MM
                    params["start"] = start_date[:7]
                else:
                    params["start"] = start_date
        
        if end_date:
            if frequency == "daily":
                # Daily requires YYYY-MM-DD format (with dashes)
                if len(end_date) == 7:  # YYYY-MM
                    # Use last day of month (approximate to 28 for safety)
                    params["end"] = end_date + "-28"
                elif len(end_date) == 10:  # YYYY-MM-DD
                    params["end"] = end_date
                else:
                    params["end"] = end_date
            else:
                # Monthly/weekly/annual use YYYY-MM format
                if len(end_date) == 7:  # YYYY-MM
                    params["end"] = end_date
                elif len(end_date) == 10:  # YYYY-MM-DD, extract YYYY-MM
                    params["end"] = end_date[:7]
                else:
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
        """Normalize EIA v2 API data to standard format."""
        if not isinstance(raw_data, dict):
            return []
        
        response_data = raw_data.get("response", {})
        data_records = response_data.get("data", [])
        
        # Get series_id from response metadata if available
        series_id = response_data.get("series_id", "unknown")
        
        normalized_records = []
        
        for record in data_records:
            # EIA v2 can return records in two formats:
            # 1. Array format: [period, value, series_id, ...] when using data[0]=value
            # 2. Dict format: {'period': '...', 'value': ..., 'series': '...', ...} when requesting all fields
            
            period = None
            value = None
            record_series_id = series_id
            
            if isinstance(record, list):
                # Array format: [period, value, series_id, ...]
                if len(record) < 2:
                    continue
                period = record[0]
                value = record[1]
                if len(record) > 2 and isinstance(record[2], str):
                    record_series_id = record[2]
            elif isinstance(record, dict):
                # Dict format: {'period': '...', 'value': ..., ...}
                period = record.get('period')
                value = record.get('value')
                record_series_id = record.get('series', record.get('series-id', series_id))
            else:
                continue
            
            if period is None or value is None:
                continue
            
            # Parse period (EIA uses YYYY-MM format for monthly, YYYY-MM-DD for daily)
            try:
                if isinstance(period, str):
                    if len(period) == 7 and period[4] == '-':  # YYYY-MM
                        year = int(period[:4])
                        month = int(period[5:7])
                        date = datetime(year, month, 1, tzinfo=timezone.utc)
                    elif len(period) == 10 and period[4] == '-' and period[7] == '-':  # YYYY-MM-DD
                        year = int(period[:4])
                        month = int(period[5:7])
                        day = int(period[8:10])
                        date = datetime(year, month, day, tzinfo=timezone.utc)
                    elif len(period) == 6:  # YYYYMM (legacy format)
                        year = int(period[:4])
                        month = int(period[4:])
                        date = datetime(year, month, 1, tzinfo=timezone.utc)
                    elif len(period) == 8:  # YYYYMMDD (legacy format)
                        year = int(period[:4])
                        month = int(period[4:6])
                        day = int(period[6:8])
                        date = datetime(year, month, day, tzinfo=timezone.utc)
                    else:
                        continue
                else:
                    continue
            except (ValueError, TypeError) as e:
                logger.warning(f"Failed to parse period {period}: {e}")
                continue
            
            # Convert value to float
            try:
                numeric_value = float(value) if value is not None else None
            except (ValueError, TypeError):
                continue
            
            if numeric_value is None:
                continue
            
            # record_series_id already set above from dict or list format
            
            normalized_record = {
                "date": date.isoformat(),
                "year": date.year,
                "month": date.month,
                "value": numeric_value,
                "unit": "USD/bbl",
                "currency": "USD",
                "source": "EIA",
                "series_id": record_series_id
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
        from datetime import timedelta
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


