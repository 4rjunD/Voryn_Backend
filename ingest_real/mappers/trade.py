"""
Trade data mapper
"""

from typing import Iterable, List, Dict, Any
from .base import BaseMapper
import logging

logger = logging.getLogger(__name__)

class TradeMapper(BaseMapper):
    """Mapper for trade data"""
    
    REQUIRED_FIELDS = ["year_month", "hs_code", "trade_value_usd"]
    
    def upsert_trade(self, rows: Iterable[Dict[str, Any]]) -> int:
        """
        Upsert trade data
        
        Args:
            rows: Iterable of trade records
            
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
                
                # Map to trade_data table schema
                trade_record = {
                    "company_id": cleaned_row.get("company_id"),
                    "reporter_country": cleaned_row.get("reporter_country"),
                    "partner_country": cleaned_row.get("partner_country"),
                    "hs_code": cleaned_row.get("hs_code"),
                    "trade_flow": cleaned_row.get("trade_flow", "export"),  # import/export
                    "year_month": cleaned_row.get("year_month"),
                    "trade_value_usd": float(cleaned_row.get("trade_value_usd", 0)),
                    "weight_kg": cleaned_row.get("weight_kg"),
                    "quantity": cleaned_row.get("quantity"),
                    "quantity_unit": cleaned_row.get("quantity_unit"),
                    "original_currency": cleaned_row.get("original_currency", "USD"),
                    "source_name": cleaned_row.get("source_name"),
                    "source_url": cleaned_row.get("source_url"),
                    "ingestion_run_id": cleaned_row.get("ingestion_run_id"),
                    "fetched_at": cleaned_row.get("fetched_at"),
                    "confidence_score": cleaned_row.get("confidence_score", 1.0),
                    "data_completeness": cleaned_row.get("data_completeness", 1.0),
                    "imputation_flag": cleaned_row.get("imputation_flag", False)
                }
                
                # Add provenance if not already present
                if "source_name" not in trade_record:
                    trade_record.update({
                        "source_name": "Unknown",
                        "source_url": "",
                        "ingestion_run_id": "",
                        "fetched_at": None
                    })
                
                # Upsert to database (placeholder - would use actual DB operations)
                logger.info(f"Upserting trade record: {trade_record['year_month']} {trade_record['hs_code']}")
                processed_count += 1
                
            except Exception as e:
                logger.error(f"Error processing trade row: {e}")
                continue
        
        logger.info(f"Processed {processed_count} trade records")
        return processed_count
    
    def upsert_many(self, table: str, rows: Iterable[Dict[str, Any]], 
                   conflict_cols: List[str]) -> int:
        """Base implementation for upsert_many"""
        if table == "trade_data":
            return self.upsert_trade(rows)
        else:
            logger.error(f"Unknown table for TradeMapper: {table}")
            return 0



