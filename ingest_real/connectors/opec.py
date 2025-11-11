"""
OPEC (Organization of the Petroleum Exporting Countries) Connector

Fetches oil production data from OPEC Monthly Oil Market Reports (MOMR) and
Annual Statistical Bulletins (ASB) via web scraping.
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
    logger.warning("BeautifulSoup4 not installed - OPEC scraping will be limited")


class OPECConnector(FeatureConnector):
    """Connector for OPEC data sources."""
    
    def __init__(self, source_config: SourceConfig, **kwargs):
        super().__init__(source_config, **kwargs)
        if not HAS_BS4:
            logger.warning("BeautifulSoup4 required for full OPEC scraping functionality")
    
    async def fetch_data(self,
                        report_type: str = "MOMR",
                        year: Optional[int] = None,
                        month: Optional[int] = None,
                        **kwargs) -> ConnectorResult:
        """
        Fetch OPEC data by scraping reports or data pages.
        
        Args:
            report_type: Type of report ("MOMR" for Monthly Oil Market Report, 
                        "ASB" for Annual Statistical Bulletin, "data" for data tables)
            year: Year for data (default: current year)
            month: Month for data (1-12, default: current month)
            
        Returns:
            ConnectorResult with OPEC data
        """
        if not year:
            year = datetime.now().year
        if not month:
            month = datetime.now().month
        
        # OPEC data sources
        if report_type == "data":
            # Try to scrape data tables directly
            return await self._scrape_data_tables(year, month)
        else:
            # Try to find and download report PDFs
            return await self._fetch_report(report_type, year, month)
    
    async def _fetch_report(self, report_type: str, year: int, month: int) -> ConnectorResult:
        """Fetch OPEC report (PDF) from website."""
        try:
            # OPEC publication pages
            if report_type == "MOMR":
                # Monthly Oil Market Report
                base_url = "https://www.opec.org/opec_web/en/publications/338.htm"
                # Try to find latest MOMR link
                result = await self.make_request("GET", base_url)
                
                if result.success and HAS_BS4:
                    # Parse HTML to find PDF links
                    soup = BeautifulSoup(result.data, 'html.parser')
                    pdf_links = []
                    
                    # Look for PDF links containing "MOMR"
                    for link in soup.find_all('a', href=True):
                        href = link.get('href', '')
                        if 'MOMR' in href.upper() or 'momr' in href.lower():
                            if href.startswith('/'):
                                full_url = f"https://www.opec.org{href}"
                            elif href.startswith('http'):
                                full_url = href
                            else:
                                full_url = f"{self.source_config.base_url}/{href}"
                            pdf_links.append(full_url)
                    
                    if pdf_links:
                        # Use first PDF link found
                        pdf_url = pdf_links[0]
                        logger.info(f"Found OPEC MOMR PDF: {pdf_url}")
                        
                        # Download PDF
                        pdf_result = await self.make_request("GET", pdf_url)
                        if pdf_result.success:
                            return ConnectorResult(
                                success=True,
                                data={"pdf_url": pdf_url, "pdf_data": pdf_result.data},
                                metadata={"report_type": "MOMR", "year": year, "month": month}
                            )
                
                # Fallback: Try direct URL pattern
                month_names = ["January", "February", "March", "April", "May", "June",
                              "July", "August", "September", "October", "November", "December"]
                month_name = month_names[month - 1]
                
                # Common OPEC MOMR URL patterns
                patterns = [
                    f"https://www.opec.org/opec_web/static_files_project/media/downloads/publications/MOMR_{month_name}_{year}.pdf",
                    f"https://www.opec.org/opec_web/static_files_project/media/downloads/publications/MOMR_{month_name[:3]}_{year}.pdf",
                ]
                
                for pattern in patterns:
                    pdf_result = await self.make_request("GET", pattern)
                    if pdf_result.success:
                        return ConnectorResult(
                            success=True,
                            data={"pdf_url": pattern, "pdf_data": pdf_result.data},
                            metadata={"report_type": "MOMR", "year": year, "month": month}
                        )
                
                return ConnectorResult(
                    success=False,
                    error=f"Could not find OPEC MOMR report for {month_name} {year}"
                )
            
            elif report_type == "ASB":
                # Annual Statistical Bulletin
                asb_url = f"https://www.opec.org/opec_web/static_files_project/media/downloads/publications/ASB{year}.pdf"
                result = await self.make_request("GET", asb_url)
                
                if result.success:
                    return ConnectorResult(
                        success=True,
                        data={"pdf_url": asb_url, "pdf_data": result.data},
                        metadata={"report_type": "ASB", "year": year}
                    )
                else:
                    return ConnectorResult(
                        success=False,
                        error=f"Could not find OPEC ASB report for {year}"
                    )
            
            else:
                return ConnectorResult(
                    success=False,
                    error=f"Unknown report type: {report_type}"
                )
        
        except Exception as e:
            logger.error(f"Error fetching OPEC report: {e}")
            return ConnectorResult(
                success=False,
                error=f"Error fetching OPEC report: {str(e)}"
            )
    
    async def _scrape_data_tables(self, year: int, month: int) -> ConnectorResult:
        """Scrape OPEC data tables from website."""
        try:
            # OPEC data graphs page
            data_url = "https://www.opec.org/opec_web/en/data_graphs/330.htm"
            
            result = await self.make_request("GET", data_url)
            
            if not result.success:
                return ConnectorResult(
                    success=False,
                    error="Could not access OPEC data page"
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
                
                # Extract headers from first row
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
                return ConnectorResult(
                    success=True,
                    data=data_records,
                    metadata={"year": year, "month": month, "source": "opec_data_tables"}
                )
            else:
                return ConnectorResult(
                    success=False,
                    error="No data tables found on OPEC data page"
                )
        
        except Exception as e:
            logger.error(f"Error scraping OPEC data tables: {e}")
            return ConnectorResult(
                success=False,
                error=f"Error scraping OPEC data: {str(e)}"
            )
    
    def normalize_data(self, raw_data: Any) -> List[Dict[str, Any]]:
        """
        Normalize OPEC data to standard format.
        
        Args:
            raw_data: Raw data from OPEC (dict with pdf_data or list of records)
            
        Returns:
            List of normalized data records
        """
        normalized = []
        
        try:
            if isinstance(raw_data, dict):
                # If it's a PDF, we'd need PDF parsing (placeholder)
                if "pdf_data" in raw_data:
                    # For now, return empty - PDF parsing would be implemented here
                    # using tabula-py, camelot-py, or similar
                    logger.warning("PDF parsing not fully implemented - returning empty data")
                    return []
                
                # If it's structured data
                if "data" in raw_data:
                    raw_data = raw_data["data"]
            
            if isinstance(raw_data, list):
                # Process list of records
                for record in raw_data:
                    try:
                        # Try to extract production data
                        country = None
                        production = None
                        period = None
                        
                        # Look for country names and production values
                        for key, value in record.items():
                            key_lower = key.lower()
                            
                            # Country identification
                            if 'country' in key_lower or 'member' in key_lower:
                                country = str(value).strip()
                            
                            # Production values
                            if 'production' in key_lower or 'output' in key_lower or 'volume' in key_lower:
                                # Try to extract numeric value
                                numbers = re.findall(r'[\d,]+\.?\d*', str(value))
                                if numbers:
                                    production = float(numbers[0].replace(',', ''))
                            
                            # Period/date
                            if 'period' in key_lower or 'date' in key_lower or 'month' in key_lower:
                                period = str(value).strip()
                        
                        if country and production:
                            normalized_record = {
                                "country": country,
                                "year_month": period or datetime.now().strftime("%Y-%m"),
                                "volume_bbl": production,
                                "product_type": "crude_oil",
                                "field_name": f"{country}_total",
                                "original_unit": "bbl",
                                "confidence_score": 0.85,
                                "data_completeness": 0.8,
                                "imputation_flag": False,
                                "source": "OPEC"
                            }
                            normalized.append(normalized_record)
                    
                    except Exception as e:
                        logger.warning(f"Error normalizing OPEC record: {e}")
                        continue
            
            return normalized
        
        except Exception as e:
            logger.error(f"Error normalizing OPEC data: {e}")
            return []
