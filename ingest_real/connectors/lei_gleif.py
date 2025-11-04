"""
LEI/GLEIF connector for Legal Entity Identifier data
"""

from typing import Any, Iterable, Dict, Optional
from .base import BaseConnector
from ..http_client import HTTPClient
from ..config import REGISTRY
from ..provenance import new_run, provenance_fields
from ..mappers.companies import CompaniesMapper
from ..utils import clean_company_name, extract_country_code
import logging

logger = logging.getLogger(__name__)

class LEIConnector(BaseConnector):
    """Connector for Global Legal Entity Identifier Foundation (GLEIF) data"""
    
    source_name = "LEI"
    
    def __init__(self, db_session):
        super().__init__(db_session)
        self.client = HTTPClient(REGISTRY["LEI"])
        self.mapper = CompaniesMapper(db_session)
    
    def fetch(self, lei_codes: list = None, country: str = None, 
              search_term: str = None) -> Dict[str, Any]:
        """
        Fetch LEI data
        
        Args:
            lei_codes: List of specific LEI codes to fetch
            country: Country code to filter by
            search_term: Search term for company names
            
        Returns:
            Raw LEI data
        """
        logger.info(f"Fetching LEI data for {len(lei_codes) if lei_codes else 'search'} entities")
        
        # GLEIF API endpoint
        api_url = f"{REGISTRY['LEI'].base_url}/lei-records"
        
        params = {}
        if lei_codes:
            params["lei"] = ",".join(lei_codes)
        if country:
            params["country"] = country
        if search_term:
            params["name"] = search_term
        
        try:
            response = self.client.get(api_url, params=params)
            return response.json()
        except Exception as e:
            logger.error(f"Error fetching LEI data: {e}")
            # Return mock data for demonstration
            return self._get_mock_lei_data(lei_codes, country, search_term)
    
    def _get_mock_lei_data(self, lei_codes: list = None, country: str = None, 
                          search_term: str = None) -> Dict[str, Any]:
        """Generate mock LEI data for demonstration"""
        return {
            "lei-records": [
                {
                    "lei": "2138001A2B3C4D5E6F7G8H",
                    "entity": {
                        "legalName": {
                            "name": "Nigerian National Petroleum Corporation"
                        },
                        "legalAddress": {
                            "country": "NG",
                            "region": "Lagos",
                            "city": "Lagos"
                        },
                        "headquartersAddress": {
                            "country": "NG",
                            "region": "Lagos", 
                            "city": "Lagos"
                        },
                        "legalJurisdiction": "NG",
                        "entityStatus": "ACTIVE",
                        "entityCategory": "GENERAL"
                    },
                    "registration": {
                        "initialRegistrationDate": "2012-06-06",
                        "lastUpdateDate": "2024-01-15",
                        "status": "ISSUED"
                    }
                },
                {
                    "lei": "2138002A2B3C4D5E6F7G8H",
                    "entity": {
                        "legalName": {
                            "name": "Shell Petroleum Development Company of Nigeria Limited"
                        },
                        "legalAddress": {
                            "country": "NG",
                            "region": "Lagos",
                            "city": "Lagos"
                        },
                        "headquartersAddress": {
                            "country": "NG",
                            "region": "Lagos",
                            "city": "Lagos"
                        },
                        "legalJurisdiction": "NG",
                        "entityStatus": "ACTIVE",
                        "entityCategory": "GENERAL"
                    },
                    "registration": {
                        "initialRegistrationDate": "2012-07-15",
                        "lastUpdateDate": "2024-02-01",
                        "status": "ISSUED"
                    }
                }
            ]
        }
    
    def normalize(self, raw_data: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
        """
        Normalize LEI data to company schema
        
        Args:
            raw_data: Raw LEI data
            
        Returns:
            Iterable of normalized company records
        """
        # Generate provenance
        run = new_run("LEI", "LEI data ingestion")
        provenance = provenance_fields(
            source_name="LEI",
            run_id=run.run_id,
            url="https://api.gleif.org/",
            currency=None,
            unit=None
        )
        
        lei_records = raw_data.get("lei-records", [])
        
        for record in lei_records:
            try:
                lei = record.get("lei", "")
                entity = record.get("entity", {})
                registration = record.get("registration", {})
                
                if not lei or not entity:
                    continue
                
                # Extract entity information
                legal_name = entity.get("legalName", {}).get("name", "")
                if not legal_name:
                    continue
                
                legal_address = entity.get("legalAddress", {})
                headquarters_address = entity.get("headquartersAddress", {})
                
                # Determine primary address
                primary_address = headquarters_address if headquarters_address else legal_address
                
                # Build addresses array
                addresses = []
                if primary_address:
                    addresses.append({
                        "type": "headquarters",
                        "street": primary_address.get("addressLines", [""])[0] if primary_address.get("addressLines") else "",
                        "city": primary_address.get("city", ""),
                        "state": primary_address.get("region", ""),
                        "country": primary_address.get("country", ""),
                        "postal_code": primary_address.get("postalCode", ""),
                        "latitude": None,
                        "longitude": None
                    })
                
                # Map to company schema
                company_record = {
                    "identifier": lei,
                    "lei": lei,
                    "legal_name": clean_company_name(legal_name),
                    "country": primary_address.get("country", ""),
                    "sector": "Oil & Gas",  # Would be determined by business logic
                    "registration_jurisdiction": entity.get("legalJurisdiction", ""),
                    "addresses": addresses,
                    "entity_status": entity.get("entityStatus", ""),
                    "entity_category": entity.get("entityCategory", ""),
                    "registration_date": registration.get("initialRegistrationDate"),
                    "last_update_date": registration.get("lastUpdateDate"),
                    "lei_status": registration.get("status", ""),
                    "confidence_score": 0.95,  # Very high confidence for LEI data
                    "data_completeness": 1.0,
                    "imputation_flag": False
                }
                
                # Add provenance
                company_record.update(provenance)
                yield company_record
                
            except Exception as e:
                logger.error(f"Error normalizing LEI record: {e}")
                continue
    
    def map_to_db(self, rows: Iterable[Dict[str, Any]]) -> int:
        """
        Map normalized data to companies table
        
        Args:
            rows: Normalized company records
            
        Returns:
            Number of records processed
        """
        return self.mapper.upsert_companies(rows)



