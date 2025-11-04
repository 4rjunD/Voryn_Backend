"""
Production data mapper
"""

from typing import Iterable, List, Dict, Any
from .base import BaseMapper
import logging

logger = logging.getLogger(__name__)

class ProductionMapper(BaseMapper):
    """Mapper for production data"""
    
    REQUIRED_FIELDS = ["year_month", "volume_bbl"]
    
    def upsert_production(self, rows: Iterable[Dict[str, Any]]) -> int:
        """
        Upsert production data
        
        Args:
            rows: Iterable of production records
            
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
                
                # Map to production_data table schema
                production_record = {
                    "company_id": cleaned_row.get("company_id"),
                    "country": cleaned_row.get("country"),
                    "field_name": cleaned_row.get("field_name"),
                    "product_type": cleaned_row.get("product_type", "crude_oil"),
                    "year_month": cleaned_row.get("year_month"),
                    "volume_bbl": float(cleaned_row.get("volume_bbl", 0)),
                    "original_unit": cleaned_row.get("original_unit", "bbl"),
                    "source_name": cleaned_row.get("source_name"),
                    "source_url": cleaned_row.get("source_url"),
                    "ingestion_run_id": cleaned_row.get("ingestion_run_id"),
                    "fetched_at": cleaned_row.get("fetched_at"),
                    "confidence_score": cleaned_row.get("confidence_score", 1.0),
                    "data_completeness": cleaned_row.get("data_completeness", 1.0),
                    "imputation_flag": cleaned_row.get("imputation_flag", False)
                }
                
                # Add provenance if not already present
                if "source_name" not in production_record:
                    production_record.update({
                        "source_name": "Unknown",
                        "source_url": "",
                        "ingestion_run_id": "",
                        "fetched_at": None
                    })
                
                # Upsert to database (placeholder - would use actual DB operations)
                logger.info(f"Upserting production record: {production_record['year_month']} {production_record['country']}")
                processed_count += 1
                
            except Exception as e:
                logger.error(f"Error processing production row: {e}")
                continue
        
        logger.info(f"Processed {processed_count} production records")
        return processed_count
    
    def upsert_many(self, table: str, rows: Iterable[Dict[str, Any]], 
                   conflict_cols: List[str]) -> int:
        """Base implementation for upsert_many"""
        if table == "production_data":
            return self.upsert_production(rows)
        else:
            logger.error(f"Unknown table for ProductionMapper: {table}")
            return 0



