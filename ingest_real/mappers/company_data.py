"""
Mapper for company data to Voryn database schema.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class CompanyDataMapper:
    """Maps company data from various sources to Voryn company table."""
    
    def __init__(self):
        self.sector_mapping = {
            'oil & gas': 'Oil & Gas',
            'oil and gas': 'Oil & Gas',
            'petroleum': 'Oil & Gas',
            'energy': 'Oil & Gas',
            'mining': 'Mining',
            'agriculture': 'Agriculture',
            'telecommunications': 'Telecommunications',
            'manufacturing': 'Manufacturing'
        }
    
    def map_company_data(self, company_records: List[Dict[str, Any]], 
                        provenance: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Map company data to Voryn company schema.
        
        Args:
            company_records: List of company records
            provenance: Provenance information
        
        Returns:
            List of records mapped to Voryn company schema
        """
        mapped_records = []
        
        for record in company_records:
            try:
                mapped_record = {
                    # Core company fields
                    'identifier': record.get('identifier', record.get('id')),
                    'opencorporates_id': record.get('opencorporates_id'),
                    'legal_name': record.get('legal_name', record.get('name')),
                    'country': record.get('country'),
                    'sector': self._normalize_sector(record.get('sector')),
                    'addresses': self._format_addresses(record.get('addresses', [])),
                    
                    # Financial fields
                    'estimated_revenue': record.get('estimated_revenue'),
                    'reported_tax': record.get('reported_tax'),
                    'expected_tax': record.get('expected_tax'),
                    'tax_gap': record.get('tax_gap'),
                    'discrepancy_score': record.get('discrepancy_score'),
                    
                    # Risk assessment
                    'risk_level': record.get('risk_level'),
                    'confidence_score': record.get('confidence_score', 1.0),
                    
                    # Provenance fields
                    'source_name': provenance.get('source_name'),
                    'source_url': provenance.get('source_url'),
                    'fetch_timestamp': provenance.get('fetch_timestamp'),
                    'run_id': provenance.get('run_id'),
                    'raw_blob_path': provenance.get('raw_blob_path'),
                    'license_terms': provenance.get('license_terms'),
                    
                    # Metadata
                    'created_at': datetime.utcnow().isoformat(),
                    'updated_at': datetime.utcnow().isoformat()
                }
                
                # Validate required fields
                if self._validate_record(mapped_record):
                    mapped_records.append(mapped_record)
                else:
                    logger.warning(f"Invalid company record skipped: {record}")
            
            except Exception as e:
                logger.error(f"Error mapping company record: {e}")
                continue
        
        logger.info(f"Mapped {len(mapped_records)} company records")
        return mapped_records
    
    def _normalize_sector(self, sector: str) -> str:
        """Normalize sector name."""
        if not sector:
            return 'Unknown'
        
        sector_lower = sector.lower().strip()
        return self.sector_mapping.get(sector_lower, sector.title())
    
    def _format_addresses(self, addresses: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Format addresses for storage."""
        if not addresses:
            return []
        
        formatted_addresses = []
        for address in addresses:
            formatted_address = {
                'type': address.get('type', 'business'),
                'street': address.get('street'),
                'city': address.get('city'),
                'state': address.get('state'),
                'postal_code': address.get('postal_code'),
                'country': address.get('country'),
                'latitude': address.get('latitude'),
                'longitude': address.get('longitude')
            }
            formatted_addresses.append(formatted_address)
        
        return formatted_addresses
    
    def _validate_record(self, record: Dict[str, Any]) -> bool:
        """Validate a mapped record has required fields."""
        required_fields = ['legal_name', 'country', 'sector']
        
        for field in required_fields:
            if field not in record or record[field] is None:
                logger.warning(f"Missing required field: {field}")
                return False
        
        return True
