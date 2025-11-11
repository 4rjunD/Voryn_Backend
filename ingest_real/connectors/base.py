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
import aiohttp

from ..config import SourceConfig
from ..http_client import HTTPClient, get_http_client
from ..provenance import ProvenanceTracker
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
    
    def __init__(self, source_config: SourceConfig, provenance_manager: Optional[ProvenanceTracker] = None):
        self.source_config = source_config
        self.provenance_manager = provenance_manager or ProvenanceTracker()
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
        run_id = getattr(self, '_current_run_id', None)
        if not run_id:
            # Create a temporary run ID if none exists
            run_id = self.provenance_manager.start_run(self.source_config.name, "Auto-generated run")
        
        return self.provenance_manager.record_provenance(
            run_id=run_id,
            source_name=self.source_config.name,
            source_url=source_url,
            original_units=original_unit,
            original_currency=original_currency,
            confidence_score=confidence or 1.0
        )
    
    async def make_request(self, 
                          method: str,
                          url: str,
                          **kwargs) -> ConnectorResult:
        """
        Make HTTP request with error handling.
        
        Properly handles response lifecycle to avoid connection closed errors.
        """
        try:
            # Ensure HTTP client session is ready
            await self.http_client._ensure_session()
            
            # Make request (http_client handles retries)
            response = await self.http_client.request(method, url, **kwargs)
            
            # Read response data while response is still open
            # Check response status
            status = response.status
            reason = response.reason
            
            if status >= 400:
                try:
                    error_text = await response.text()
                except:
                    error_text = "Could not read error response"
                finally:
                    # Always close the response
                    if not response.closed:
                        response.close()
                
                return ConnectorResult(
                    success=False,
                    error=f"HTTP {status}: {reason}",
                    metadata={
                        "status_code": status,
                        "error_detail": error_text[:200] if error_text else None
                    }
                )
            
            # Parse response content
            content_type = response.headers.get('content-type', '').lower()
            
            try:
                # Read data based on content type
                if 'application/json' in content_type:
                    data = await response.json()
                elif 'text/csv' in content_type:
                    text = await response.text()
                    data = self.data_parser.parse_csv(text)
                elif 'text/plain' in content_type or 'text/html' in content_type:
                    data = await response.text()
                else:
                    # Try JSON first, fallback to text
                    try:
                        data = await response.json()
                    except:
                        data = await response.text()
            finally:
                # Always close the response after reading
                if not response.closed:
                    response.close()
            
            return ConnectorResult(
                success=True,
                data=data,
                metadata={
                    "status_code": response.status,
                    "content_type": content_type,
                    "content_length": len(str(data)) if data else 0
                }
            )
                
        except aiohttp.ClientError as e:
            logger.error(f"Request failed for {self.source_config.name}: {e}")
            return ConnectorResult(
                success=False,
                error=f"Connection error: {str(e)}",
                metadata={"exception_type": type(e).__name__}
            )
        except asyncio.TimeoutError as e:
            logger.error(f"Request timeout for {self.source_config.name}: {e}")
            return ConnectorResult(
                success=False,
                error=f"Request timeout: {str(e)}",
                metadata={"exception_type": "TimeoutError"}
            )
        except Exception as e:
            logger.error(f"Request failed for {self.source_config.name}: {e}", exc_info=True)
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
        try:
            if hasattr(self, 'http_client') and self.http_client:
                await self.http_client.close()
        except Exception:
            pass  # Ignore errors during cleanup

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