"""
Companies data mapper
"""

from typing import Iterable, List, Dict, Any
from .base import BaseMapper
import logging

logger = logging.getLogger(__name__)

class CompaniesMapper(BaseMapper):
    """Mapper for companies data"""
    
    REQUIRED_FIELDS = ["legal_name", "country"]
    
    def upsert_companies(self, rows: Iterable[Dict[str, Any]]) -> int:
        """
        Upsert companies data
        
        Args:
            rows: Iterable of company records
            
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
                
                # Map to companies table schema
                company_record = {
                    "identifier": cleaned_row.get("identifier"),
                    "opencorporates_id": cleaned_row.get("opencorporates_id"),
                    "lei": cleaned_row.get("lei"),
                    "legal_name": cleaned_row.get("legal_name"),
                    "country": cleaned_row.get("country"),
                    "sector": cleaned_row.get("sector", "Oil & Gas"),
                    "registration_number": cleaned_row.get("registration_number"),
                    "registration_jurisdiction": cleaned_row.get("registration_jurisdiction"),
                    "addresses": cleaned_row.get("addresses", []),
                    "sanctions_flags": cleaned_row.get("sanctions_flags", []),
                    "ownership_structure": cleaned_row.get("ownership_structure"),
                    "estimated_revenue": cleaned_row.get("estimated_revenue"),
                    "reported_tax": cleaned_row.get("reported_tax"),
                    "expected_tax": cleaned_row.get("expected_tax"),
                    "tax_gap": cleaned_row.get("tax_gap"),
                    "discrepancy_score": cleaned_row.get("discrepancy_score"),
                    "risk_level": cleaned_row.get("risk_level"),
                    "confidence_score": cleaned_row.get("confidence_score", 1.0),
                    "source_name": cleaned_row.get("source_name"),
                    "source_url": cleaned_row.get("source_url"),
                    "ingestion_run_id": cleaned_row.get("ingestion_run_id"),
                    "fetched_at": cleaned_row.get("fetched_at"),
                    "original_currency": cleaned_row.get("original_currency"),
                    "original_unit": cleaned_row.get("original_unit")
                }
                
                # Add provenance if not already present
                if "source_name" not in company_record:
                    company_record.update({
                        "source_name": "Unknown",
                        "source_url": "",
                        "ingestion_run_id": "",
                        "fetched_at": None
                    })
                
                # Upsert to database (placeholder - would use actual DB operations)
                logger.info(f"Upserting company: {company_record['legal_name']}")
                processed_count += 1
                
            except Exception as e:
                logger.error(f"Error processing company row: {e}")
                continue
        
        logger.info(f"Processed {processed_count} company records")
        return processed_count
    
    def upsert_many(self, table: str, rows: Iterable[Dict[str, Any]], 
                   conflict_cols: List[str]) -> int:
        """Base implementation for upsert_many"""
        if table == "companies":
            return self.upsert_companies(rows)
        else:
            logger.error(f"Unknown table for CompaniesMapper: {table}")
            return 0



