"""
Data models for provenance tracking.
"""

from datetime import datetime
from typing import Optional, Dict, Any
from dataclasses import dataclass
from enum import Enum
import uuid


class RunStatus(Enum):
    """Status of an ingestion run."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class IngestionRun:
    """Represents a single ingestion run."""
    run_id: str
    source: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    status: RunStatus = RunStatus.PENDING
    notes: Optional[str] = None
    records_processed: int = 0
    records_failed: int = 0
    raw_blob_path: Optional[str] = None
    error_message: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database storage."""
        return {
            'run_id': self.run_id,
            'source': self.source,
            'started_at': self.started_at.isoformat(),
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'status': self.status.value,
            'notes': self.notes,
            'records_processed': self.records_processed,
            'records_failed': self.records_failed,
            'raw_blob_path': self.raw_blob_path,
            'error_message': self.error_message
        }


@dataclass
class DataProvenance:
    """Provenance information for a data record."""
    source_name: str
    source_url: str
    fetch_timestamp: datetime
    run_id: str
    raw_blob_path: Optional[str] = None
    license_terms: Optional[str] = None
    original_currency: Optional[str] = None
    original_units: Optional[str] = None
    confidence_score: float = 1.0
    data_completeness: float = 1.0
    imputation_flag: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database storage."""
        return {
            'source_name': self.source_name,
            'source_url': self.source_url,
            'fetch_timestamp': self.fetch_timestamp.isoformat(),
            'run_id': self.run_id,
            'raw_blob_path': self.raw_blob_path,
            'license_terms': self.license_terms,
            'original_currency': self.original_currency,
            'original_units': self.original_units,
            'confidence_score': self.confidence_score,
            'data_completeness': self.data_completeness,
            'imputation_flag': self.imputation_flag
        }


@dataclass
class IngestionError:
    """Represents an error during ingestion."""
    run_id: str
    source: str
    uri: str
    error_message: str
    backoff_attempts: int = 0
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database storage."""
        return {
            'run_id': self.run_id,
            'source': self.source,
            'uri': self.uri,
            'error_message': self.error_message,
            'backoff_attempts': self.backoff_attempts,
            'timestamp': self.timestamp.isoformat()
        }
