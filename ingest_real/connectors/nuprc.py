"""
NUPRC (Nigeria Upstream Petroleum Regulatory Commission) Connector

Fetches Nigerian upstream petroleum production and regulatory data via web scraping.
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
    logger.warning("BeautifulSoup4 not installed - NUPRC scraping will be limited")


class NUPRCConnector(FeatureConnector):
    """Connector for NUPRC data sources."""
    
    def __init__(self, source_config: SourceConfig, **kwargs):
        super().__init__(source_config, **kwargs)
        if not HAS_BS4:
            logger.warning("BeautifulSoup4 required for full NUPRC scraping functionality")
    
    async def fetch_data(self,
                        report_type: str = "monthly_production",
                        start_date: Optional[str] = None,
                        end_date: Optional[str] = None,
                        company: Optional[str] = None,
                        **kwargs) -> ConnectorResult:
        """
        Fetch NUPRC data for Nigerian upstream petroleum operations.
        
        Args:
            report_type: Type of report ("monthly_production", "exports", "licenses", "statistics")
            start_date: Start date in YYYY-MM format (default: 12 months ago)
            end_date: End date in YYYY-MM format (default: current month)
            company: Filter by company name (optional)
            
        Returns:
            ConnectorResult with NUPRC data
        """
        if not start_date:
            now = datetime.now()
            start_date = f"{now.year - 1}-{now.month:02d}"
        
        if not end_date:
            now = datetime.now()
            end_date = f"{now.year}-{now.month:02d}"
        
        # Try different data sources based on report type
        if report_type == "monthly_production":
            return await self._fetch_production_data(start_date, end_date, company)
        elif report_type == "exports":
            return await self._fetch_export_data(start_date, end_date, company)
        elif report_type == "statistics":
            return await self._fetch_statistics()
        else:
            return await self._scrape_general_data(report_type, start_date, end_date)
    
    async def _fetch_production_data(self, start_date: str, end_date: str, company: Optional[str]) -> ConnectorResult:
        """Fetch monthly production data."""
        try:
            # NUPRC data pages
            data_urls = [
                "https://www.nuprc.gov.ng/data-statistics",
                "https://www.nuprc.gov.ng/production-data",
                "https://www.nuprc.gov.ng/statistics",
                "https://www.nuprc.gov.ng/publications"
            ]
            
            for data_url in data_urls:
                result = await self.make_request("GET", data_url)
                
                if result.success and HAS_BS4:
                    # Parse HTML
                    soup = BeautifulSoup(result.data, 'html.parser')
                    
                    # Look for data tables or download links
                    data_records = self._extract_production_tables(soup, start_date, end_date, company)
                    
                    if data_records:
                        return ConnectorResult(
                            success=True,
                            data=data_records,
                            metadata={
                                "report_type": "monthly_production",
                                "start_date": start_date,
                                "end_date": end_date,
                                "source": "nuprc_website"
                            }
                        )
                    
                    # Look for PDF reports
                    pdf_links = self._find_pdf_links(soup, "production")
                    if pdf_links:
                        # Try to download and parse first PDF
                        pdf_result = await self.make_request("GET", pdf_links[0])
                        if pdf_result.success:
                            # PDF parsing would be implemented here
                            logger.info(f"Found NUPRC production PDF: {pdf_links[0]}")
                            return ConnectorResult(
                                success=True,
                                data={"pdf_url": pdf_links[0], "pdf_data": pdf_result.data},
                                metadata={
                                    "report_type": "monthly_production",
                                    "start_date": start_date,
                                    "end_date": end_date,
                                    "source": "nuprc_pdf"
                                }
                            )
            
            return ConnectorResult(
                success=False,
                error="Could not find NUPRC production data"
            )
        
        except Exception as e:
            logger.error(f"Error fetching NUPRC production data: {e}")
            return ConnectorResult(
                success=False,
                error=f"Error fetching production data: {str(e)}"
            )
    
    async def _fetch_export_data(self, start_date: str, end_date: str, company: Optional[str]) -> ConnectorResult:
        """Fetch export data."""
        try:
            # NUPRC export data pages
            export_urls = [
                "https://www.nuprc.gov.ng/export-data",
                "https://www.nuprc.gov.ng/trade-data",
                "https://www.nuprc.gov.ng/data-statistics"
            ]
            
            for export_url in export_urls:
                result = await self.make_request("GET", export_url)
                
                if result.success and HAS_BS4:
                    soup = BeautifulSoup(result.data, 'html.parser')
                    
                    data_records = self._extract_export_tables(soup, start_date, end_date, company)
                    
                    if data_records:
                        return ConnectorResult(
                            success=True,
                            data=data_records,
                            metadata={
                                "report_type": "exports",
                                "start_date": start_date,
                                "end_date": end_date,
                                "source": "nuprc_website"
                            }
                        )
            
            return ConnectorResult(
                success=False,
                error="Could not find NUPRC export data"
            )
        
        except Exception as e:
            logger.error(f"Error fetching NUPRC export data: {e}")
            return ConnectorResult(
                success=False,
                error=f"Error fetching export data: {str(e)}"
            )
    
    async def _fetch_statistics(self) -> ConnectorResult:
        """Fetch general statistics."""
        try:
            stats_url = "https://www.nuprc.gov.ng/data-statistics"
            
            result = await self.make_request("GET", stats_url)
            
            if result.success and HAS_BS4:
                soup = BeautifulSoup(result.data, 'html.parser')
                
                # Extract statistics tables
                stats_data = self._extract_statistics(soup)
                
                if stats_data:
                    return ConnectorResult(
                        success=True,
                        data=stats_data,
                        metadata={"report_type": "statistics", "source": "nuprc_website"}
                    )
            
            return ConnectorResult(
                success=False,
                error="Could not find NUPRC statistics"
            )
        
        except Exception as e:
            logger.error(f"Error fetching NUPRC statistics: {e}")
            return ConnectorResult(
                success=False,
                error=f"Error fetching statistics: {str(e)}"
            )
    
    async def _scrape_general_data(self, report_type: str, start_date: str, end_date: str) -> ConnectorResult:
        """Scrape general data from NUPRC website."""
        try:
            base_url = self.source_config.base_url
            pages = [
                f"{base_url}/publications",
                f"{base_url}/data-statistics",
                f"{base_url}/reports"
            ]
            
            for page_url in pages:
                result = await self.make_request("GET", page_url)
                
                if result.success and HAS_BS4:
                    soup = BeautifulSoup(result.data, 'html.parser')
                    
                    # Look for relevant data
                    tables = soup.find_all('table')
                    
                    if tables:
                        data_records = []
                        for table in tables:
                            rows = table.find_all('tr')
                            if rows:
                                headers = [th.get_text(strip=True) for th in rows[0].find_all(['th', 'td'])]
                                for row in rows[1:]:
                                    cells = row.find_all(['td', 'th'])
                                    if len(cells) >= 2:
                                        record = {}
                                        for i, cell in enumerate(cells):
                                            if i < len(headers):
                                                key = headers[i] or f"column_{i}"
                                                record[key] = cell.get_text(strip=True)
                                        if record:
                                            data_records.append(record)
                        
                        if data_records:
                            return ConnectorResult(
                                success=True,
                                data=data_records,
                                metadata={
                                    "report_type": report_type,
                                    "start_date": start_date,
                                    "end_date": end_date,
                                    "source": "nuprc_general"
                                }
                            )
            
            return ConnectorResult(
                success=False,
                error=f"Could not find {report_type} data"
            )
        
        except Exception as e:
            logger.error(f"Error scraping NUPRC general data: {e}")
            return ConnectorResult(
                success=False,
                error=f"Error scraping data: {str(e)}"
            )
    
    def _extract_production_tables(self, soup: Any, start_date: str, end_date: str, company: Optional[str]) -> List[Dict[str, Any]]:
        """Extract production data from HTML tables."""
        records = []
        
        try:
            tables = soup.find_all('table')
            
            for table in tables:
                rows = table.find_all('tr')
                if not rows:
                    continue
                
                headers = [th.get_text(strip=True) for th in rows[0].find_all(['th', 'td'])]
                
                for row in rows[1:]:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) < 2:
                        continue
                    
                    record = {}
                    for i, cell in enumerate(cells):
                        if i < len(headers):
                            key = headers[i] or f"column_{i}"
                            record[key] = cell.get_text(strip=True)
                    
                    # Filter by company if specified
                    if company:
                        record_str = ' '.join(str(v).lower() for v in record.values())
                        if company.lower() not in record_str:
                            continue
                    
                    # Check if record has production data
                    if any(keyword in ' '.join(record.keys()).lower() for keyword in ['production', 'volume', 'barrel', 'bbl']):
                        records.append(record)
        
        except Exception as e:
            logger.warning(f"Error extracting production tables: {e}")
        
        return records
    
    def _extract_export_tables(self, soup: Any, start_date: str, end_date: str, company: Optional[str]) -> List[Dict[str, Any]]:
        """Extract export data from HTML tables."""
        records = []
        
        try:
            tables = soup.find_all('table')
            
            for table in tables:
                rows = table.find_all('tr')
                if not rows:
                    continue
                
                headers = [th.get_text(strip=True) for th in rows[0].find_all(['th', 'td'])]
                
                for row in rows[1:]:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) < 2:
                        continue
                    
                    record = {}
                    for i, cell in enumerate(cells):
                        if i < len(headers):
                            key = headers[i] or f"column_{i}"
                            record[key] = cell.get_text(strip=True)
                    
                    # Filter by company if specified
                    if company:
                        record_str = ' '.join(str(v).lower() for v in record.values())
                        if company.lower() not in record_str:
                            continue
                    
                    # Check if record has export data
                    if any(keyword in ' '.join(record.keys()).lower() for keyword in ['export', 'trade', 'terminal', 'destination']):
                        records.append(record)
        
        except Exception as e:
            logger.warning(f"Error extracting export tables: {e}")
        
        return records
    
    def _extract_statistics(self, soup: Any) -> Dict[str, Any]:
        """Extract statistics from page."""
        stats = {}
        
        try:
            # Look for statistics in various formats
            tables = soup.find_all('table')
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 2:
                        key = cells[0].get_text(strip=True)
                        value = cells[1].get_text(strip=True)
                        stats[key] = value
            
            # Look for key-value pairs in text
            text = soup.get_text()
            # Try to extract common statistics patterns
            patterns = [
                r'Total Production:\s*([\d,]+)',
                r'Daily Production:\s*([\d,]+)',
                r'Total Exports:\s*([\d,]+)',
            ]
            
            for pattern in patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    key = pattern.split(':')[0].strip()
                    stats[key] = match.group(1)
        
        except Exception as e:
            logger.warning(f"Error extracting statistics: {e}")
        
        return stats
    
    def _find_pdf_links(self, soup: Any, keyword: str) -> List[str]:
        """Find PDF links related to keyword."""
        pdf_links = []
        
        try:
            for link in soup.find_all('a', href=True):
                href = link.get('href', '')
                text = link.get_text(strip=True).lower()
                
                if '.pdf' in href.lower() and keyword.lower() in text:
                    if href.startswith('/'):
                        full_url = f"https://www.nuprc.gov.ng{href}"
                    elif href.startswith('http'):
                        full_url = href
                    else:
                        full_url = f"{self.source_config.base_url}/{href}"
                    pdf_links.append(full_url)
        
        except Exception as e:
            logger.warning(f"Error finding PDF links: {e}")
        
        return pdf_links
    
    def normalize_data(self, raw_data: Any) -> List[Dict[str, Any]]:
        """
        Normalize NUPRC data to standard format.
        
        Args:
            raw_data: Raw data from NUPRC (dict or list)
            
        Returns:
            List of normalized data records
        """
        normalized = []
        
        try:
            # Handle PDF data
            if isinstance(raw_data, dict) and "pdf_data" in raw_data:
                # PDF parsing would be implemented here
                logger.warning("PDF parsing not fully implemented - returning empty data")
                return []
            
            # Handle structured data
            if isinstance(raw_data, dict):
                if "data" in raw_data:
                    raw_data = raw_data["data"]
                else:
                    raw_data = [raw_data]
            
            if not isinstance(raw_data, list):
                raw_data = [raw_data]
            
            for record in raw_data:
                try:
                    # Extract key fields
                    company = None
                    field_terminal = None
                    period = None
                    production = None
                    export_volume = None
                    destination = None
                    
                    for key, value in record.items():
                        key_lower = key.lower()
                        value_str = str(value).strip()
                        
                        # Company
                        if 'company' in key_lower or 'operator' in key_lower:
                            company = value_str
                        
                        # Field/Terminal
                        if 'field' in key_lower or 'terminal' in key_lower or 'location' in key_lower:
                            field_terminal = value_str
                        
                        # Period/date
                        if 'date' in key_lower or 'period' in key_lower or 'month' in key_lower or 'year' in key_lower:
                            period = value_str
                            # Normalize to YYYY-MM
                            date_match = re.search(r'(\d{4})[-/](\d{1,2})', period)
                            if date_match:
                                period = f"{date_match.group(1)}-{int(date_match.group(2)):02d}"
                        
                        # Production
                        if 'production' in key_lower and ('volume' in key_lower or 'bbl' in key_lower or 'barrel' in key_lower):
                            production = self._extract_number(value)
                        
                        # Export
                        if 'export' in key_lower and ('volume' in key_lower or 'bbl' in key_lower):
                            export_volume = self._extract_number(value)
                        
                        # Destination
                        if 'destination' in key_lower or 'country' in key_lower:
                            destination = value_str
                    
                    # Create production record
                    if production:
                        normalized_record = {
                            "country": "NGA",
                            "field_name": field_terminal or "Unknown",
                            "year_month": period or datetime.now().strftime("%Y-%m"),
                            "volume_bbl": production,
                            "product_type": "crude_oil",
                            "original_unit": "bbl",
                            "confidence_score": 0.9,
                            "data_completeness": 0.85,
                            "imputation_flag": False,
                            "source": "NUPRC",
                            "company_name": company
                        }
                        normalized.append(normalized_record)
                    
                    # Create export/trade record
                    if export_volume:
                        normalized.append({
                            "reporter_country": "NGA",
                            "partner_country": destination or "Unknown",
                            "hs_code": "270900",  # Crude petroleum oils
                            "trade_flow": "export",
                            "year_month": period or datetime.now().strftime("%Y-%m"),
                            "trade_value_usd": export_volume * 80,  # Approximate price
                            "weight_kg": export_volume * 136,  # Approximate kg per barrel
                            "quantity": export_volume,
                            "quantity_unit": "bbl",
                            "original_currency": "USD",
                            "confidence_score": 0.85,
                            "data_completeness": 0.85,
                            "imputation_flag": False,
                            "source": "NUPRC",
                            "company_name": company,
                            "terminal": field_terminal
                        })
                
                except Exception as e:
                    logger.warning(f"Error normalizing NUPRC record: {e}")
                    continue
            
            return normalized
        
        except Exception as e:
            logger.error(f"Error normalizing NUPRC data: {e}")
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
