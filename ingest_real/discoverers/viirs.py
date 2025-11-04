"""
NASA VIIRS nightlights data connector.
"""

from typing import List, Dict, Any, Optional
import logging
import asyncio
import aiohttp
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class VIIRSDiscoverer:
    """Discovers and fetches NASA VIIRS nightlights data."""
    
    def __init__(self):
        self.base_url = "https://ladsweb.modaps.eosdis.nasa.gov/api/v2"
    
    async def discover_nightlights_data(self, lat: float, lng: float, start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """
        Discover nightlights data for a location.
        
        Args:
            lat: Latitude
            lng: Longitude
            start_date: Start date in YYYY-MM format
            end_date: End date in YYYY-MM format
        
        Returns:
            List of nightlights data records
        """
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/content/details"
                params = {
                    'products': 'VNP46A2',
                    'start': start_date,
                    'end': end_date,
                    'lat': lat,
                    'lon': lng
                }
                
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._parse_viirs_data(data, lat, lng)
                    else:
                        logger.warning(f"Failed to fetch VIIRS data for {lat}, {lng}: {response.status}")
                        return []
        
        except Exception as e:
            logger.error(f"Error discovering VIIRS data for {lat}, {lng}: {e}")
            return []
    
    def _parse_viirs_data(self, data: Dict[str, Any], lat: float, lng: float) -> List[Dict[str, Any]]:
        """Parse VIIRS nightlights data."""
        records = []
        
        try:
            if 'content' in data:
                for item in data['content']:
                    record = {
                        'latitude': lat,
                        'longitude': lng,
                        'date': item.get('date', ''),
                        'nightlights_index': item.get('nightlights_index', 0),
                        'source': 'NASA_VIIRS'
                    }
                    records.append(record)
        
        except Exception as e:
            logger.error(f"Error parsing VIIRS data: {e}")
        
        return records
