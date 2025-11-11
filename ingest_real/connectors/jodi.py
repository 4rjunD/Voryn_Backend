"""
JODI (Joint Organisations Data Initiative) Connector

Fetches global oil supply/demand data from JODI via data downloads or API.
"""

import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime
import logging
import re

from .base import FeatureConnector, ConnectorResult
from ..config import SourceConfig

logger = logging.getLogger(__name__)

try:
    from bs4 import BeautifulSoup
    HAS_BS4 = True
except ImportError:
    HAS_BS4 = False
    BeautifulSoup = None  # For type hints
    logger.warning("BeautifulSoup4 not installed - JODI scraping will be limited")


class JODIConnector(FeatureConnector):
    """Connector for JODI data sources."""
    
    def __init__(self, source_config: SourceConfig, **kwargs):
        super().__init__(source_config, **kwargs)
        if not HAS_BS4:
            logger.warning("BeautifulSoup4 required for full JODI scraping functionality")
    
    async def fetch_data(self,
                        country: str = "NGA",
                        start_date: Optional[str] = None,
                        end_date: Optional[str] = None,
                        data_type: str = "oil",
                        **kwargs) -> ConnectorResult:
        """
        Fetch JODI data for a specific country and date range.
        
        Args:
            country: ISO country code (e.g., "NGA" for Nigeria, "USA" for United States)
            start_date: Start date in YYYY-MM format (default: 12 months ago)
            end_date: End date in YYYY-MM format (default: current month)
            data_type: Type of data ("oil", "gas", "coal")
            
        Returns:
            ConnectorResult with JODI data
        """
        if not start_date:
            # Default to 12 months ago
            now = datetime.now()
            start_date = f"{now.year - 1}-{now.month:02d}"
        
        if not end_date:
            now = datetime.now()
            end_date = f"{now.year}-{now.month:02d}"
        
        # Try API endpoint first
        api_result = await self._try_api_endpoint(country, start_date, end_date, data_type)
        if api_result.success:
            return api_result
        
        # Fallback to data download/scraping
        return await self._scrape_data_download(country, start_date, end_date, data_type)
    
    async def _try_api_endpoint(self, country: str, start_date: str, end_date: str, data_type: str) -> ConnectorResult:
        """Try to fetch data from JODI API endpoint."""
        try:
            # JODI API endpoints (may vary)
            api_urls = [
                f"{self.source_config.base_url}/getData",
                f"{self.source_config.base_url}/api/v1/data",
                f"https://www.jodidata.org/api/data",
                f"https://www.jodidata.org/oil/data-download"
            ]
            
            for api_url in api_urls:
                params = {
                    "country": country,
                    "startDate": start_date,
                    "endDate": end_date,
                    "product": data_type,
                    "format": "json"
                }
                
                result = await self.make_request("GET", api_url, params=params)
                
                if result.success:
                    try:
                        # Try to parse as JSON
                        if isinstance(result.data, str):
                            import json
                            data = json.loads(result.data)
                        else:
                            data = result.data
                        
                        if data and (isinstance(data, dict) or isinstance(data, list)):
                            return ConnectorResult(
                                success=True,
                                data=data,
                                metadata={
                                    "country": country,
                                    "start_date": start_date,
                                    "end_date": end_date,
                                    "data_type": data_type,
                                    "source": "jodi_api"
                                }
                            )
                    except Exception as e:
                        logger.debug(f"Could not parse JSON from {api_url}: {e}")
                        continue
            
            return ConnectorResult(
                success=False,
                error="JODI API endpoint not accessible"
            )
        
        except Exception as e:
            logger.error(f"Error trying JODI API endpoint: {e}")
            return ConnectorResult(
                success=False,
                error=f"Error accessing JODI API: {str(e)}"
            )
    
    async def _scrape_data_download(self, country: str, start_date: str, end_date: str, data_type: str) -> ConnectorResult:
        """Scrape or download JODI data from website."""
        try:
            # JODI data download pages
            download_urls = [
                "https://www.jodidata.org/oil/data-download",
                "https://www.jodidata.org/oil/data-download/country",
                "https://www.jodidata.org/oil/data-download/country-data"
            ]
            
            for download_url in download_urls:
                result = await self.make_request("GET", download_url)
                
                if not result.success:
                    continue
                
                if not HAS_BS4:
                    return ConnectorResult(
                        success=False,
                        error="BeautifulSoup4 required for data scraping"
                    )
                
                # Parse HTML to find data download links
                soup = BeautifulSoup(result.data, 'html.parser')
                
                # Look for download links (CSV, Excel, JSON)
                download_links = []
                
                for link in soup.find_all('a', href=True):
                    href = link.get('href', '')
                    text = link.get_text(strip=True).lower()
                    
                    # Look for country-specific or data download links
                    if any(ext in href.lower() for ext in ['.csv', '.xlsx', '.xls', '.json']) or \
                       'download' in text or country.lower() in text.lower():
                        
                        if href.startswith('/'):
                            full_url = f"https://www.jodidata.org{href}"
                        elif href.startswith('http'):
                            full_url = href
                        else:
                            full_url = f"{self.source_config.base_url}/{href}"
                        
                        download_links.append(full_url)
                
                # Try to download data files
                for link in download_links[:3]:  # Limit to first 3 links
                    file_result = await self.make_request("GET", link)
                    
                    if file_result.success:
                        # Try to parse CSV/Excel
                        parsed_data = self._parse_data_file(file_result.data, link)
                        
                        if parsed_data:
                            # Filter by country and date range
                            filtered_data = self._filter_data(parsed_data, country, start_date, end_date)
                            
                            if filtered_data:
                                return ConnectorResult(
                                    success=True,
                                    data=filtered_data,
                                    metadata={
                                        "country": country,
                                        "start_date": start_date,
                                        "end_date": end_date,
                                        "data_type": data_type,
                                        "source": "jodi_download",
                                        "download_url": link
                                    }
                                )
            
            # If no direct downloads found, try to scrape data tables
            return await self._scrape_data_tables(country, start_date, end_date, data_type)
        
        except Exception as e:
            logger.error(f"Error scraping JODI data: {e}")
            return ConnectorResult(
                success=False,
                error=f"Error scraping JODI data: {str(e)}"
            )
    
    async def _scrape_data_tables(self, country: str, start_date: str, end_date: str, data_type: str) -> ConnectorResult:
        """Scrape data tables from JODI website."""
        try:
            # JODI country data page
            country_url = f"https://www.jodidata.org/oil/country-data/{country}"
            
            result = await self.make_request("GET", country_url)
            
            if not result.success:
                return ConnectorResult(
                    success=False,
                    error=f"Could not access JODI country page for {country}"
                )
            
            if not HAS_BS4:
                return ConnectorResult(
                    success=False,
                    error="BeautifulSoup4 required for data scraping"
                )
            
            # Parse HTML
            soup = BeautifulSoup(result.data, 'html.parser')
            
            # Look for data tables
            tables = soup.find_all('table')
            data_records = []
            
            for table in tables:
                rows = table.find_all('tr')
                headers = []
                
                # Extract headers
                if rows:
                    header_row = rows[0]
                    headers = [th.get_text(strip=True) for th in header_row.find_all(['th', 'td'])]
                
                # Extract data rows
                for row in rows[1:]:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 2:
                        record = {}
                        for i, cell in enumerate(cells):
                            if i < len(headers):
                                key = headers[i] or f"column_{i}"
                                value = cell.get_text(strip=True)
                                record[key] = value
                        
                        if record:
                            data_records.append(record)
            
            if data_records:
                # Filter by date range
                filtered_data = self._filter_data(data_records, country, start_date, end_date)
                
                return ConnectorResult(
                    success=True,
                    data=filtered_data,
                    metadata={
                        "country": country,
                        "start_date": start_date,
                        "end_date": end_date,
                        "data_type": data_type,
                        "source": "jodi_tables"
                    }
                )
            else:
                return ConnectorResult(
                    success=False,
                    error=f"No data tables found for {country}"
                )
        
        except Exception as e:
            logger.error(f"Error scraping JODI data tables: {e}")
            return ConnectorResult(
                success=False,
                error=f"Error scraping JODI tables: {str(e)}"
            )
    
    def _parse_data_file(self, file_data: bytes, url: str) -> List[Dict[str, Any]]:
        """Parse downloaded data file (CSV, Excel, JSON)."""
        try:
            import pandas as pd
            import io
            
            # Determine file type from URL
            if '.csv' in url.lower():
                df = pd.read_csv(io.BytesIO(file_data))
                return df.to_dict('records')
            
            elif '.xlsx' in url.lower() or '.xls' in url.lower():
                df = pd.read_excel(io.BytesIO(file_data))
                return df.to_dict('records')
            
            elif '.json' in url.lower():
                import json
                data = json.loads(file_data.decode('utf-8'))
                if isinstance(data, list):
                    return data
                elif isinstance(data, dict):
                    # Try to find data array
                    for key in ['data', 'records', 'results']:
                        if key in data and isinstance(data[key], list):
                            return data[key]
                    return [data]
            
            return []
        
        except Exception as e:
            logger.warning(f"Error parsing data file: {e}")
            return []
    
    def _filter_data(self, data: List[Dict[str, Any]], country: str, start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """Filter data by country and date range."""
        filtered = []
        
        for record in data:
            # Check country match
            country_match = False
            for key, value in record.items():
                if 'country' in key.lower() or 'iso' in key.lower():
                    if country.upper() in str(value).upper():
                        country_match = True
                        break
            
            # Check date range
            date_match = True
            for key, value in record.items():
                if 'date' in key.lower() or 'period' in key.lower() or 'month' in key.lower():
                    date_str = str(value)
                    # Extract YYYY-MM format
                    date_match = self._date_in_range(date_str, start_date, end_date)
                    if not date_match:
                        break
            
            if country_match or not any('country' in k.lower() for k in record.keys()):
                if date_match:
                    filtered.append(record)
        
        return filtered
    
    def _date_in_range(self, date_str: str, start_date: str, end_date: str) -> bool:
        """Check if date string is in range."""
        try:
            # Extract YYYY-MM from various formats
            date_match = re.search(r'(\d{4})[-/](\d{1,2})', date_str)
            if date_match:
                year = int(date_match.group(1))
                month = int(date_match.group(2))
                date_value = f"{year}-{month:02d}"
                
                return start_date <= date_value <= end_date
        except:
            pass
        
        return True  # Default to include if can't parse
    
    def normalize_data(self, raw_data: Any) -> List[Dict[str, Any]]:
        """
        Normalize JODI data to standard format.
        
        Args:
            raw_data: Raw data from JODI (dict or list)
            
        Returns:
            List of normalized data records
        """
        normalized = []
        
        try:
            # Handle different data structures
            if isinstance(raw_data, dict):
                if "data" in raw_data:
                    raw_data = raw_data["data"]
                elif "records" in raw_data:
                    raw_data = raw_data["records"]
                elif "results" in raw_data:
                    raw_data = raw_data["results"]
                else:
                    # Single record
                    raw_data = [raw_data]
            
            if not isinstance(raw_data, list):
                raw_data = [raw_data]
            
            for record in raw_data:
                try:
                    # Extract key fields
                    country = None
                    period = None
                    production = None
                    consumption = None
                    exports = None
                    imports = None
                    
                    for key, value in record.items():
                        key_lower = key.lower()
                        
                        # Country
                        if 'country' in key_lower or 'iso' in key_lower:
                            country = str(value).strip()
                        
                        # Period/date
                        if 'date' in key_lower or 'period' in key_lower or 'month' in key_lower:
                            period = str(value).strip()
                            # Normalize to YYYY-MM
                            date_match = re.search(r'(\d{4})[-/](\d{1,2})', period)
                            if date_match:
                                period = f"{date_match.group(1)}-{int(date_match.group(2)):02d}"
                        
                        # Production
                        if 'production' in key_lower and ('crude' in key_lower or 'oil' in key_lower):
                            production = self._extract_number(value)
                        
                        # Consumption
                        if 'consumption' in key_lower:
                            consumption = self._extract_number(value)
                        
                        # Exports
                        if 'export' in key_lower:
                            exports = self._extract_number(value)
                        
                        # Imports
                        if 'import' in key_lower:
                            imports = self._extract_number(value)
                    
                    # Create production record
                    if country and production:
                        normalized_record = {
                            "country": country,
                            "year_month": period or datetime.now().strftime("%Y-%m"),
                            "volume_bbl": production,
                            "product_type": "crude_oil",
                            "field_name": f"{country}_total",
                            "original_unit": "bbl",
                            "confidence_score": 0.9,
                            "data_completeness": 0.9,
                            "imputation_flag": False,
                            "source": "JODI"
                        }
                        normalized.append(normalized_record)
                    
                    # Create consumption record (external data)
                    if country and consumption:
                        normalized.append({
                            "source": "JODI",
                            "metric": "oil_consumption",
                            "geo": country,
                            "time": period or datetime.now().strftime("%Y-%m"),
                            "value": consumption,
                            "unit": "bbl",
                            "metric_description": "Crude oil consumption",
                            "confidence_score": 0.9,
                            "data_completeness": 0.9,
                            "imputation_flag": False
                        })
                    
                    # Create trade records
                    if country and exports:
                        normalized.append({
                            "source": "JODI",
                            "metric": "oil_exports",
                            "geo": country,
                            "time": period or datetime.now().strftime("%Y-%m"),
                            "value": exports,
                            "unit": "bbl",
                            "metric_description": "Crude oil exports",
                            "confidence_score": 0.9,
                            "data_completeness": 0.9,
                            "imputation_flag": False
                        })
                
                except Exception as e:
                    logger.warning(f"Error normalizing JODI record: {e}")
                    continue
            
            return normalized
        
        except Exception as e:
            logger.error(f"Error normalizing JODI data: {e}")
            return []
    
    def _extract_number(self, value: Any) -> Optional[float]:
        """Extract numeric value from string."""
        try:
            if isinstance(value, (int, float)):
                return float(value)
            
            if isinstance(value, str):
                # Remove commas and extract number
                cleaned = re.sub(r'[^\d.-]', '', value.replace(',', ''))
                if cleaned:
                    return float(cleaned)
        
        except:
            pass
        
        return None
