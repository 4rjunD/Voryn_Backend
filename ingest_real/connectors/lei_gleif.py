"""
LEI/GLEIF connector for Legal Entity Identifier data
Uses async base connector pattern
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import logging

from .base import IDQualityConnector, ConnectorResult
from ..config import SourceConfig

logger = logging.getLogger(__name__)

class LEIConnector(IDQualityConnector):
    """Connector for Global Legal Entity Identifier Foundation (GLEIF) data."""
    
    def __init__(self, source_config: SourceConfig, **kwargs):
        super().__init__(source_config, **kwargs)
    
    async def fetch_data(self,
                        lei_codes: Optional[List[str]] = None,
                        country: Optional[str] = None,
                        search_term: Optional[str] = None,
                        **kwargs) -> ConnectorResult:
        """
        Fetch LEI data from GLEIF API.
        
        Args:
            lei_codes: List of specific LEI codes to fetch
            country: Country code to filter by (ISO 2-letter)
            search_term: Search term for company names
            
        Returns:
            ConnectorResult with LEI data
        """
        # GLEIF API endpoint - uses public API, no authentication required
        # Format: /api/v1/lei-records
        url = f"{self.source_config.base_url}/api/v1/lei-records"
        
        # GLEIF API uses JSON:API format with filter parameters
        params = {}
        if lei_codes:
            # For multiple LEIs, use comma-separated or multiple filter params
            if len(lei_codes) == 1:
                params["filter[lei]"] = lei_codes[0]
            else:
                # GLEIF API may need multiple filter params or use search
                params["filter[lei]"] = lei_codes[0]  # Use first, then iterate if needed
        if country:
            params["filter[entity.legalAddress.country]"] = country
        if search_term:
            # GLEIF search uses different parameter
            params["filter[entity.legalName.name]"] = search_term
        
        params["page[size]"] = 10  # Limit results per page (start small)
        params["page[number]"] = 1
        
        # GLEIF requires Accept header for JSON:API format
        headers = {
            "Accept": "application/vnd.api+json"
        }
        
        result = await self.make_request("GET", url, params=params, headers=headers)
        
        if not result.success:
            return result
        
        # Parse GLEIF response
        normalized_data = self.normalize_data(result.data)
        
        # Create provenance record
        provenance_record = self.create_provenance_record(
            source_url=url,
            data=result.data,
            original_unit=None,
            original_currency=None,
            confidence=0.95,  # LEI data is highly reliable
            metadata={
                "lei_codes": lei_codes,
                "country": country,
                "search_term": search_term
            }
        )
        
        return ConnectorResult(
            success=True,
            data=normalized_data,
            metadata=result.metadata,
            provenance_record=provenance_record
        )
    
    def normalize_data(self, raw_data: Any) -> List[Dict[str, Any]]:
        """Normalize GLEIF LEI data to standard format."""
        if not isinstance(raw_data, dict):
            return []
        
        # GLEIF API returns data in "data" field
        lei_records = raw_data.get("data", []) or raw_data.get("lei-records", [])
        if not lei_records:
            return []
        
        normalized_records = []
        
        for record in lei_records:
            try:
                # Extract LEI code
                lei = record.get("id", record.get("attributes", {}).get("lei", ""))
                if not lei:
                    continue
                
                # Extract entity information
                attributes = record.get("attributes", {})
                entity = attributes.get("entity", {})
                
                legal_name_obj = entity.get("legalName", {})
                legal_name = legal_name_obj.get("name", "") if isinstance(legal_name_obj, dict) else str(legal_name_obj)
                
                if not legal_name:
                    continue
                
                # Extract addresses
                legal_address = entity.get("legalAddress", {})
                headquarters_address = entity.get("headquartersAddress", {})
                
                # Use headquarters if available, otherwise legal address
                primary_address = headquarters_address if headquarters_address else legal_address
                
                country = primary_address.get("country", "") if primary_address else ""
                city = primary_address.get("city", "") if primary_address else ""
                region = primary_address.get("region", "") if primary_address else ""
                
                # Extract registration info
                registration = attributes.get("registration", {})
                initial_date = registration.get("initialRegistrationDate", "")
                last_update = registration.get("lastUpdateDate", "")
                status = registration.get("status", "")
                
                # Extract entity status
                entity_status = entity.get("entityStatus", "")
                entity_category = entity.get("entityCategory", "")
                legal_jurisdiction = entity.get("legalJurisdiction", "")
                
                # Create normalized record
                normalized_record = {
                    "lei": lei,
                    "legal_name": legal_name,
                    "country": country,
                    "city": city,
                    "region": region,
                    "legal_jurisdiction": legal_jurisdiction,
                    "entity_status": entity_status,
                    "entity_category": entity_category,
                    "registration_status": status,
                    "initial_registration_date": initial_date,
                    "last_update_date": last_update,
                    "source": "GLEIF",
                    "timestamp": datetime.now().isoformat()
                }
                
                # Add address details if available
                if primary_address:
                    address_lines = primary_address.get("addressLines", [])
                    if address_lines:
                        normalized_record["address"] = ", ".join(address_lines)
                    normalized_record["postal_code"] = primary_address.get("postalCode", "")
                
                normalized_records.append(normalized_record)
                
            except Exception as e:
                logger.warning(f"Failed to normalize LEI record: {e}")
                continue
        
        return normalized_records

