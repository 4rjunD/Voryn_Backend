"""
UK Companies House Connector

Fetches UK company registration data for use as ID_QUALITY data.
Uses HTTP Basic Auth with API key as username.
"""

import asyncio
import base64
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
import logging

from .base import IDQualityConnector, ConnectorResult
from ..config import SourceConfig

logger = logging.getLogger(__name__)

class CompaniesHouseConnector(IDQualityConnector):
    """Connector for UK Companies House data sources."""
    
    def __init__(self, source_config: SourceConfig, **kwargs):
        super().__init__(source_config, **kwargs)
        self.api_key = self._get_api_key()
        if not self.api_key:
            raise ValueError("UK Companies House API key is required")
    
    def _get_api_key(self) -> Optional[str]:
        """Get UK Companies House API key from environment."""
        import os
        return os.getenv(self.source_config.api_key_env or "UKCH_API_KEY")
    
    def _get_auth_headers(self) -> Dict[str, str]:
        """Generate Basic Auth headers for UK Companies House."""
        # UK Companies House uses Basic Auth: username=API key, password=empty
        credentials = f"{self.api_key}:"
        encoded = base64.b64encode(credentials.encode()).decode()
        return {
            "Authorization": f"Basic {encoded}",
            "Accept": "application/json"
        }
    
    async def fetch_data(self,
                        company_number: Optional[str] = None,
                        search_term: Optional[str] = None,
                        company_status: str = "active",
                        **kwargs) -> ConnectorResult:
        """
        Fetch data from UK Companies House API.
        
        Args:
            company_number: Specific company number (e.g., "00000006")
            search_term: Search term for company names
            company_status: Company status filter (active, dissolved, etc.)
            
        Returns:
            ConnectorResult with Companies House data
        """
        if company_number:
            # Get specific company
            url = f"{self.source_config.base_url}/company/{company_number}"
            params = None
        elif search_term:
            # Search companies
            url = f"{self.source_config.base_url}/search/companies"
            params = {
                "q": search_term,
                "items_per_page": 100
            }
            if company_status:
                params["status"] = company_status
        else:
            return ConnectorResult(
                success=False,
                error="Either company_number or search_term must be provided"
            )
        
        # Get Basic Auth headers
        headers = self._get_auth_headers()
        
        result = await self.make_request("GET", url, params=params, headers=headers)
        
        if not result.success:
            return result
        
        # Parse Companies House response
        normalized_data = self.normalize_data(result.data)
        
        # Create provenance record
        provenance_record = self.create_provenance_record(
            source_url=url,
            data=result.data,
            original_unit="none",
            original_currency=None,
            confidence=0.95,  # Official registry data is highly reliable
            metadata={
                "company_number": company_number,
                "search_term": search_term,
                "company_status": company_status
            }
        )
        
        return ConnectorResult(
            success=True,
            data=normalized_data,
            metadata=result.metadata,
            provenance_record=provenance_record
        )
    
    def normalize_data(self, raw_data: Any) -> List[Dict[str, Any]]:
        """Normalize Companies House data to standard format."""
        if not isinstance(raw_data, dict):
            return []
        
        normalized_records = []
        
        # Handle search results (multiple companies)
        if "items" in raw_data:
            companies = raw_data["items"]
        else:
            # Single company response
            companies = [raw_data]
        
        for company in companies:
            try:
                company_number = company.get("company_number") or company.get("company_number")
                company_name = company.get("company_name") or company.get("title", "")
                
                if not company_number:
                    continue
                
                # Build address information
                addresses = []
                registered_address = company.get("registered_office_address", {})
                if registered_address:
                    address_parts = []
                    if registered_address.get("address_line_1"):
                        address_parts.append(registered_address["address_line_1"])
                    if registered_address.get("address_line_2"):
                        address_parts.append(registered_address["address_line_2"])
                    
                    addresses.append({
                        "type": "registered_office",
                        "street": ", ".join(address_parts),
                        "city": registered_address.get("locality", ""),
                        "state": registered_address.get("region", ""),
                        "country": "United Kingdom",
                        "postal_code": registered_address.get("postal_code", ""),
                        "address_line_1": registered_address.get("address_line_1", ""),
                        "address_line_2": registered_address.get("address_line_2", ""),
                        "locality": registered_address.get("locality", ""),
                        "region": registered_address.get("region", "")
                    })
                
                # Extract ownership information
                ownership_structure = []
                psc = company.get("persons_with_significant_control", [])
                if psc:
                    for person in psc:
                        ownership_structure.append({
                            "name": person.get("name", ""),
                            "type": person.get("kind", ""),
                            "control": person.get("natures_of_control", [])
                        })
                
                # Extract officers
                officers = []
                officers_list = company.get("officers", {}).get("items", []) if isinstance(company.get("officers"), dict) else company.get("officers", [])
                for officer in officers_list:
                    officers.append({
                        "name": officer.get("name", ""),
                        "role": officer.get("officer_role", ""),
                        "appointed_on": officer.get("appointed_on", "")
                    })
                
                normalized_record = {
                    "identifier": company_number,
                    "legal_name": company_name,
                    "company_number": company_number,
                    "company_status": company.get("company_status", ""),
                    "company_type": company.get("company_type", ""),
                    "date_of_creation": company.get("date_of_creation"),
                    "date_of_dissolution": company.get("date_of_dissolution"),
                    "country": "GBR",
                    "registration_number": company_number,
                    "registration_jurisdiction": "GBR",
                    "addresses": addresses,
                    "sic_codes": company.get("sic_codes", []),
                    "ownership_structure": ownership_structure,
                    "officers": officers,
                    "source": "UKCH",
                    "confidence_score": 0.95,  # Official registry data
                    "data_completeness": 0.9 if addresses else 0.7
                }
                
                normalized_records.append(normalized_record)
                
            except Exception as e:
                logger.warning(f"Failed to normalize Companies House record: {e}")
                continue
        
        return normalized_records
    
    async def get_company(self, company_number: str) -> ConnectorResult:
        """Get specific company by company number."""
        return await self.fetch_data(company_number=company_number)
    
    async def search_companies(self, search_term: str, company_status: str = "active") -> ConnectorResult:
        """Search for companies by name."""
        return await self.fetch_data(search_term=search_term, company_status=company_status)
    
    async def get_company_officers(self, company_number: str) -> ConnectorResult:
        """Get officers for a specific company."""
        url = f"{self.source_config.base_url}/company/{company_number}/officers"
        headers = self._get_auth_headers()
        
        result = await self.make_request("GET", url, headers=headers)
        
        if not result.success:
            return result
        
        # Parse officers data
        officers_data = result.data if isinstance(result.data, dict) else {}
        officers_list = officers_data.get("items", [])
        
        return ConnectorResult(
            success=True,
            data=officers_list,
            metadata=result.metadata
        )
