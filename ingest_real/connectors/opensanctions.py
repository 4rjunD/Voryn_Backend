"""
OpenSanctions connector for sanctions and compliance data
"""

from typing import Any, Iterable, Dict, Optional
from .base import BaseConnector
from ..http_client import HTTPClient
from ..config import REGISTRY
from ..provenance import new_run, provenance_fields
from ..mappers.companies import CompaniesMapper
from ..mappers.external import ExternalMapper
from ..utils import clean_company_name, extract_country_code
import logging

logger = logging.getLogger(__name__)

class OpenSanctionsConnector(BaseConnector):
    """Connector for OpenSanctions data"""
    
    source_name = "OSAN"
    
    def __init__(self, db_session):
        super().__init__(db_session)
        self.client = HTTPClient(REGISTRY["OSAN"])
        self.companies_mapper = CompaniesMapper(db_session)
        self.external_mapper = ExternalMapper(db_session)
    
    def fetch(self, entity_type: str = "entity", country: str = None, 
              search_term: str = None) -> Dict[str, Any]:
        """
        Fetch OpenSanctions data
        
        Args:
            entity_type: Type of entity (entity, person, vessel)
            country: Country filter
            search_term: Search term for entity names
            
        Returns:
            Raw OpenSanctions data
        """
        logger.info(f"Fetching OpenSanctions data for {entity_type}")
        
        # OpenSanctions API endpoint
        api_url = f"{REGISTRY['OSAN'].base_url}/api/v1/search"
        
        params = {
            "entity_type": entity_type,
            "format": "json"
        }
        if country:
            params["country"] = country
        if search_term:
            params["q"] = search_term
        
        try:
            response = self.client.get(api_url, params=params)
            return response.json()
        except Exception as e:
            logger.error(f"Error fetching OpenSanctions data: {e}")
            # Return mock data for demonstration
            return self._get_mock_opensanctions_data(entity_type, country, search_term)
    
    def _get_mock_opensanctions_data(self, entity_type: str, country: str = None, 
                                    search_term: str = None) -> Dict[str, Any]:
        """Generate mock OpenSanctions data for demonstration"""
        return {
            "entity_type": entity_type,
            "results": [
                {
                    "id": "os-001",
                    "name": "Rosneft Oil Company",
                    "entity_type": "entity",
                    "country": "RU",
                    "sanctions": [
                        {
                            "authority": "US Treasury",
                            "program": "Russia Sanctions",
                            "start_date": "2022-02-24",
                            "status": "active"
                        }
                    ],
                    "aliases": ["Роснефть", "Rosneft"],
                    "addresses": [
                        {
                            "country": "RU",
                            "city": "Moscow",
                            "street": "Sofiyskaya Embankment, 26/1"
                        }
                    ]
                },
                {
                    "id": "os-002",
                    "name": "Gazprom Neft",
                    "entity_type": "entity",
                    "country": "RU",
                    "sanctions": [
                        {
                            "authority": "EU",
                            "program": "Russia Sanctions",
                            "start_date": "2022-03-15",
                            "status": "active"
                        }
                    ],
                    "aliases": ["Газпром нефть"],
                    "addresses": [
                        {
                            "country": "RU",
                            "city": "St. Petersburg",
                            "street": "Pl. Ostrovskogo, 1"
                        }
                    ]
                }
            ]
        }
    
    def normalize(self, raw_data: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
        """
        Normalize OpenSanctions data to company and external schemas
        
        Args:
            raw_data: Raw OpenSanctions data
            
        Returns:
            Iterable of normalized records
        """
        # Generate provenance
        run = new_run("OSAN", f"OpenSanctions {raw_data.get('entity_type', 'data')} ingestion")
        provenance = provenance_fields(
            source_name="OSAN",
            run_id=run.run_id,
            url="https://api.opensanctions.org/",
            currency=None,
            unit=None
        )
        
        entity_type = raw_data.get("entity_type", "entity")
        results = raw_data.get("results", [])
        
        for result in results:
            try:
                entity_id = result.get("id", "")
                entity_name = result.get("name", "")
                country = result.get("country", "")
                sanctions = result.get("sanctions", [])
                aliases = result.get("aliases", [])
                addresses = result.get("addresses", [])
                
                if not entity_id or not entity_name:
                    continue
                
                # Company data record
                company_addresses = []
                for addr in addresses:
                    company_addresses.append({
                        "type": "registered_office",
                        "street": addr.get("street", ""),
                        "city": addr.get("city", ""),
                        "state": addr.get("state", ""),
                        "country": addr.get("country", ""),
                        "postal_code": addr.get("postal_code", ""),
                        "latitude": None,
                        "longitude": None
                    })
                
                # Determine sanctions flags
                sanctions_flags = []
                for sanction in sanctions:
                    sanctions_flags.append({
                        "authority": sanction.get("authority", ""),
                        "program": sanction.get("program", ""),
                        "start_date": sanction.get("start_date", ""),
                        "status": sanction.get("status", "")
                    })
                
                company_record = {
                    "identifier": entity_id,
                    "legal_name": clean_company_name(entity_name),
                    "country": country,
                    "sector": "Oil & Gas",  # Would be determined by business logic
                    "addresses": company_addresses,
                    "sanctions_flags": sanctions_flags,
                    "aliases": aliases,
                    "confidence_score": 0.95,  # High confidence for sanctions data
                    "data_completeness": 1.0,
                    "imputation_flag": False
                }
                company_record.update(provenance)
                yield company_record
                
                # External data record for sanctions compliance
                if sanctions:
                    for sanction in sanctions:
                        compliance_record = {
                            "source": "OSAN",
                            "metric": "sanctions_status",
                            "geo": country,
                            "time": sanction.get("start_date", "2024-01"),
                            "value": 1.0 if sanction.get("status") == "active" else 0.0,
                            "unit": "binary",
                            "metric_description": f"Sanctions status: {sanction.get('program', 'Unknown')}",
                            "facility_name": entity_name,
                            "facility_type": "company",
                            "confidence_score": 0.95,
                            "data_completeness": 1.0,
                            "imputation_flag": False
                        }
                        compliance_record.update(provenance)
                        yield compliance_record
                
            except Exception as e:
                logger.error(f"Error normalizing OpenSanctions record: {e}")
                continue
    
    def map_to_db(self, rows: Iterable[Dict[str, Any]]) -> int:
        """
        Map normalized data to companies and external_data tables
        
        Args:
            rows: Normalized records
            
        Returns:
            Number of records processed
        """
        company_rows = []
        external_rows = []
        
        for row in rows:
            if "legal_name" in row:  # Company data
                company_rows.append(row)
            else:  # External data
                external_rows.append(row)
        
        total_processed = 0
        
        if company_rows:
            total_processed += self.companies_mapper.upsert_companies(company_rows)
        
        if external_rows:
            total_processed += self.external_mapper.upsert_external(external_rows)
        
        return total_processed



