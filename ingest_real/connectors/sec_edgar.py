"""
SEC EDGAR Connector

Fetches U.S. company financial filings for use as LABEL data only.
Strictly enforced to prevent data leakage into features.
"""

import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone, timedelta
import logging

from .base import LabelConnector, ConnectorResult
from ..config import SourceConfig

logger = logging.getLogger(__name__)

class SECEdgarConnector(LabelConnector):
    """Connector for SEC EDGAR data sources."""
    
    # CIK cache: maps company identifiers to CIK codes
    _cik_cache: Dict[str, str] = {}
    _ticker_cache: Dict[str, str] = {}  # ticker -> CIK mapping
    
    def __init__(self, source_config: SourceConfig, **kwargs):
        super().__init__(source_config, **kwargs)
        self.user_agent_email = self._get_user_agent_email()
        self.user_agent_header = self._get_user_agent_header()
        # SEC allows 10 requests per second
        # Update rate limit if needed (config has 1.0, but SEC allows 10)
        if self.http_client:
            # Note: Rate limiting is handled by http_client based on config
            # SEC config should have rate_limit=10.0 for optimal performance
            pass
    
    def _get_user_agent_email(self) -> str:
        """Get email for SEC EDGAR User-Agent header."""
        import os
        email = os.getenv("SEC_EMAIL")
        if not email:
            logger.warning("SEC_EMAIL not set in environment. Using default email for SEC compliance.")
            email = "ops@voryn.ai"
        return email
    
    def _get_user_agent_header(self) -> str:
        """Get properly formatted User-Agent header for SEC EDGAR."""
        # SEC requires: "AppName ContactEmail"
        return f"Voryn TRUE Revenue Pipeline {self.user_agent_email}"
    
    async def fetch_data(self,
                        company_cik: Optional[str] = None,
                        company_name: Optional[str] = None,
                        company_ticker: Optional[str] = None,
                        form_types: Optional[List[str]] = None,
                        start_date: Optional[str] = None,
                        end_date: Optional[str] = None,
                        **kwargs) -> ConnectorResult:
        """
        Fetch financial filings from SEC EDGAR.
        
        Args:
            company_cik: Company CIK identifier (10-digit string)
            company_name: Company name for search
            company_ticker: Company ticker symbol (e.g., "AAPL", "XOM") - preferred over name
            form_types: List of form types (10-K, 10-Q, etc.)
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
            
        Returns:
            ConnectorResult with SEC EDGAR data
        """
        if not form_types:
            form_types = self._get_default_form_types()
        
        if not start_date:
            start_date = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")
        if not end_date:
            end_date = datetime.now().strftime("%Y-%m-%d")
        
        # Search for CIK if not provided
        # Priority: ticker > name > existing CIK
        if not company_cik:
            if company_ticker:
                # Try to get CIK from ticker
                cik = await self.get_cik_by_ticker(company_ticker)
                if cik:
                    company_cik = cik
                else:
                    # Fallback to name search
                    if company_name:
                        cik_result = await self._search_company_cik(company_name, ticker=company_ticker)
                        if cik_result.success and cik_result.data:
                            company_cik = cik_result.data[0].get("cik")
            elif company_name:
                # Search by name only
                cik_result = await self._search_company_cik(company_name)
                if cik_result.success and cik_result.data:
                    company_cik = cik_result.data[0].get("cik")
            
            if not company_cik:
                return ConnectorResult(
                    success=False,
                    error=f"Could not find CIK for company: {company_name or company_ticker or 'unknown'}"
                )
        
        all_data = []
        errors = []
        
        for form_type in form_types:
            try:
                result = await self._fetch_company_filings(
                    company_cik=company_cik,
                    form_type=form_type,
                    start_date=start_date,
                    end_date=end_date
                )
                
                if result.success:
                    all_data.extend(result.data or [])
                else:
                    errors.append(f"Form {form_type}: {result.error}")
            except Exception as e:
                errors.append(f"Form {form_type}: {str(e)}")
                logger.error(f"Failed to fetch SEC filings for {form_type}: {e}")
        
        if errors:
            logger.warning(f"SEC EDGAR fetch completed with errors: {errors}")
        
        return ConnectorResult(
            success=len(all_data) > 0,
            data=all_data,
            error="; ".join(errors) if errors else None,
            metadata={
                "company_cik": company_cik,
                "form_count": len(form_types),
                "successful_forms": len(form_types) - len(errors),
                "total_records": len(all_data),
                "date_range": f"{start_date} to {end_date}"
            }
        )
    
    async def _search_company_cik(self, company_name: str, ticker: Optional[str] = None) -> ConnectorResult:
        """
        Search for company CIK by name or ticker.
        
        Enhanced search that:
        1. Checks cache first
        2. Searches by ticker if provided
        3. Searches by company name
        4. Caches results for future use
        """
        # Check cache first
        cache_key = ticker or company_name.lower()
        if cache_key in self._cik_cache:
            cached_cik = self._cik_cache[cache_key]
            logger.debug(f"CIK found in cache: {cache_key} -> {cached_cik}")
            return ConnectorResult(
                success=True,
                data=[{"cik": cached_cik, "source": "cache"}],
                metadata={"search_term": company_name, "ticker": ticker, "cached": True}
            )
        
        # Get company tickers data from SEC
        url = "https://www.sec.gov/files/company_tickers.json"
        
        headers = {
            "User-Agent": self.user_agent_header,
            "Accept": "application/json"
        }
        
        result = await self.make_request("GET", url, headers=headers)
        
        if not result.success:
            return result
        
        matches = []
        
        # Parse company tickers data
        if isinstance(result.data, dict):
            # SEC returns data in format: {"0": {"cik_str": "1234567", "ticker": "AAPL", "title": "Company Name"}, ...}
            for key, company_data in result.data.items():
                company_title = company_data.get("title", "").lower()
                company_ticker = company_data.get("ticker", "").upper()
                cik_str = str(company_data.get("cik_str", company_data.get("cik", "")))
                
                # Search by ticker first (more precise)
                if ticker and ticker.upper() == company_ticker:
                    match = {
                        "cik": cik_str.zfill(10),  # Pad to 10 digits
                        "title": company_data.get("title", ""),
                        "ticker": company_ticker,
                        "source": "ticker_match"
                    }
                    matches.append(match)
                    # Cache the result
                    self._cik_cache[ticker.upper()] = match["cik"]
                    self._cik_cache[company_title] = match["cik"]
                    self._ticker_cache[company_ticker] = match["cik"]
                    break
                
                # Search by company name (partial match)
                if company_name.lower() in company_title:
                    match = {
                        "cik": cik_str.zfill(10),
                        "title": company_data.get("title", ""),
                        "ticker": company_ticker,
                        "source": "name_match"
                    }
                    matches.append(match)
                    # Cache results
                    self._cik_cache[company_title] = match["cik"]
                    if company_ticker:
                        self._ticker_cache[company_ticker] = match["cik"]
        
        if matches:
            # Cache the first match for quick lookup
            first_match = matches[0]
            self._cik_cache[cache_key] = first_match["cik"]
            
            return ConnectorResult(
                success=True,
                data=matches,
                metadata={"search_term": company_name, "ticker": ticker, "matches": len(matches)}
            )
        
        return ConnectorResult(
            success=False,
            error=f"Could not find CIK for company: {company_name}" + (f" (ticker: {ticker})" if ticker else "")
        )
    
    async def get_cik_by_ticker(self, ticker: str) -> Optional[str]:
        """Get CIK by ticker symbol (with caching)."""
        ticker = ticker.upper().strip()
        
        # Check cache
        if ticker in self._ticker_cache:
            return self._ticker_cache[ticker]
        
        # Search for ticker
        result = await self._search_company_cik(company_name="", ticker=ticker)
        if result.success and result.data:
            cik = result.data[0].get("cik")
            if cik:
                self._ticker_cache[ticker] = cik
                return cik
        
        return None
    
    async def _fetch_company_filings(self,
                                   company_cik: str,
                                   form_type: str,
                                   start_date: str,
                                   end_date: str) -> ConnectorResult:
        """
        Fetch filings for a specific company and form type.
        
        Uses the Company Facts API which provides all XBRL data for a company.
        """
        # Normalize CIK to 10-digit format
        cik_normalized = str(company_cik).zfill(10)
        
        # SEC Company Facts API endpoint
        url = f"{self.source_config.base_url}/api/xbrl/companyfacts/CIK{cik_normalized}.json"
        
        # SEC requires proper User-Agent header with email
        headers = {
            "User-Agent": self.user_agent_header,
            "Accept": "application/json"
        }
        
        # Rate limiting is handled by http_client
        # SEC allows 10 requests per second, but we'll respect the config rate_limit
        result = await self.make_request("GET", url, headers=headers)
        
        if not result.success:
            return result
        
        # Parse SEC EDGAR response
        normalized_data = self.normalize_data(result.data)
        
        # Create provenance record
        provenance_record = self.create_provenance_record(
            source_url=url,
            data=result.data,
            original_unit="USD",
            original_currency="USD",
            confidence=0.98,  # SEC data is highly reliable
            metadata={
                "company_cik": company_cik,
                "form_type": form_type,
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
        """Normalize SEC EDGAR data to standard format."""
        if not isinstance(raw_data, dict):
            return []
        
        # Extract company information
        entity_name = raw_data.get("entityName", "")
        cik = raw_data.get("cik", "")
        
        # Extract financial data
        facts = raw_data.get("facts", {})
        us_gaap = facts.get("us-gaap", {})
        
        normalized_records = []
        
        # Look for revenue data
        revenue_concepts = [
            "Revenues",
            "RevenueFromContractWithCustomerExcludingAssessedTax",
            "SalesRevenueNet",
            "RevenueFromContractWithCustomerIncludingAssessedTax"
        ]
        
        for concept in revenue_concepts:
            if concept in us_gaap:
                concept_data = us_gaap[concept]
                units = concept_data.get("units", {})
                
                # Look for USD units
                for unit, data_list in units.items():
                    if "USD" in unit:
                        for data_point in data_list:
                            try:
                                # Extract financial data
                                value = data_point.get("val", 0)
                                end_date = data_point.get("end", "")
                                start_date = data_point.get("start", "")
                                form = data_point.get("form", "")
                                frame = data_point.get("frame", "")
                                
                                # Convert to numeric
                                try:
                                    value = float(value) if value else 0
                                except (ValueError, TypeError):
                                    continue
                                
                                if value <= 0:
                                    continue
                                
                                # Parse dates
                                try:
                                    if end_date:
                                        end_dt = datetime.strptime(end_date, "%Y-%m-%d")
                                    else:
                                        end_dt = None
                                    
                                    if start_date:
                                        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
                                    else:
                                        start_dt = None
                                except ValueError:
                                    continue
                                
                                # Create normalized record
                                normalized_record = {
                                    "entity_name": entity_name,
                                    "cik": cik,
                                    "concept": concept,
                                    "value": value,
                                    "unit": unit,
                                    "currency": "USD",
                                    "end_date": end_date,
                                    "start_date": start_date,
                                    "form": form,
                                    "frame": frame,
                                    "source": "SEC_EDGAR",
                                    "label_flag": True,  # Mark as label data
                                    "fiscal_year": end_dt.year if end_dt else None,
                                    "fiscal_period": self._determine_fiscal_period(end_dt) if end_dt else None
                                }
                                
                                normalized_records.append(normalized_record)
                                
                            except Exception as e:
                                logger.warning(f"Failed to normalize SEC data point: {e}")
                                continue
        
        return normalized_records
    
    def _determine_fiscal_period(self, date: datetime) -> str:
        """Determine fiscal period from date."""
        month = date.month
        if month in [1, 2, 3]:
            return "Q1"
        elif month in [4, 5, 6]:
            return "Q2"
        elif month in [7, 8, 9]:
            return "Q3"
        else:
            return "Q4"
    
    def _get_default_form_types(self) -> List[str]:
        """Get default form types for SEC filings."""
        return [
            "10-K",  # Annual report
            "10-Q",  # Quarterly report
            "8-K"    # Current report
        ]
    
    async def get_revenue_data(self,
                             company_cik: str,
                             start_date: Optional[str] = None,
                             end_date: Optional[str] = None) -> ConnectorResult:
        """Get revenue data for a specific company."""
        return await self.fetch_data(
            company_cik=company_cik,
            form_types=["10-K", "10-Q"],
            start_date=start_date,
            end_date=end_date
        )
    
    async def search_energy_companies(self) -> ConnectorResult:
        """Search for energy sector companies."""
        energy_keywords = [
            "oil", "gas", "petroleum", "energy", "exxon", "chevron", "shell", "bp", "total",
            "conocophillips", "marathon", "valero", "phillips", "hunt", "pioneer"
        ]
        
        # This would require implementing a company search endpoint
        # For now, return a placeholder
        return ConnectorResult(
            success=False,
            error="Company search not implemented - requires specific CIK"
        )

