"""
OPEC (ASB/MOMR) connector for oil production data
"""

from typing import Any, Iterable, Dict, Optional
from .base import BaseConnector
from ..http_client import HTTPClient
from ..config import REGISTRY
from ..provenance import new_run, provenance_fields
from ..mappers.production import ProductionMapper
from ..utils import load_table_from_pdf_or_excel, save_raw_blob
import logging

logger = logging.getLogger(__name__)

class OPECConnector(BaseConnector):
    """Connector for OPEC Monthly Oil Market Report (MOMR) and Annual Statistical Bulletin (ASB)"""
    
    source_name = "OPEC"
    
    def __init__(self, db_session):
        super().__init__(db_session)
        self.client = HTTPClient(REGISTRY["OPEC"])
        self.mapper = ProductionMapper(db_session)
    
    def fetch(self, report_url: str = None, report_type: str = "MOMR") -> bytes:
        """
        Fetch OPEC report data
        
        Args:
            report_url: URL to OPEC report (PDF/Excel)
            report_type: Type of report (MOMR, ASB)
            
        Returns:
            Raw report data as bytes
        """
        if not report_url:
            # Default URLs for OPEC reports
            if report_type == "MOMR":
                report_url = "https://www.opec.org/opec_web/static_files_project/media/downloads/publications/MOMR_October_2024.pdf"
            else:  # ASB
                report_url = "https://www.opec.org/opec_web/static_files_project/media/downloads/publications/ASB2024.pdf"
        
        logger.info(f"Fetching OPEC {report_type} report from {report_url}")
        response = self.client.get(report_url)
        return response.content
    
    def normalize(self, raw_blob: bytes) -> Iterable[Dict[str, Any]]:
        """
        Normalize OPEC report data
        
        Args:
            raw_blob: Raw report data
            
        Returns:
            Iterable of normalized production records
        """
        # Save raw blob for provenance
        raw_file_path = save_raw_blob(raw_blob, "OPEC", "report.pdf")
        
        # Parse the report (placeholder - would implement PDF/Excel parsing)
        try:
            # Try to parse as Excel first
            table_data = load_table_from_pdf_or_excel(raw_blob, file_extension=".xlsx")
            
            if not table_data:
                # Fallback to PDF parsing (placeholder)
                logger.warning("Excel parsing failed, attempting PDF parsing")
                table_data = self._parse_pdf_report(raw_blob)
            
            # Generate provenance
            run = new_run("OPEC", f"OPEC report ingestion")
            provenance = provenance_fields(
                source_name="OPEC",
                run_id=run.run_id,
                url="https://www.opec.org/",
                unit="bbl"
            )
            
            # Process each row
            for row in table_data:
                try:
                    # Map OPEC data to production schema
                    normalized_record = {
                        "country": row.get("Country", ""),
                        "year_month": row.get("Period", ""),
                        "volume_bbl": float(row.get("Production_bbl", 0)),
                        "product_type": "crude_oil",
                        "field_name": row.get("Field", ""),
                        "original_unit": "bbl",
                        "confidence_score": 0.9,  # High confidence for official OPEC data
                        "data_completeness": 1.0,
                        "imputation_flag": False,
                        "raw_file_path": raw_file_path
                    }
                    
                    # Add provenance
                    normalized_record.update(provenance)
                    
                    yield normalized_record
                    
                except Exception as e:
                    logger.error(f"Error normalizing OPEC row: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error parsing OPEC report: {e}")
            return []
    
    def _parse_pdf_report(self, raw_blob: bytes) -> list:
        """
        Parse PDF report (placeholder implementation)
        
        Args:
            raw_blob: Raw PDF data
            
        Returns:
            List of parsed table rows
        """
        # Placeholder - would implement PDF parsing with tabula-py or camelot
        logger.warning("PDF parsing not implemented - returning empty data")
        return []
    
    def map_to_db(self, rows: Iterable[Dict[str, Any]]) -> int:
        """
        Map normalized data to production_data table
        
        Args:
            rows: Normalized production records
            
        Returns:
            Number of records processed
        """
        return self.mapper.upsert_production(rows)



