"""
SEC EDGAR XBRL API connector for company filings and financials.
"""

from typing import List, Dict, Any, Optional
import logging
import asyncio
import aiohttp
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class SECDiscoverer:
    """Discovers and fetches SEC EDGAR XBRL data."""
    
    def __init__(self):
        self.base_url = "https://data.sec.gov/api/xbrl"
        self.headers = {
            'User-Agent': 'Voryn Tax Intelligence Platform (contact@voryn.ai)',
            'Accept': 'application/json'
        }
    
    async def discover_company_filings(self, cik: str, start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """
        Discover company filings for a given CIK.
        
        Args:
            cik: Company CIK identifier
            start_date: Start date in YYYY-MM format
            end_date: End date in YYYY-MM format
        
        Returns:
            List of filing records
        """
        try:
            async with aiohttp.ClientSession() as session:
                # Get company facts
                url = f"{self.base_url}/companyconcept/CIK{cik.zfill(10)}/us-gaap/Revenues.json"
                
                async with session.get(url, headers=self.headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._parse_company_facts(data, cik)
                    else:
                        logger.warning(f"Failed to fetch SEC data for CIK {cik}: {response.status}")
                        return []
        
        except Exception as e:
            logger.error(f"Error discovering SEC filings for CIK {cik}: {e}")
            return []
    
    def _parse_company_facts(self, data: Dict[str, Any], cik: str) -> List[Dict[str, Any]]:
        """Parse company facts data."""
        filings = []
        
        try:
            if 'units' in data and 'USD' in data['units']:
                usd_data = data['units']['USD']
                
                for fact in usd_data:
                    filing = {
                        'cik': cik,
                        'company_name': data.get('entityName', ''),
                        'fact': fact.get('label', ''),
                        'value': fact.get('val', 0),
                        'form': fact.get('form', ''),
                        'filed': fact.get('filed', ''),
                        'fiscal_year': fact.get('fy', 0),
                        'fiscal_period': fact.get('fp', ''),
                        'frame': fact.get('frame', ''),
                        'source': 'SEC_EDGAR'
                    }
                    filings.append(filing)
        
        except Exception as e:
            logger.error(f"Error parsing SEC company facts: {e}")
        
        return filings
    
    async def get_company_concept(self, cik: str, concept: str) -> Dict[str, Any]:
        """
        Get specific company concept data.
        
        Args:
            cik: Company CIK identifier
            concept: GAAP concept (e.g., 'Revenues', 'Assets', 'Liabilities')
        
        Returns:
            Company concept data
        """
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/companyconcept/CIK{cik.zfill(10)}/us-gaap/{concept}.json"
                
                async with session.get(url, headers=self.headers) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        logger.warning(f"Failed to fetch SEC concept {concept} for CIK {cik}: {response.status}")
                        return {}
        
        except Exception as e:
            logger.error(f"Error fetching SEC concept {concept} for CIK {cik}: {e}")
            return {}
    
    async def search_companies(self, company_name: str) -> List[Dict[str, Any]]:
        """
        Search for companies by name.
        
        Args:
            company_name: Company name to search for
        
        Returns:
            List of matching companies
        """
        try:
            async with aiohttp.ClientSession() as session:
                url = f"https://data.sec.gov/submissions/CIK{company_name}.json"
                
                async with session.get(url, headers=self.headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        return [{
                            'cik': data.get('cik', ''),
                            'name': data.get('name', ''),
                            'ticker': data.get('tickers', [''])[0] if data.get('tickers') else '',
                            'sic': data.get('sic', ''),
                            'sic_description': data.get('sicDescription', ''),
                            'state': data.get('stateOfIncorporation', ''),
                            'source': 'SEC_EDGAR'
                        }]
                    else:
                        logger.warning(f"Failed to search SEC for company {company_name}: {response.status}")
                        return []
        
        except Exception as e:
            logger.error(f"Error searching SEC for company {company_name}: {e}")
            return []
