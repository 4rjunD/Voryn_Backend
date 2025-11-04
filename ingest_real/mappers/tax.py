"""
Tax data mapper
"""

from typing import Iterable, List, Dict, Any
from .base import BaseMapper
import logging

logger = logging.getLogger(__name__)

class TaxMapper(BaseMapper):
    """Mapper for tax data"""
    
    REQUIRED_FIELDS = ["fiscal_year", "reported_tax_usd", "company_id"]
    
    def upsert_tax(self, rows: Iterable[Dict[str, Any]]) -> int:
        """
        Upsert tax data
        
        Args:
            rows: Iterable of tax records
            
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
                
                # Map to tax_data table schema
                tax_record = {
                    "company_id": cleaned_row.get("company_id"),
                    "country": cleaned_row.get("country"),
                    "fiscal_year": cleaned_row.get("fiscal_year"),
                    "fiscal_period": cleaned_row.get("fiscal_period", "annual"),
                    "payment_type": cleaned_row.get("payment_type", "corporate_tax"),
                    "reported_tax_usd": float(cleaned_row.get("reported_tax_usd", 0)),
                    "original_currency": cleaned_row.get("original_currency", "USD"),
                    "tax_rate": cleaned_row.get("tax_rate"),
                    "filing_date": cleaned_row.get("filing_date"),
                    "payment_status": cleaned_row.get("payment_status", "paid"),
                    "payment_stream": cleaned_row.get("payment_stream"),
                    "government_entity": cleaned_row.get("government_entity"),
                    "source_name": cleaned_row.get("source_name"),
                    "source_url": cleaned_row.get("source_url"),
                    "ingestion_run_id": cleaned_row.get("ingestion_run_id"),
                    "fetched_at": cleaned_row.get("fetched_at"),
                    "confidence_score": cleaned_row.get("confidence_score", 1.0),
                    "data_completeness": cleaned_row.get("data_completeness", 1.0),
                    "imputation_flag": cleaned_row.get("imputation_flag", False)
                }
                
                # Add provenance if not already present
                if "source_name" not in tax_record:
                    tax_record.update({
                        "source_name": "Unknown",
                        "source_url": "",
                        "ingestion_run_id": "",
                        "fetched_at": None
                    })
                
                # Upsert to database (placeholder - would use actual DB operations)
                logger.info(f"Upserting tax record: {tax_record['fiscal_year']} {tax_record['company_id']}")
                processed_count += 1
                
            except Exception as e:
                logger.error(f"Error processing tax row: {e}")
                continue
        
        logger.info(f"Processed {processed_count} tax records")
        return processed_count
    
    def upsert_many(self, table: str, rows: Iterable[Dict[str, Any]], 
                   conflict_cols: List[str]) -> int:
        """Base implementation for upsert_many"""
        if table == "tax_data":
            return self.upsert_tax(rows)
        else:
            logger.error(f"Unknown table for TaxMapper: {table}")
            return 0



