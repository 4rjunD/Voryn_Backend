"""
Base Connector Classes for TRUE Revenue Pipeline

Defines the base connector interface and common functionality
for all data source connectors.
"""

import asyncio
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass
from datetime import datetime, timezone
import logging

from ..config import SourceConfig
from ..http_client import HTTPClient, get_http_client
from ..provenance import ProvenanceManager, get_provenance_manager
from ..utils import DataParser, UnitConverter, safe_float, safe_int

logger = logging.getLogger(__name__)

@dataclass
class ConnectorResult:
    """Result of a connector operation."""
    
    success: bool
    data: Optional[Union[Dict[str, Any], List[Dict[str, Any]]]] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = None
    provenance_record: Optional[Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}

class BaseConnector(ABC):
    """Base class for all data source connectors."""
    
    def __init__(self, source_config: SourceConfig, provenance_manager: Optional[ProvenanceManager] = None):
        self.source_config = source_config
        self.provenance_manager = provenance_manager or get_provenance_manager()
        self.http_client = get_http_client(
            source_config.name,
            rate_limit=source_config.rate_limit,
            timeout=source_config.timeout_seconds,
            headers=source_config.headers
        )
        self.data_parser = DataParser()
        self.unit_converter = UnitConverter()
    
    @abstractmethod
    async def fetch_data(self, **kwargs) -> ConnectorResult:
        """
        Fetch data from the source.
        
        Args:
            **kwargs: Source-specific parameters
            
        Returns:
            ConnectorResult with fetched data
        """
        pass
    
    @abstractmethod
    def normalize_data(self, raw_data: Any) -> List[Dict[str, Any]]:
        """
        Normalize raw data to standard format.
        
        Args:
            raw_data: Raw data from source
            
        Returns:
            List of normalized data records
        """
        pass
    
    def create_provenance_record(self, 
                                source_url: str,
                                data: Any,
                                original_unit: str = "unknown",
                                original_currency: Optional[str] = None,
                                confidence: Optional[float] = None,
                                metadata: Optional[Dict[str, Any]] = None) -> Any:
        """Create provenance record for data."""
        return self.provenance_manager.create_provenance_record(
            source_name=self.source_config.name,
            source_url=source_url,
            ingestion_run_id=getattr(self, '_current_run_id', 'unknown'),
            original_unit=original_unit,
            original_currency=original_currency,
            confidence=confidence,
            data=data,
            metadata=metadata
        )
    
    async def make_request(self, 
                          method: str,
                          url: str,
                          **kwargs) -> ConnectorResult:
        """Make HTTP request with error handling."""
        try:
            async with self.http_client as client:
                response = await client.request(method, url, **kwargs)
                
                # Check response status
                if response.status >= 400:
                    return ConnectorResult(
                        success=False,
                        error=f"HTTP {response.status}: {response.reason}",
                        metadata={"status_code": response.status}
                    )
                
                # Parse response content
                content_type = response.headers.get('content-type', '').lower()
                
                if 'application/json' in content_type:
                    data = await response.json()
                elif 'text/csv' in content_type:
                    text = await response.text()
                    data = self.data_parser.parse_csv(text)
                elif 'text/plain' in content_type:
                    data = await response.text()
                else:
                    data = await response.read()
                
                return ConnectorResult(
                    success=True,
                    data=data,
                    metadata={
                        "status_code": response.status,
                        "content_type": content_type,
                        "content_length": len(str(data))
                    }
                )
                
        except Exception as e:
            logger.error(f"Request failed for {self.source_config.name}: {e}")
            return ConnectorResult(
                success=False,
                error=str(e),
                metadata={"exception_type": type(e).__name__}
            )
    
    def validate_data(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Validate and clean data records."""
        validated_data = []
        
        for record in data:
            # Basic validation
            if not isinstance(record, dict):
                logger.warning(f"Skipping non-dict record: {type(record)}")
                continue
            
            # Clean numeric fields
            cleaned_record = {}
            for key, value in record.items():
                if isinstance(value, str):
                    # Try to convert numeric strings
                    if value.replace('.', '').replace('-', '').isdigit():
                        cleaned_record[key] = safe_float(value)
                    else:
                        cleaned_record[key] = value
                else:
                    cleaned_record[key] = value
            
            validated_data.append(cleaned_record)
        
        return validated_data
    
    def add_metadata(self, data: List[Dict[str, Any]], metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Add metadata to data records."""
        for record in data:
            record.update(metadata)
        return data
    
    def set_run_id(self, run_id: str):
        """Set the current ingestion run ID."""
        self._current_run_id = run_id
    
    async def close(self):
        """Close the connector and clean up resources."""
        await self.http_client.close()

class FeatureConnector(BaseConnector):
    """Base class for FEATURE role connectors."""
    
    def __init__(self, source_config: SourceConfig, **kwargs):
        super().__init__(source_config, **kwargs)
        if source_config.role.name != 'FEATURE':
            raise ValueError(f"FeatureConnector requires FEATURE role, got {source_config.role.name}")

class ConstraintConnector(BaseConnector):
    """Base class for CONSTRAINT role connectors."""
    
    def __init__(self, source_config: SourceConfig, **kwargs):
        super().__init__(source_config, **kwargs)
        if source_config.role.name != 'CONSTRAINT':
            raise ValueError(f"ConstraintConnector requires CONSTRAINT role, got {source_config.role.name}")

class LabelConnector(BaseConnector):
    """Base class for LABEL role connectors."""
    
    def __init__(self, source_config: SourceConfig, **kwargs):
        super().__init__(source_config, **kwargs)
        if source_config.role.name != 'LABEL':
            raise ValueError(f"LabelConnector requires LABEL role, got {source_config.role.name}")

class IDQualityConnector(BaseConnector):
    """Base class for ID_QUALITY role connectors."""
    
    def __init__(self, source_config: SourceConfig, **kwargs):
        super().__init__(source_config, **kwargs)
        if source_config.role.name != 'ID_QUALITY':
            raise ValueError(f"IDQualityConnector requires ID_QUALITY role, got {source_config.role.name}")