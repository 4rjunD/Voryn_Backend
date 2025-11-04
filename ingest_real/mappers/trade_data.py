"""
Mapper for trade data to Voryn database schema.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class TradeDataMapper:
    """Maps trade data from various sources to Voryn trade_data table."""
    
    def __init__(self):
        self.hs_code_descriptions = {
            '270900': 'Crude petroleum oils',
            '271000': 'Petroleum oils, not crude',
            '271112': 'Propane',
            '271113': 'Butane',
            '271311': 'Petroleum coke',
            '271320': 'Petroleum bitumen',
            '271390': 'Other petroleum products'
        }
    
    def map_comtrade_data(self, comtrade_records: List[Dict[str, Any]], 
                         provenance: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Map UN Comtrade data to Voryn trade_data schema.
        
        Args:
            comtrade_records: List of normalized Comtrade records
            provenance: Provenance information
        
        Returns:
            List of records mapped to Voryn trade_data schema
        """
        mapped_records = []
        
        for record in comtrade_records:
            try:
                mapped_record = {
                    # Core trade data fields
                    'year_month': record.get('year_month'),
                    'hs_code': record.get('hs_code'),
                    'trade_flow': record.get('trade_flow'),
                    'reporter_country': record.get('reporter_country'),
                    'partner_country': record.get('partner_country'),
                    'trade_value_usd': record.get('trade_value_usd'),
                    'quantity_kg': record.get('quantity_kg'),
                    'netweight_kg': record.get('netweight_kg'),
                    
                    # Company resolution (if available)
                    'company_id': self._resolve_company_id(record),
                    
                    # Provenance fields
                    'source_name': provenance.get('source_name'),
                    'source_url': provenance.get('source_url'),
                    'fetch_timestamp': provenance.get('fetch_timestamp'),
                    'run_id': provenance.get('run_id'),
                    'raw_blob_path': provenance.get('raw_blob_path'),
                    'license_terms': provenance.get('license_terms'),
                    'original_currency': record.get('original_currency'),
                    'original_units': record.get('original_units'),
                    
                    # Quality indicators
                    'confidence_score': record.get('confidence_score', 0.9),
                    'data_completeness': record.get('data_completeness', 1.0),
                    'imputation_flag': record.get('imputation_flag', False),
                    
                    # Metadata
                    'created_at': datetime.utcnow().isoformat(),
                    'updated_at': datetime.utcnow().isoformat()
                }
                
                # Add HS code description
                hs_code = record.get('hs_code')
                if hs_code in self.hs_code_descriptions:
                    mapped_record['hs_code_description'] = self.hs_code_descriptions[hs_code]
                
                # Validate required fields
                if self._validate_record(mapped_record):
                    mapped_records.append(mapped_record)
                else:
                    logger.warning(f"Invalid record skipped: {record}")
            
            except Exception as e:
                logger.error(f"Error mapping Comtrade record: {e}")
                continue
        
        logger.info(f"Mapped {len(mapped_records)} trade data records")
        return mapped_records
    
    def map_aggregated_data(self, aggregated_records: List[Dict[str, Any]], 
                           provenance: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Map aggregated trade data to Voryn trade_data schema.
        
        Args:
            aggregated_records: List of aggregated trade records
            provenance: Provenance information
        
        Returns:
            List of records mapped to Voryn trade_data schema
        """
        mapped_records = []
        
        for record in aggregated_records:
            try:
                mapped_record = {
                    # Core trade data fields
                    'year_month': record.get('year_month'),
                    'hs_code': record.get('hs_code'),
                    'trade_flow': record.get('trade_flow'),
                    'reporter_country': record.get('reporter_country'),
                    'partner_country': record.get('partner_country'),
                    'trade_value_usd': record.get('trade_value_usd'),
                    'quantity_kg': record.get('quantity_kg'),
                    'netweight_kg': record.get('netweight_kg'),
                    
                    # Company resolution (aggregated data has no specific company)
                    'company_id': None,
                    
                    # Provenance fields
                    'source_name': provenance.get('source_name'),
                    'source_url': provenance.get('source_url'),
                    'fetch_timestamp': provenance.get('fetch_timestamp'),
                    'run_id': provenance.get('run_id'),
                    'raw_blob_path': provenance.get('raw_blob_path'),
                    'license_terms': provenance.get('license_terms'),
                    'original_currency': record.get('original_currency'),
                    'original_units': record.get('original_units'),
                    
                    # Quality indicators (lower confidence for aggregated data)
                    'confidence_score': record.get('confidence_score', 0.7),
                    'data_completeness': record.get('data_completeness', 0.8),
                    'imputation_flag': record.get('imputation_flag', False),
                    
                    # Metadata
                    'created_at': datetime.utcnow().isoformat(),
                    'updated_at': datetime.utcnow().isoformat()
                }
                
                # Add HS code description
                hs_code = record.get('hs_code')
                if hs_code in self.hs_code_descriptions:
                    mapped_record['hs_code_description'] = self.hs_code_descriptions[hs_code]
                
                # Validate required fields
                if self._validate_record(mapped_record):
                    mapped_records.append(mapped_record)
                else:
                    logger.warning(f"Invalid aggregated record skipped: {record}")
            
            except Exception as e:
                logger.error(f"Error mapping aggregated record: {e}")
                continue
        
        logger.info(f"Mapped {len(mapped_records)} aggregated trade data records")
        return mapped_records
    
    def _resolve_company_id(self, record: Dict[str, Any]) -> Optional[str]:
        """
        Resolve company ID from trade record.
        
        This is a placeholder for company resolution logic.
        In practice, this would use entity resolution to match
        company names to Voryn company database.
        """
        # TODO: Implement company resolution logic
        # For now, return None (aggregated data)
        return None
    
    def _validate_record(self, record: Dict[str, Any]) -> bool:
        """
        Validate a mapped record has required fields.
        
        Args:
            record: Mapped record to validate
        
        Returns:
            True if record is valid, False otherwise
        """
        required_fields = [
            'year_month', 'hs_code', 'trade_flow', 'reporter_country',
            'trade_value_usd', 'source_name', 'run_id'
        ]
        
        for field in required_fields:
            if field not in record or record[field] is None:
                logger.warning(f"Missing required field: {field}")
                return False
        
        # Validate data types
        try:
            float(record['trade_value_usd'])
        except (ValueError, TypeError):
            logger.warning(f"Invalid trade_value_usd: {record['trade_value_usd']}")
            return False
        
        return True
    
    def create_summary_statistics(self, mapped_records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Create summary statistics for mapped records.
        
        Args:
            mapped_records: List of mapped trade data records
        
        Returns:
            Summary statistics dictionary
        """
        if not mapped_records:
            return {}
        
        # Calculate statistics
        total_value = sum(record.get('trade_value_usd', 0) for record in mapped_records)
        total_quantity = sum(record.get('quantity_kg', 0) for record in mapped_records)
        
        # Count by trade flow
        import_count = sum(1 for record in mapped_records if record.get('trade_flow') == 'import')
        export_count = sum(1 for record in mapped_records if record.get('trade_flow') == 'export')
        
        # Count by HS code
        hs_code_counts = {}
        for record in mapped_records:
            hs_code = record.get('hs_code')
            if hs_code:
                hs_code_counts[hs_code] = hs_code_counts.get(hs_code, 0) + 1
        
        # Count by country
        country_counts = {}
        for record in mapped_records:
            reporter = record.get('reporter_country')
            if reporter:
                country_counts[reporter] = country_counts.get(reporter, 0) + 1
        
        return {
            'total_records': len(mapped_records),
            'total_value_usd': total_value,
            'total_quantity_kg': total_quantity,
            'import_records': import_count,
            'export_records': export_count,
            'hs_code_distribution': hs_code_counts,
            'country_distribution': country_counts,
            'date_range': {
                'start': min(record.get('year_month', '') for record in mapped_records),
                'end': max(record.get('year_month', '') for record in mapped_records)
            }
        }
