"""
EITI (Extractive Industries Transparency Initiative) Connector

Fetches payment transparency data for use as CONSTRAINT data only.
"""

import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
import logging

from .base import ConstraintConnector, ConnectorResult
from ..config import SourceConfig

logger = logging.getLogger(__name__)

class EITIConnector(ConstraintConnector):
    """Connector for EITI data sources."""
    
    def __init__(self, source_config: SourceConfig, **kwargs):
        super().__init__(source_config, **kwargs)
    
    async def fetch_data(self,
                        countries: Optional[List[str]] = None,
                        years: Optional[List[int]] = None,
                        payment_types: Optional[List[str]] = None,
                        **kwargs) -> ConnectorResult:
        """
        Fetch payment data from EITI API.
        
        Args:
            countries: List of country codes
            years: List of years to fetch
            payment_types: List of payment types (royalties, taxes, etc.)
            
        Returns:
            ConnectorResult with EITI payment data
        """
        if not countries:
            countries = self._get_default_countries()
        
        if not years:
            years = self._get_default_years()
        
        if not payment_types:
            payment_types = self._get_default_payment_types()
        
        all_data = []
        errors = []
        
        for country in countries:
            try:
                result = await self._fetch_country_payments(
                    country=country,
                    years=years,
                    payment_types=payment_types
                )
                
                if result.success:
                    all_data.extend(result.data or [])
                else:
                    errors.append(f"Country {country}: {result.error}")
            except Exception as e:
                errors.append(f"Country {country}: {str(e)}")
                logger.error(f"Failed to fetch EITI data for {country}: {e}")
        
        if errors:
            logger.warning(f"EITI fetch completed with errors: {errors}")
        
        return ConnectorResult(
            success=len(all_data) > 0,
            data=all_data,
            error="; ".join(errors) if errors else None,
            metadata={
                "country_count": len(countries),
                "successful_countries": len(countries) - len(errors),
                "total_records": len(all_data),
                "years": years,
                "payment_types": payment_types
            }
        )
    
    async def _fetch_country_payments(self,
                                    country: str,
                                    years: List[int],
                                    payment_types: List[str]) -> ConnectorResult:
        """
        Fetch payment data for a specific country.
        
        Note: EITI does not appear to have a REST API.
        This method may need to be updated to use:
        - Data downloads (CSV/Excel from eiti.org/data)
        - Web scraping from EITI data portal
        - Alternative data service
        """
        # EITI data portal URL
        # Note: Actual API endpoint not found - may need data download approach
        url = f"{self.source_config.base_url}/data"
        
        params = {
            "country": country,
            "year": ",".join(map(str, years)),
            "payment_type": ",".join(payment_types),
            "format": "json",
            "limit": 1000
        }
        
        # Try data portal first
        result = await self.make_request("GET", url, params=params)
        
        # If that fails, try alternative endpoints
        if not result.success:
            # Try alternative URL structure
            alt_url = f"{self.source_config.base_url}/api/payments"
            result = await self.make_request("GET", alt_url, params=params)
        
        if not result.success:
            return result
        
        # Parse EITI response
        normalized_data = self.normalize_data(result.data)
        
        # Create provenance record
        provenance_record = self.create_provenance_record(
            source_url=url,
            data=result.data,
            original_unit="USD",
            original_currency="USD",
            confidence=0.85,  # EITI data quality varies by country
            metadata={
                "country": country,
                "years": years,
                "payment_types": payment_types
            }
        )
        
        return ConnectorResult(
            success=True,
            data=normalized_data,
            metadata=result.metadata,
            provenance_record=provenance_record
        )
    
    def normalize_data(self, raw_data: Any) -> List[Dict[str, Any]]:
        """Normalize EITI data to standard format."""
        if not isinstance(raw_data, dict):
            return []
        
        results = raw_data.get("results", [])
        if not results:
            return []
        
        normalized_records = []
        
        for record in results:
            try:
                # Extract key fields
                country = record.get("country", "")
                year = record.get("year", 0)
                payment_type = record.get("payment_type", "")
                company = record.get("company", "")
                government = record.get("government", "")
                
                # Extract payment amounts
                amount_usd = record.get("amount_usd", 0)
                amount_local = record.get("amount_local", 0)
                local_currency = record.get("local_currency", "")
                
                # Convert to numeric
                try:
                    amount_usd = float(amount_usd) if amount_usd else 0
                    amount_local = float(amount_local) if amount_local else 0
                    year = int(year) if year else 0
                except (ValueError, TypeError):
                    continue
                
                if amount_usd <= 0 or year <= 0:
                    continue
                
                # Create normalized record
                normalized_record = {
                    "year": year,
                    "country": country,
                    "payment_type": payment_type,
                    "company": company,
                    "government": government,
                    "amount_usd": amount_usd,
                    "amount_local": amount_local,
                    "local_currency": local_currency,
                    "currency": "USD",
                    "source": "EITI",
                    "constraint_flag": True,  # Mark as constraint data
                    "data_quality": record.get("data_quality", "unknown"),
                    "reporting_company": record.get("reporting_company", ""),
                    "reporting_government": record.get("reporting_government", "")
                }
                
                normalized_records.append(normalized_record)
                
            except Exception as e:
                logger.warning(f"Failed to normalize EITI record: {e}")
                continue
        
        return normalized_records
    
    def _get_default_countries(self) -> List[str]:
        """Get default country codes for EITI data."""
        return [
            "NGA",  # Nigeria
            "AGO",  # Angola
            "DZA",  # Algeria
            "GAB",  # Gabon
            "GNQ",  # Equatorial Guinea
            "COG",  # Republic of the Congo
            "CMR",  # Cameroon
            "TCD",  # Chad
            "SSD",  # South Sudan
            "GHA",  # Ghana
            "UGA",  # Uganda
            "TZA",  # Tanzania
            "MOZ",  # Mozambique
            "ZAF",  # South Africa
            "BWA"   # Botswana
        ]
    
    def _get_default_years(self) -> List[int]:
        """Get default years for EITI data."""
        current_year = datetime.now().year
        return list(range(current_year - 5, current_year + 1))
    
    def _get_default_payment_types(self) -> List[str]:
        """Get default payment types for EITI data."""
        return [
            "royalties",
            "taxes",
            "bonuses",
            "fees",
            "dividends",
            "production_sharing",
            "profit_sharing",
            "signature_bonus",
            "rental_fees",
            "surface_rental"
        ]
    
    async def get_payments_by_company(self,
                                    company_name: str,
                                    countries: Optional[List[str]] = None,
                                    years: Optional[List[int]] = None) -> ConnectorResult:
        """Get payment data for a specific company."""
        # This would require additional API calls to search by company
        # For now, we'll fetch all data and filter
        result = await self.fetch_data(countries=countries, years=years)
        
        if not result.success:
            return result
        
        # Filter by company name
        filtered_data = []
        for record in result.data or []:
            if company_name.lower() in record.get("company", "").lower():
                filtered_data.append(record)
        
        return ConnectorResult(
            success=True,
            data=filtered_data,
            metadata={
                **result.metadata,
                "filtered_by_company": company_name,
                "filtered_records": len(filtered_data)
            }
        )
    
    async def get_payments_by_type(self,
                                 payment_type: str,
                                 countries: Optional[List[str]] = None,
                                 years: Optional[List[int]] = None) -> ConnectorResult:
        """Get payment data for a specific payment type."""
        return await self.fetch_data(
            countries=countries,
            years=years,
            payment_types=[payment_type]
        )