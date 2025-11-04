"""
External data mapper
"""

from typing import Iterable, List, Dict, Any
from .base import BaseMapper
import logging

logger = logging.getLogger(__name__)

class ExternalMapper(BaseMapper):
    """Mapper for external data"""
    
    REQUIRED_FIELDS = ["source", "metric", "time", "value"]
    
    def upsert_external(self, rows: Iterable[Dict[str, Any]]) -> int:
        """
        Upsert external data
        
        Args:
            rows: Iterable of external data records
            
        Returns:
            Number of rows processed
        """
        processed_count = 0
        
        for row in rows:
            try:
                # Validate required fields
                if not self.validate_row(row, self.REQUIRED_FIELDS):
                    continue
                
                # Clean the row
                cleaned_row = self.clean_row(row)
                
                # Map to external_data table schema
                external_record = {
                    "company_id": cleaned_row.get("company_id"),
                    "source": cleaned_row.get("source"),
                    "metric": cleaned_row.get("metric"),
                    "geo": cleaned_row.get("geo"),  # ISO country code or lat/lon
                    "time": cleaned_row.get("time"),  # YYYY-MM format
                    "value": float(cleaned_row.get("value", 0)),
                    "unit": cleaned_row.get("unit"),
                    "metric_description": cleaned_row.get("metric_description"),
                    "facility_name": cleaned_row.get("facility_name"),
                    "facility_type": cleaned_row.get("facility_type"),
                    "emissions_type": cleaned_row.get("emissions_type"),
                    "port_name": cleaned_row.get("port_name"),
                    "vessel_count": cleaned_row.get("vessel_count"),
                    "night_lights_index": cleaned_row.get("night_lights_index"),
                    "source_name": cleaned_row.get("source_name"),
                    "source_url": cleaned_row.get("source_url"),
                    "ingestion_run_id": cleaned_row.get("ingestion_run_id"),
                    "fetched_at": cleaned_row.get("fetched_at"),
                    "confidence_score": cleaned_row.get("confidence_score", 1.0),
                    "data_completeness": cleaned_row.get("data_completeness", 1.0),
                    "imputation_flag": cleaned_row.get("imputation_flag", False)
                }
                
                # Add provenance if not already present
                if "source_name" not in external_record:
                    external_record.update({
                        "source_name": "Unknown",
                        "source_url": "",
                        "ingestion_run_id": "",
                        "fetched_at": None
                    })
                
                # Upsert to database (placeholder - would use actual DB operations)
                logger.info(f"Upserting external record: {external_record['metric']} {external_record['time']}")
                processed_count += 1
                
            except Exception as e:
                logger.error(f"Error processing external data row: {e}")
                continue
        
        logger.info(f"Processed {processed_count} external data records")
        return processed_count
    
    def upsert_many(self, table: str, rows: Iterable[Dict[str, Any]], 
                   conflict_cols: List[str]) -> int:
        """Base implementation for upsert_many"""
        if table == "external_data":
            return self.upsert_external(rows)
        else:
            logger.error(f"Unknown table for ExternalMapper: {table}")
            return 0



