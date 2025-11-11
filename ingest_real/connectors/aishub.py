"""
AISHub connector for vessel tracking and port call data
Uses async base connector pattern
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import logging

from .base import FeatureConnector, ConnectorResult
from ..config import SourceConfig

logger = logging.getLogger(__name__)

class AISHubConnector(FeatureConnector):
    """Connector for AIS Hub vessel tracking data."""
    
    def __init__(self, source_config: SourceConfig, **kwargs):
        super().__init__(source_config, **kwargs)
        self.api_key = self._get_api_key()
        if not self.api_key:
            logger.warning("AISHUB_API_KEY not found. AISHub API requires an API key.")
    
    def _get_api_key(self) -> Optional[str]:
        """Get AISHub API key from environment."""
        import os
        if not self.source_config.api_key_env:
            return None
        return os.getenv(self.source_config.api_key_env)
    
    async def fetch_data(self,
                       port_code: Optional[str] = None,
                       vessel_type: str = "tanker",
                       start_date: Optional[str] = None,
                       end_date: Optional[str] = None,
                       **kwargs) -> ConnectorResult:
        """
        Fetch AIS Hub vessel tracking data.
        
        Args:
            port_code: Port code to filter by
            vessel_type: Type of vessel (tanker, cargo, etc.)
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
            
        Returns:
            ConnectorResult with AIS Hub data
        """
        if not self.api_key:
            return ConnectorResult(
                success=False,
                error="AISHUB_API_KEY is required"
            )
        
        # AISHub API endpoint
        # Note: Actual API endpoint structure needs verification
        # May be: /api/v1/vessels, /api/vessels, or data download format
        url = f"{self.source_config.base_url}/api/v1/vessels"
        
        params = {
            "api_key": self.api_key,
            "vessel_type": vessel_type,
            "format": "json"
        }
        
        if port_code:
            params["port_code"] = port_code
        if start_date:
            params["start_date"] = start_date
        if end_date:
            params["end_date"] = end_date
        
        result = await self.make_request("GET", url, params=params)
        
        if not result.success:
            return result
        
        # Parse AISHub response
        normalized_data = self.normalize_data(result.data)
        
        # Create provenance record
        provenance_record = self.create_provenance_record(
            source_url=url,
            data=result.data,
            original_unit="count",
            original_currency=None,
            confidence=0.90,  # AIS data is generally reliable
            metadata={
                "port_code": port_code,
                "vessel_type": vessel_type,
                "start_date": start_date,
                "end_date": end_date
            }
        )
        
        return ConnectorResult(
            success=True,
            data=normalized_data,
            metadata=result.metadata,
            provenance_record=provenance_record
        )
    
    def normalize_data(self, raw_data: Any) -> List[Dict[str, Any]]:
        """Normalize AIS Hub data to standard format."""
        if not isinstance(raw_data, dict):
            return []
        
        vessels = raw_data.get("vessels", []) or raw_data.get("data", [])
        if not vessels:
            return []
        
        normalized_records = []
        
        for vessel in vessels:
            try:
                # Extract key fields
                vessel_id = vessel.get("vessel_id", vessel.get("mmsi", ""))
                vessel_name = vessel.get("vessel_name", vessel.get("name", ""))
                vessel_type = vessel.get("vessel_type", "")
                port_name = vessel.get("port_name", "")
                port_code = vessel.get("port_code", "")
                country = vessel.get("country", "")
                
                # Extract location data
                latitude = vessel.get("latitude", 0)
                longitude = vessel.get("longitude", 0)
                
                # Extract timing data
                arrival_date = vessel.get("arrival_date", vessel.get("arrival", ""))
                departure_date = vessel.get("departure_date", vessel.get("departure", ""))
                
                # Extract vessel characteristics
                dwt = vessel.get("dwt", vessel.get("deadweight_tonnage", 0))
                cargo_type = vessel.get("cargo_type", "")
                destination_port = vessel.get("destination_port", "")
                destination_country = vessel.get("destination_country", "")
                
                # Convert to numeric
                try:
                    latitude = float(latitude) if latitude else 0
                    longitude = float(longitude) if longitude else 0
                    dwt = float(dwt) if dwt else 0
                except (ValueError, TypeError):
                    latitude = longitude = dwt = 0
                
                if not vessel_id or not vessel_name:
                    continue
                
                # Create normalized record
                normalized_record = {
                    "vessel_id": vessel_id,
                    "vessel_name": vessel_name,
                    "vessel_type": vessel_type,
                    "port_name": port_name,
                    "port_code": port_code,
                    "country": country,
                    "latitude": latitude,
                    "longitude": longitude,
                    "arrival_date": arrival_date,
                    "departure_date": departure_date,
                    "dwt": dwt,
                    "cargo_type": cargo_type,
                    "destination_port": destination_port,
                    "destination_country": destination_country,
                    "source": "AISHUB",
                    "timestamp": datetime.now().isoformat()
                }
                
                normalized_records.append(normalized_record)
                
            except Exception as e:
                logger.warning(f"Failed to normalize AIS Hub record: {e}")
                continue
        
        return normalized_records

