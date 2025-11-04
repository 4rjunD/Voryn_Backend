"""
AISHub connector for vessel tracking and port call data
"""

from typing import Any, Iterable, Dict, Optional
from .base import BaseConnector
from ..http_client import HTTPClient
from ..config import REGISTRY
from ..provenance import new_run, provenance_fields
from ..mappers.external import ExternalMapper
from ..utils import parse_date_period
import logging

logger = logging.getLogger(__name__)

class AISHubConnector(BaseConnector):
    """Connector for AIS Hub vessel tracking data"""
    
    source_name = "AISHUB"
    
    def __init__(self, db_session):
        super().__init__(db_session)
        self.client = HTTPClient(REGISTRY["AISHUB"])
        self.mapper = ExternalMapper(db_session)
    
    def fetch(self, port_code: str = None, vessel_type: str = "tanker", 
              start_date: str = "2024-01", end_date: str = "2024-12") -> Dict[str, Any]:
        """
        Fetch AIS Hub data
        
        Args:
            port_code: Port code to filter by
            vessel_type: Type of vessel (tanker, cargo, etc.)
            start_date: Start date in YYYY-MM format
            end_date: End date in YYYY-MM format
            
        Returns:
            Raw AIS Hub data
        """
        logger.info(f"Fetching AIS Hub data for {vessel_type} vessels")
        
        # AIS Hub API endpoint (placeholder - would use actual AIS Hub API)
        api_url = f"{REGISTRY['AISHUB'].base_url}/api/v1/vessels"
        
        params = {
            "vessel_type": vessel_type,
            "start_date": start_date,
            "end_date": end_date,
            "format": "json"
        }
        if port_code:
            params["port_code"] = port_code
        
        try:
            response = self.client.get(api_url, params=params)
            return response.json()
        except Exception as e:
            logger.error(f"Error fetching AIS Hub data: {e}")
            # Return mock data for demonstration
            return self._get_mock_aishub_data(port_code, vessel_type, start_date, end_date)
    
    def _get_mock_aishub_data(self, port_code: str, vessel_type: str, 
                            start_date: str, end_date: str) -> Dict[str, Any]:
        """Generate mock AIS Hub data for demonstration"""
        return {
            "vessel_type": vessel_type,
            "port_code": port_code,
            "data": [
                {
                    "vessel_id": "AIS001",
                    "vessel_name": "Tanker Alpha",
                    "vessel_type": "tanker",
                    "port_name": "Port of Lagos",
                    "port_code": "NGLOS",
                    "country": "Nigeria",
                    "latitude": 6.5244,
                    "longitude": 3.3792,
                    "arrival_date": "2024-01-15",
                    "departure_date": "2024-01-18",
                    "dwt": 150000,
                    "cargo_type": "crude_oil",
                    "destination_port": "Port of Rotterdam",
                    "destination_country": "Netherlands"
                },
                {
                    "vessel_id": "AIS002",
                    "vessel_name": "Tanker Beta",
                    "vessel_type": "tanker",
                    "port_name": "Port of Lagos",
                    "port_code": "NGLOS",
                    "country": "Nigeria",
                    "latitude": 6.5244,
                    "longitude": 3.3792,
                    "arrival_date": "2024-02-10",
                    "departure_date": "2024-02-13",
                    "dwt": 200000,
                    "cargo_type": "crude_oil",
                    "destination_port": "Port of Houston",
                    "destination_country": "United States"
                }
            ]
        }
    
    def normalize(self, raw_data: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
        """
        Normalize AIS Hub data to external schema
        
        Args:
            raw_data: Raw AIS Hub data
            
        Returns:
            Iterable of normalized records
        """
        # Generate provenance
        run = new_run("AISHUB", f"AIS Hub {raw_data.get('vessel_type', 'vessel')} data ingestion")
        provenance = provenance_fields(
            source_name="AISHUB",
            run_id=run.run_id,
            url="https://api.aishub.net/",
            unit="count"
        )
        
        vessel_type = raw_data.get("vessel_type", "tanker")
        port_code = raw_data.get("port_code", "")
        data_records = raw_data.get("data", [])
        
        # Group by port and month for aggregation
        port_monthly_data = {}
        
        for record in data_records:
            try:
                port_name = record.get("port_name", "")
                port_code = record.get("port_code", "")
                country = record.get("country", "")
                arrival_date = record.get("arrival_date", "")
                departure_date = record.get("departure_date", "")
                vessel_type = record.get("vessel_type", "")
                cargo_type = record.get("cargo_type", "")
                dwt = record.get("dwt", 0)
                
                if not port_name or not arrival_date:
                    continue
                
                # Parse dates to get month
                arrival_month = parse_date_period(arrival_date[:7])  # YYYY-MM format
                if not arrival_month:
                    continue
                
                # Aggregate by port and month
                key = f"{port_code}_{arrival_month}"
                if key not in port_monthly_data:
                    port_monthly_data[key] = {
                        "port_name": port_name,
                        "port_code": port_code,
                        "country": country,
                        "month": arrival_month,
                        "vessel_count": 0,
                        "total_dwt": 0,
                        "tanker_count": 0,
                        "oil_cargo_count": 0
                    }
                
                port_monthly_data[key]["vessel_count"] += 1
                port_monthly_data[key]["total_dwt"] += dwt
                
                if vessel_type == "tanker":
                    port_monthly_data[key]["tanker_count"] += 1
                
                if cargo_type == "crude_oil":
                    port_monthly_data[key]["oil_cargo_count"] += 1
                
            except Exception as e:
                logger.error(f"Error processing AIS record: {e}")
                continue
        
        # Generate external data records
        for key, data in port_monthly_data.items():
            try:
                # Port call count
                port_calls_record = {
                    "source": "AISHUB",
                    "metric": "port_calls",
                    "geo": f"{data['country']},{data['port_name']}",
                    "time": data["month"],
                    "value": float(data["vessel_count"]),
                    "unit": "count",
                    "metric_description": "Number of vessel port calls",
                    "port_name": data["port_name"],
                    "port_code": data["port_code"],
                    "vessel_count": data["vessel_count"],
                    "confidence_score": 0.9,  # High confidence for AIS data
                    "data_completeness": 1.0,
                    "imputation_flag": False
                }
                port_calls_record.update(provenance)
                yield port_calls_record
                
                # Tanker calls
                if data["tanker_count"] > 0:
                    tanker_calls_record = {
                        "source": "AISHUB",
                        "metric": "tanker_calls",
                        "geo": f"{data['country']},{data['port_name']}",
                        "time": data["month"],
                        "value": float(data["tanker_count"]),
                        "unit": "count",
                        "metric_description": "Number of tanker port calls",
                        "port_name": data["port_name"],
                        "port_code": data["port_code"],
                        "vessel_count": data["tanker_count"],
                        "confidence_score": 0.9,
                        "data_completeness": 1.0,
                        "imputation_flag": False
                    }
                    tanker_calls_record.update(provenance)
                    yield tanker_calls_record
                
                # Oil cargo calls
                if data["oil_cargo_count"] > 0:
                    oil_cargo_record = {
                        "source": "AISHUB",
                        "metric": "oil_cargo_calls",
                        "geo": f"{data['country']},{data['port_name']}",
                        "time": data["month"],
                        "value": float(data["oil_cargo_count"]),
                        "unit": "count",
                        "metric_description": "Number of oil cargo vessel calls",
                        "port_name": data["port_name"],
                        "port_code": data["port_code"],
                        "vessel_count": data["oil_cargo_count"],
                        "confidence_score": 0.9,
                        "data_completeness": 1.0,
                        "imputation_flag": False
                    }
                    oil_cargo_record.update(provenance)
                    yield oil_cargo_record
                
                # Total DWT
                if data["total_dwt"] > 0:
                    dwt_record = {
                        "source": "AISHUB",
                        "metric": "total_dwt",
                        "geo": f"{data['country']},{data['port_name']}",
                        "time": data["month"],
                        "value": float(data["total_dwt"]),
                        "unit": "dwt",
                        "metric_description": "Total deadweight tonnage",
                        "port_name": data["port_name"],
                        "port_code": data["port_code"],
                        "total_dwt": data["total_dwt"],
                        "confidence_score": 0.9,
                        "data_completeness": 1.0,
                        "imputation_flag": False
                    }
                    dwt_record.update(provenance)
                    yield dwt_record
                
            except Exception as e:
                logger.error(f"Error normalizing AIS aggregated data: {e}")
                continue
    
    def map_to_db(self, rows: Iterable[Dict[str, Any]]) -> int:
        """
        Map normalized data to external_data table
        
        Args:
            rows: Normalized records
            
        Returns:
            Number of records processed
        """
        return self.mapper.upsert_external(rows)



