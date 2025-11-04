"""
Mapper for tax data to Voryn database schema.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class TaxDataMapper:
    """Maps tax data from various sources to Voryn tax_data table."""
    
    def __init__(self):
        self.tax_type_mapping = {
            'corporate_income_tax': 'Corporate Income Tax',
            'vat': 'Value Added Tax',
            'sales_tax': 'Sales Tax',
            'withholding_tax': 'Withholding Tax',
            'royalty': 'Royalty',
            'dividend_tax': 'Dividend Tax'
        }
    
    def map_tax_data(self, tax_records: List[Dict[str, Any]], 
                    provenance: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Map tax data to Voryn tax_data schema.
        
        Args:
            tax_records: List of tax records
            provenance: Provenance information
        
        Returns:
            List of records mapped to Voryn tax_data schema
        """
        mapped_records = []
        
        for record in tax_records:
            try:
                mapped_record = {
                    # Core tax fields
                    'year': record.get('year'),
                    'reported_tax_usd': record.get('reported_tax_usd', record.get('reported_tax')),
                    'fiscal_period': record.get('fiscal_period', record.get('year')),
                    'company_id': record.get('company_id'),
                    
                    # Tax type and details
                    'tax_type': self._normalize_tax_type(record.get('tax_type')),
                    'tax_jurisdiction': record.get('tax_jurisdiction', record.get('country')),
                    'tax_rate': record.get('tax_rate'),
                    'tax_base': record.get('tax_base'),
                    
                    # Additional fields
                    'filing_date': record.get('filing_date'),
                    'due_date': record.get('due_date'),
                    'payment_status': record.get('payment_status'),
                    'refund_amount': record.get('refund_amount'),
                    
                    # Provenance fields
                    'source_name': provenance.get('source_name'),
                    'source_url': provenance.get('source_url'),
                    'fetch_timestamp': provenance.get('fetch_timestamp'),
                    'run_id': provenance.get('run_id'),
                    'raw_blob_path': provenance.get('raw_blob_path'),
                    'license_terms': provenance.get('license_terms'),
                    'original_currency': record.get('original_currency', 'USD'),
                    
                    # Quality indicators
                    'confidence_score': record.get('confidence_score', 0.9),
                    'data_completeness': record.get('data_completeness', 1.0),
                    'imputation_flag': record.get('imputation_flag', False),
                    
                    # Metadata
                    'created_at': datetime.utcnow().isoformat(),
                    'updated_at': datetime.utcnow().isoformat()
                }
                
                # Validate required fields
                if self._validate_record(mapped_record):
                    mapped_records.append(mapped_record)
                else:
                    logger.warning(f"Invalid tax record skipped: {record}")
            
            except Exception as e:
                logger.error(f"Error mapping tax record: {e}")
                continue
        
        logger.info(f"Mapped {len(mapped_records)} tax records")
        return mapped_records
    
    def _normalize_tax_type(self, tax_type: str) -> str:
        """Normalize tax type."""
        if not tax_type:
            return 'Corporate Income Tax'
        
        tax_type_lower = tax_type.lower().strip()
        return self.tax_type_mapping.get(tax_type_lower, tax_type.title())
    
    def _validate_record(self, record: Dict[str, Any]) -> bool:
        """Validate a mapped record has required fields."""
        required_fields = ['year', 'reported_tax_usd', 'company_id']
        
        for field in required_fields:
            if field not in record or record[field] is None:
                logger.warning(f"Missing required field: {field}")
                return False
        
        # Validate tax amount is non-negative
        if record.get('reported_tax_usd', 0) < 0:
            logger.warning(f"Invalid tax amount: {record.get('reported_tax_usd')}")
            return False
        
        return True
