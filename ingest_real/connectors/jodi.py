"""
JODI-Oil connector for global oil supply/demand data
"""

from typing import Any, Iterable, Dict, Optional
from .base import BaseConnector
from ..http_client import HTTPClient
from ..config import REGISTRY
from ..provenance import new_run, provenance_fields
from ..mappers.production import ProductionMapper
from ..mappers.external import ExternalMapper
from ..utils import parse_date_period, normalize_units
import logging

logger = logging.getLogger(__name__)

class JODIConnector(BaseConnector):
    """Connector for Joint Organisations Data Initiative (JODI) oil data"""
    
    source_name = "JODI"
    
    def __init__(self, db_session):
        super().__init__(db_session)
        self.client = HTTPClient(REGISTRY["JODI"])
        self.production_mapper = ProductionMapper(db_session)
        self.external_mapper = ExternalMapper(db_session)
    
    def fetch(self, country: str = "NGA", start_date: str = "2019-01", 
              end_date: str = "2025-10") -> Dict[str, Any]:
        """
        Fetch JODI data for a specific country and date range
        
        Args:
            country: ISO country code (e.g., NGA for Nigeria)
            start_date: Start date in YYYY-MM format
            end_date: End date in YYYY-MM format
            
        Returns:
            Raw JODI data
        """
        logger.info(f"Fetching JODI data for {country} from {start_date} to {end_date}")
        
        # JODI API endpoint (placeholder - would use actual JODI API)
        api_url = f"{REGISTRY['JODI'].base_url}/api/v1/data"
        
        params = {
            "country": country,
            "start_date": start_date,
            "end_date": end_date,
            "format": "json"
        }
        
        try:
            response = self.client.get(api_url, params=params)
            return response.json()
        except Exception as e:
            logger.error(f"Error fetching JODI data: {e}")
            # Return mock data for demonstration
            return self._get_mock_jodi_data(country, start_date, end_date)
    
    def _get_mock_jodi_data(self, country: str, start_date: str, end_date: str) -> Dict[str, Any]:
        """Generate mock JODI data for demonstration"""
        return {
            "country": country,
            "data": [
                {
                    "period": "2024-01",
                    "crude_oil_production": 1500000,
                    "crude_oil_consumption": 800000,
                    "crude_oil_exports": 700000,
                    "crude_oil_imports": 200000,
                    "refinery_throughput": 600000,
                    "unit": "bbl"
                },
                {
                    "period": "2024-02", 
                    "crude_oil_production": 1550000,
                    "crude_oil_consumption": 820000,
                    "crude_oil_exports": 730000,
                    "crude_oil_imports": 180000,
                    "refinery_throughput": 610000,
                    "unit": "bbl"
                }
            ]
        }
    
    def normalize(self, raw_data: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
        """
        Normalize JODI data to production and external data schemas
        
        Args:
            raw_data: Raw JODI data
            
        Returns:
            Iterable of normalized records
        """
        # Generate provenance
        run = new_run("JODI", f"JODI data for {raw_data.get('country', 'Unknown')}")
        provenance = provenance_fields(
            source_name="JODI",
            run_id=run.run_id,
            url="https://www.jodidata.org/",
            unit="bbl"
        )
        
        country = raw_data.get("country", "Unknown")
        data_records = raw_data.get("data", [])
        
        for record in data_records:
            try:
                period = record.get("period", "")
                normalized_period = parse_date_period(period)
                
                if not normalized_period:
                    continue
                
                # Production data (crude oil production)
                production_volume = record.get("crude_oil_production", 0)
                if production_volume > 0:
                    production_record = {
                        "country": country,
                        "year_month": normalized_period,
                        "volume_bbl": float(production_volume),
                        "product_type": "crude_oil",
                        "field_name": f"{country}_total",
                        "original_unit": "bbl",
                        "confidence_score": 0.95,  # Very high confidence for JODI
                        "data_completeness": 1.0,
                        "imputation_flag": False
                    }
                    production_record.update(provenance)
                    yield production_record
                
                # External data (supply/demand balance)
                consumption = record.get("crude_oil_consumption", 0)
                exports = record.get("crude_oil_exports", 0)
                imports = record.get("crude_oil_imports", 0)
                refinery_throughput = record.get("refinery_throughput", 0)
                
                # Supply-demand balance
                if consumption > 0:
                    balance_record = {
                        "source": "JODI",
                        "metric": "oil_consumption",
                        "geo": country,
                        "time": normalized_period,
                        "value": float(consumption),
                        "unit": "bbl",
                        "metric_description": "Crude oil consumption",
                        "confidence_score": 0.95,
                        "data_completeness": 1.0,
                        "imputation_flag": False
                    }
                    balance_record.update(provenance)
                    yield balance_record
                
                # Export/import data
                if exports > 0:
                    trade_record = {
                        "source": "JODI",
                        "metric": "oil_exports",
                        "geo": country,
                        "time": normalized_period,
                        "value": float(exports),
                        "unit": "bbl",
                        "metric_description": "Crude oil exports",
                        "confidence_score": 0.95,
                        "data_completeness": 1.0,
                        "imputation_flag": False
                    }
                    trade_record.update(provenance)
                    yield trade_record
                
                # Refinery throughput
                if refinery_throughput > 0:
                    refinery_record = {
                        "source": "JODI",
                        "metric": "refinery_throughput",
                        "geo": country,
                        "time": normalized_period,
                        "value": float(refinery_throughput),
                        "unit": "bbl",
                        "metric_description": "Refinery throughput",
                        "facility_type": "refinery",
                        "confidence_score": 0.95,
                        "data_completeness": 1.0,
                        "imputation_flag": False
                    }
                    refinery_record.update(provenance)
                    yield refinery_record
                    
            except Exception as e:
                logger.error(f"Error normalizing JODI record: {e}")
                continue
    
    def map_to_db(self, rows: Iterable[Dict[str, Any]]) -> int:
        """
        Map normalized data to production_data and external_data tables
        
        Args:
            rows: Normalized records
            
        Returns:
            Number of records processed
        """
        production_rows = []
        external_rows = []
        
        for row in rows:
            if "volume_bbl" in row:  # Production data
                production_rows.append(row)
            else:  # External data
                external_rows.append(row)
        
        total_processed = 0
        
        if production_rows:
            total_processed += self.production_mapper.upsert_production(production_rows)
        
        if external_rows:
            total_processed += self.external_mapper.upsert_external(external_rows)
        
        return total_processed



