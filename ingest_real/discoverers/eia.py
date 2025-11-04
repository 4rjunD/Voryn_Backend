"""
EIA Open Data API connector for energy statistics.
"""

from typing import List, Dict, Any, Optional
import logging
import asyncio
import aiohttp
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class EIADiscoverer:
    """Discovers and fetches EIA Open Data."""
    
    def __init__(self):
        self.base_url = "https://api.eia.gov/v2"
        self.api_key = None  # Would be set from environment
    
    async def discover_energy_data(self, series_id: str, start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """
        Discover energy data for a given series.
        
        Args:
            series_id: EIA series identifier
            start_date: Start date in YYYY-MM format
            end_date: End date in YYYY-MM format
        
        Returns:
            List of energy data records
        """
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/petroleum/pri/spt/data"
                params = {
                    'api_key': self.api_key,
                    'frequency': 'monthly',
                    'data[0]': 'value',
                    'start': start_date,
                    'end': end_date
                }
                
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._parse_energy_data(data, series_id)
                    else:
                        logger.warning(f"Failed to fetch EIA data for series {series_id}: {response.status}")
                        return []
        
        except Exception as e:
            logger.error(f"Error discovering EIA data for series {series_id}: {e}")
            return []
    
    def _parse_energy_data(self, data: Dict[str, Any], series_id: str) -> List[Dict[str, Any]]:
        """Parse EIA energy data."""
        records = []
        
        try:
            if 'response' in data and 'data' in data['response']:
                for item in data['response']['data']:
                    record = {
                        'series_id': series_id,
                        'date': item.get('period', ''),
                        'value': item.get('value', 0),
                        'unit': item.get('unit', ''),
                        'source': 'EIA_OPEN_DATA'
                    }
                    records.append(record)
        
        except Exception as e:
            logger.error(f"Error parsing EIA data: {e}")
        
        return records
