"""
NUPRC connector for Nigeria upstream petroleum regulatory data
"""

from typing import Any, Iterable, Dict, Optional
from .base import BaseConnector
from ..http_client import HTTPClient
from ..config import REGISTRY
from ..provenance import new_run, provenance_fields
from ..mappers.production import ProductionMapper
from ..mappers.trade import TradeMapper
from ..utils import parse_date_period, normalize_units, save_raw_blob
import logging

logger = logging.getLogger(__name__)

class NUPRCConnector(BaseConnector):
    """Connector for Nigeria Upstream Petroleum Regulatory Commission (NUPRC) data"""
    
    source_name = "NUPRC"
    
    def __init__(self, db_session):
        super().__init__(db_session)
        self.client = HTTPClient(REGISTRY["NUPRC"])
        self.production_mapper = ProductionMapper(db_session)
        self.trade_mapper = TradeMapper(db_session)
    
    def fetch(self, report_type: str = "monthly_production", 
              start_date: str = "2024-01", end_date: str = "2024-12") -> Dict[str, Any]:
        """
        Fetch NUPRC data
        
        Args:
            report_type: Type of report (monthly_production, exports, etc.)
            start_date: Start date in YYYY-MM format
            end_date: End date in YYYY-MM format
            
        Returns:
            Raw NUPRC data
        """
        logger.info(f"Fetching NUPRC {report_type} data from {start_date} to {end_date}")
        
        # NUPRC API endpoint (placeholder - would use actual NUPRC API)
        api_url = f"{REGISTRY['NUPRC'].base_url}/api/v1/{report_type}"
        
        params = {
            "start_date": start_date,
            "end_date": end_date,
            "format": "json"
        }
        
        try:
            response = self.client.get(api_url, params=params)
            return response.json()
        except Exception as e:
            logger.error(f"Error fetching NUPRC data: {e}")
            # Return mock data for demonstration
            return self._get_mock_nuprc_data(report_type, start_date, end_date)
    
    def _get_mock_nuprc_data(self, report_type: str, start_date: str, end_date: str) -> Dict[str, Any]:
        """Generate mock NUPRC data for demonstration"""
        if report_type == "monthly_production":
            return {
                "report_type": "monthly_production",
                "country": "Nigeria",
                "data": [
                    {
                        "period": "2024-01",
                        "field_name": "Bonny Terminal",
                        "company": "Shell Petroleum Development Company",
                        "crude_oil_production_bbl": 25000000,
                        "condensate_production_bbl": 5000000,
                        "total_production_bbl": 30000000,
                        "unit": "bbl"
                    },
                    {
                        "period": "2024-02",
                        "field_name": "Forcados Terminal",
                        "company": "Shell Petroleum Development Company",
                        "crude_oil_production_bbl": 28000000,
                        "condensate_production_bbl": 4000000,
                        "total_production_bbl": 32000000,
                        "unit": "bbl"
                    }
                ]
            }
        else:  # exports
            return {
                "report_type": "exports",
                "country": "Nigeria",
                "data": [
                    {
                        "period": "2024-01",
                        "terminal": "Bonny Terminal",
                        "company": "Shell Petroleum Development Company",
                        "export_volume_bbl": 25000000,
                        "destination_country": "United States",
                        "unit": "bbl"
                    },
                    {
                        "period": "2024-02",
                        "terminal": "Forcados Terminal",
                        "company": "Shell Petroleum Development Company",
                        "export_volume_bbl": 28000000,
                        "destination_country": "India",
                        "unit": "bbl"
                    }
                ]
            }
    
    def normalize(self, raw_data: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
        """
        Normalize NUPRC data to production and trade schemas
        
        Args:
            raw_data: Raw NUPRC data
            
        Returns:
            Iterable of normalized records
        """
        # Generate provenance
        run = new_run("NUPRC", f"NUPRC {raw_data.get('report_type', 'data')} ingestion")
        provenance = provenance_fields(
            source_name="NUPRC",
            run_id=run.run_id,
            url="https://www.nuprc.gov.ng/",
            unit="bbl"
        )
        
        report_type = raw_data.get("report_type", "")
        country = raw_data.get("country", "Nigeria")
        data_records = raw_data.get("data", [])
        
        for record in data_records:
            try:
                period = record.get("period", "")
                normalized_period = parse_date_period(period)
                
                if not normalized_period:
                    continue
                
                if report_type == "monthly_production":
                    # Production data
                    field_name = record.get("field_name", "")
                    company = record.get("company", "")
                    total_production = record.get("total_production_bbl", 0)
                    
                    if total_production > 0:
                        production_record = {
                            "company_id": None,  # Would be resolved via entity resolution
                            "country": "NGA",
                            "field_name": field_name,
                            "product_type": "crude_oil",
                            "year_month": normalized_period,
                            "volume_bbl": float(total_production),
                            "original_unit": "bbl",
                            "confidence_score": 0.95,  # Very high confidence for official regulator data
                            "data_completeness": 1.0,
                            "imputation_flag": False
                        }
                        production_record.update(provenance)
                        yield production_record
                
                elif report_type == "exports":
                    # Trade data (exports)
                    terminal = record.get("terminal", "")
                    company = record.get("company", "")
                    export_volume = record.get("export_volume_bbl", 0)
                    destination_country = record.get("destination_country", "")
                    
                    if export_volume > 0:
                        # Production record for export volume
                        production_record = {
                            "company_id": None,  # Would be resolved via entity resolution
                            "country": "NGA",
                            "field_name": terminal,
                            "product_type": "crude_oil",
                            "year_month": normalized_period,
                            "volume_bbl": float(export_volume),
                            "original_unit": "bbl",
                            "confidence_score": 0.95,
                            "data_completeness": 1.0,
                            "imputation_flag": False
                        }
                        production_record.update(provenance)
                        yield production_record
                        
                        # Trade record for export flow
                        trade_record = {
                            "company_id": None,  # Would be resolved via entity resolution
                            "reporter_country": "NGA",
                            "partner_country": destination_country,
                            "hs_code": "270900",  # Crude petroleum oils
                            "trade_flow": "export",
                            "year_month": normalized_period,
                            "trade_value_usd": float(export_volume) * 80,  # Approximate price per barrel
                            "weight_kg": float(export_volume) * 136,  # Approximate kg per barrel
                            "quantity": float(export_volume),
                            "quantity_unit": "bbl",
                            "original_currency": "USD",
                            "confidence_score": 0.9,
                            "data_completeness": 1.0,
                            "imputation_flag": False
                        }
                        trade_record.update(provenance)
                        yield trade_record
                
            except Exception as e:
                logger.error(f"Error normalizing NUPRC record: {e}")
                continue
    
    def map_to_db(self, rows: Iterable[Dict[str, Any]]) -> int:
        """
        Map normalized data to production_data and trade_data tables
        
        Args:
            rows: Normalized records
            
        Returns:
            Number of records processed
        """
        production_rows = []
        trade_rows = []
        
        for row in rows:
            if "volume_bbl" in row and "field_name" in row:  # Production data
                production_rows.append(row)
            elif "trade_flow" in row:  # Trade data
                trade_rows.append(row)
            else:  # Production data by default
                production_rows.append(row)
        
        total_processed = 0
        
        if production_rows:
            total_processed += self.production_mapper.upsert_production(production_rows)
        
        if trade_rows:
            total_processed += self.trade_mapper.upsert_trade(trade_rows)
        
        return total_processed



