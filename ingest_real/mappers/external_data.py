"""
Mapper for external data to Voryn database schema.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class ExternalDataMapper:
    """Maps external data from various sources to Voryn external_data table."""
    
    def __init__(self):
        self.metric_types = {
            'night_lights': 'Night Lights Index',
            'web_traffic': 'Web Traffic Volume',
            'mobility': 'Mobility Data',
            'electricity': 'Electricity Consumption',
            'satellite': 'Satellite Imagery',
            'social_media': 'Social Media Activity'
        }
    
    def map_external_data(self, external_records: List[Dict[str, Any]], 
                         provenance: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Map external data to Voryn external_data schema.
        
        Args:
            external_records: List of external data records
            provenance: Provenance information
        
        Returns:
            List of records mapped to Voryn external_data schema
        """
        mapped_records = []
        
        for record in external_records:
            try:
                mapped_record = {
                    # Core external data fields
                    'source': record.get('source', provenance.get('source_name')),
                    'metric': record.get('metric', record.get('metric_type')),
                    'geo': self._format_geo_data(record.get('geo', record.get('location'))),
                    'time': record.get('time', record.get('timestamp')),
                    'value': record.get('value'),
                    'unit': record.get('unit'),
                    
                    # Additional fields
                    'metric_description': self._get_metric_description(record.get('metric')),
                    'geo_type': record.get('geo_type', 'point'),
                    'aggregation_level': record.get('aggregation_level', 'company'),
                    
                    # Provenance fields
                    'source_name': provenance.get('source_name'),
                    'source_url': provenance.get('source_url'),
                    'fetch_timestamp': provenance.get('fetch_timestamp'),
                    'run_id': provenance.get('run_id'),
                    'raw_blob_path': provenance.get('raw_blob_path'),
                    'license_terms': provenance.get('license_terms'),
                    
                    # Quality indicators
                    'confidence_score': record.get('confidence_score', 0.8),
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
                    logger.warning(f"Invalid external data record skipped: {record}")
            
            except Exception as e:
                logger.error(f"Error mapping external data record: {e}")
                continue
        
        logger.info(f"Mapped {len(mapped_records)} external data records")
        return mapped_records
    
    def _format_geo_data(self, geo_data: Any) -> Dict[str, Any]:
        """Format geographic data for storage."""
        if not geo_data:
            return {}
        
        if isinstance(geo_data, dict):
            return geo_data
        elif isinstance(geo_data, list) and len(geo_data) == 2:
            # Assume [lat, lng] format
            return {
                'latitude': geo_data[0],
                'longitude': geo_data[1],
                'type': 'point'
            }
        else:
            return {'raw': str(geo_data)}
    
    def _get_metric_description(self, metric: str) -> str:
        """Get description for metric type."""
        if not metric:
            return 'Unknown Metric'
        
        metric_lower = metric.lower().strip()
        return self.metric_types.get(metric_lower, metric.title())
    
    def _validate_record(self, record: Dict[str, Any]) -> bool:
        """Validate a mapped record has required fields."""
        required_fields = ['source', 'metric', 'value']
        
        for field in required_fields:
            if field not in record or record[field] is None:
                logger.warning(f"Missing required field: {field}")
                return False
        
        # Validate value is numeric
        try:
            float(record['value'])
        except (ValueError, TypeError):
            logger.warning(f"Invalid value: {record['value']}")
            return False
        
        return True
