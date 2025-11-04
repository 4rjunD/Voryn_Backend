"""
OpenCorporates API connector for company registry data.
"""

from typing import List, Dict, Any, Optional
import logging
import asyncio
import aiohttp
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class OpenCorporatesDiscoverer:
    """Discovers and fetches OpenCorporates data."""
    
    def __init__(self):
        self.base_url = "https://api.opencorporates.com/v0.4"
        self.api_key = None  # Would be set from environment
    
    async def discover_company_data(self, company_name: str, country: str) -> List[Dict[str, Any]]:
        """
        Discover company data from OpenCorporates.
        
        Args:
            company_name: Company name to search for
            country: Country code
        
        Returns:
            List of company records
        """
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/companies/search"
                params = {
                    'q': company_name,
                    'country_code': country,
                    'api_token': self.api_key
                }
                
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._parse_opencorporates_data(data)
                    else:
                        logger.warning(f"Failed to fetch OpenCorporates data for {company_name}: {response.status}")
                        return []
        
        except Exception as e:
            logger.error(f"Error discovering OpenCorporates data for {company_name}: {e}")
            return []
    
    def _parse_opencorporates_data(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Parse OpenCorporates data."""
        records = []
        
        try:
            if 'results' in data and 'companies' in data['results']:
                for company in data['results']['companies']:
                    record = {
                        'opencorporates_id': company.get('opencorporates_url', ''),
                        'company_name': company.get('name', ''),
                        'country': company.get('country_code', ''),
                        'company_number': company.get('company_number', ''),
                        'status': company.get('status', ''),
                        'source': 'OPENCORPORATES'
                    }
                    records.append(record)
        
        except Exception as e:
            logger.error(f"Error parsing OpenCorporates data: {e}")
        
        return records
