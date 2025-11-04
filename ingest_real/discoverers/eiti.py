"""
EITI open data connector for extractive payments.
"""

from typing import List, Dict, Any, Optional
import logging
import asyncio
import aiohttp
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class EITIDiscoverer:
    """Discovers and fetches EITI open data."""
    
    def __init__(self):
        self.base_url = "https://eiti.org/api"
    
    async def discover_extractive_payments(self, country: str, start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """
        Discover extractive payments data for a country.
        
        Args:
            country: Country name
            start_date: Start date in YYYY-MM format
            end_date: End date in YYYY-MM format
        
        Returns:
            List of extractive payment records
        """
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/countries/{country}/payments"
                
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._parse_eiti_data(data, country)
                    else:
                        logger.warning(f"Failed to fetch EITI data for {country}: {response.status}")
                        return []
        
        except Exception as e:
            logger.error(f"Error discovering EITI data for {country}: {e}")
            return []
    
    def _parse_eiti_data(self, data: Dict[str, Any], country: str) -> List[Dict[str, Any]]:
        """Parse EITI data."""
        records = []
        
        try:
            if 'payments' in data:
                for payment in data['payments']:
                    record = {
                        'country': country,
                        'company_name': payment.get('company_name', ''),
                        'payment_type': payment.get('payment_type', ''),
                        'amount': payment.get('amount', 0),
                        'currency': payment.get('currency', 'USD'),
                        'year': payment.get('year', 0),
                        'source': 'EITI_OPEN_DATA'
                    }
                    records.append(record)
        
        except Exception as e:
            logger.error(f"Error parsing EITI data: {e}")
        
        return records
