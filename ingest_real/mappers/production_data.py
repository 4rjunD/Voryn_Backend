"""
Mapper for production data to Voryn database schema.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class ProductionDataMapper:
    """Maps production data from various sources to Voryn production_data table."""
    
    def __init__(self):
        self.unit_conversions = {
            'bbl': 0.136,  # barrels to metric tons
            'barrel': 0.136,
            'mt': 1.0,     # metric tons
            'tonne': 1.0,
            'kg': 0.001,   # kilograms to metric tons
            'ton': 1.0
        }
    
    def map_production_data(self, production_records: List[Dict[str, Any]], 
                          provenance: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Map production data to Voryn production_data schema.
        
        Args:
            production_records: List of production records
            provenance: Provenance information
        
        Returns:
            List of records mapped to Voryn production_data schema
        """
        mapped_records = []
        
        for record in production_records:
            try:
                # Convert volume to metric tons
                volume_bbl = self._convert_to_bbl(record.get('volume'), record.get('unit'))
                
                mapped_record = {
                    # Core production fields
                    'year_month': record.get('year_month'),
                    'field_name': record.get('field_name', record.get('location')),
                    'volume_bbl': volume_bbl,
                    'company_id': record.get('company_id'),
                    'country': record.get('country'),
                    
                    # Additional fields
                    'product_type': record.get('product_type', 'crude_oil'),
                    'production_method': record.get('production_method'),
                    'facility_type': record.get('facility_type'),
                    
                    # Provenance fields
                    'source_name': provenance.get('source_name'),
                    'source_url': provenance.get('source_url'),
                    'fetch_timestamp': provenance.get('fetch_timestamp'),
                    'run_id': provenance.get('run_id'),
                    'raw_blob_path': provenance.get('raw_blob_path'),
                    'license_terms': provenance.get('license_terms'),
                    'original_units': record.get('unit'),
                    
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
                    logger.warning(f"Invalid production record skipped: {record}")
            
            except Exception as e:
                logger.error(f"Error mapping production record: {e}")
                continue
        
        logger.info(f"Mapped {len(mapped_records)} production records")
        return mapped_records
    
    def _convert_to_bbl(self, volume: float, unit: str) -> float:
        """Convert volume to barrels."""
        if not volume or not unit:
            return volume or 0.0
        
        unit_lower = unit.lower().strip()
        
        # If already in barrels, return as is
        if unit_lower in ['bbl', 'barrel', 'barrels']:
            return volume
        
        # Convert from other units to barrels
        if unit_lower in ['mt', 'tonne', 'metric_ton']:
            return volume / 0.136  # metric tons to barrels
        elif unit_lower in ['ton', 'short_ton']:
            return volume / 0.136  # short tons to barrels
        elif unit_lower in ['kg', 'kilogram']:
            return volume / 136  # kg to barrels
        else:
            logger.warning(f"Unknown unit: {unit}, returning original volume")
            return volume
    
    def _validate_record(self, record: Dict[str, Any]) -> bool:
        """Validate a mapped record has required fields."""
        required_fields = ['year_month', 'volume_bbl', 'country']
        
        for field in required_fields:
            if field not in record or record[field] is None:
                logger.warning(f"Missing required field: {field}")
                return False
        
        # Validate volume is positive
        if record.get('volume_bbl', 0) <= 0:
            logger.warning(f"Invalid volume: {record.get('volume_bbl')}")
            return False
        
        return True
