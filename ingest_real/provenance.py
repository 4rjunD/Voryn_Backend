"""
Provenance Management for TRUE Revenue Pipeline

Handles run ID management, data lineage tracking, and audit trails
for all data ingestion and processing operations.
"""

import uuid
import hashlib
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict
import json
import logging

logger = logging.getLogger(__name__)

@dataclass
class ProvenanceRecord:
    """Record of data provenance for a single data point."""
    
    source_name: str
    source_url: str
    ingestion_run_id: str
    fetched_at: datetime
    original_unit: str
    original_currency: Optional[str] = None
    confidence: Optional[float] = None
    data_hash: Optional[str] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        if self.fetched_at.tzinfo is None:
            self.fetched_at = self.fetched_at.replace(tzinfo=timezone.utc)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        data = asdict(self)
        data['fetched_at'] = self.fetched_at.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ProvenanceRecord':
        """Create from dictionary."""
        if isinstance(data['fetched_at'], str):
            data['fetched_at'] = datetime.fromisoformat(data['fetched_at'].replace('Z', '+00:00'))
        return cls(**data)

class RunIdManager:
    """Manages ingestion run IDs and tracks run metadata."""
    
    def __init__(self):
        self._active_runs: Dict[str, Dict[str, Any]] = {}
        self._run_history: List[Dict[str, Any]] = []
    
    def create_run(self, 
                   run_type: str = "ingestion",
                   description: str = "",
                   metadata: Optional[Dict[str, Any]] = None) -> str:
        """
        Create a new ingestion run.
        
        Args:
            run_type: Type of run (ingestion, training, prediction, etc.)
            description: Human-readable description
            metadata: Additional metadata
            
        Returns:
            Unique run ID
        """
        run_id = str(uuid.uuid4())
        run_metadata = {
            "run_id": run_id,
            "run_type": run_type,
            "description": description,
            "created_at": datetime.now(timezone.utc),
            "status": "active",
            "metadata": metadata or {}
        }
        
        self._active_runs[run_id] = run_metadata
        logger.info(f"Created {run_type} run: {run_id}")
        
        return run_id
    
    def complete_run(self, run_id: str, status: str = "completed", 
                    summary: Optional[Dict[str, Any]] = None) -> None:
        """Mark a run as completed."""
        if run_id in self._active_runs:
            run_metadata = self._active_runs[run_id]
            run_metadata["status"] = status
            run_metadata["completed_at"] = datetime.now(timezone.utc)
            run_metadata["summary"] = summary or {}
            
            # Move to history
            self._run_history.append(run_metadata)
            del self._active_runs[run_id]
            
            logger.info(f"Completed run {run_id} with status: {status}")
        else:
            logger.warning(f"Attempted to complete unknown run: {run_id}")
    
    def get_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        """Get run metadata by ID."""
        if run_id in self._active_runs:
            return self._active_runs[run_id]
        
        # Check history
        for run in self._run_history:
            if run["run_id"] == run_id:
                return run
        
        return None
    
    def get_active_runs(self) -> List[Dict[str, Any]]:
        """Get all active runs."""
        return list(self._active_runs.values())
    
    def get_run_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent run history."""
        return self._run_history[-limit:]

class ProvenanceManager:
    """Manages data provenance and lineage tracking."""
    
    def __init__(self, run_id_manager: Optional[RunIdManager] = None):
        self.run_id_manager = run_id_manager or RunIdManager()
        self._provenance_records: List[ProvenanceRecord] = []
    
    def create_provenance_record(self,
                                source_name: str,
                                source_url: str,
                                ingestion_run_id: str,
                                original_unit: str,
                                original_currency: Optional[str] = None,
                                confidence: Optional[float] = None,
                                data: Optional[Any] = None,
                                metadata: Optional[Dict[str, Any]] = None) -> ProvenanceRecord:
        """
        Create a provenance record for a data point.
        
        Args:
            source_name: Name of the data source
            source_url: URL where data was fetched
            ingestion_run_id: ID of the ingestion run
            original_unit: Original unit of measurement
            original_currency: Original currency (if applicable)
            confidence: Confidence score (0-1)
            data: Raw data for hashing
            metadata: Additional metadata
            
        Returns:
            ProvenanceRecord instance
        """
        # Generate data hash if data is provided
        data_hash = None
        if data is not None:
            data_str = json.dumps(data, sort_keys=True, default=str)
            data_hash = hashlib.sha256(data_str.encode()).hexdigest()[:16]
        
        record = ProvenanceRecord(
            source_name=source_name,
            source_url=source_url,
            ingestion_run_id=ingestion_run_id,
            fetched_at=datetime.now(timezone.utc),
            original_unit=original_unit,
            original_currency=original_currency,
            confidence=confidence,
            data_hash=data_hash,
            metadata=metadata or {}
        )
        
        self._provenance_records.append(record)
        return record
    
    def get_provenance_by_source(self, source_name: str) -> List[ProvenanceRecord]:
        """Get all provenance records for a source."""
        return [record for record in self._provenance_records 
                if record.source_name == source_name]
    
    def get_provenance_by_run(self, run_id: str) -> List[ProvenanceRecord]:
        """Get all provenance records for a run."""
        return [record for record in self._provenance_records 
                if record.ingestion_run_id == run_id]
    
    def get_provenance_summary(self) -> Dict[str, Any]:
        """Get summary of provenance records."""
        if not self._provenance_records:
            return {"total_records": 0, "sources": {}, "runs": {}}
        
        sources = {}
        runs = {}
        
        for record in self._provenance_records:
            # Count by source
            if record.source_name not in sources:
                sources[record.source_name] = 0
            sources[record.source_name] += 1
            
            # Count by run
            if record.ingestion_run_id not in runs:
                runs[record.ingestion_run_id] = 0
            runs[record.ingestion_run_id] += 1
        
        return {
            "total_records": len(self._provenance_records),
            "sources": sources,
            "runs": runs,
            "date_range": {
                "earliest": min(record.fetched_at for record in self._provenance_records).isoformat(),
                "latest": max(record.fetched_at for record in self._provenance_records).isoformat()
            }
        }
    
    def export_provenance(self, format: str = "json") -> str:
        """Export provenance records in specified format."""
        if format == "json":
            records_data = [record.to_dict() for record in self._provenance_records]
            return json.dumps(records_data, indent=2, default=str)
        else:
            raise ValueError(f"Unsupported export format: {format}")
    
    def create_ingestion_run(self, description: str = "Data ingestion run") -> str:
        """Create a new ingestion run and return its ID."""
        return self.run_id_manager.create_run(
            run_type="ingestion",
            description=description
        )
    
    def complete_ingestion_run(self, run_id: str, summary: Optional[Dict[str, Any]] = None) -> None:
        """Complete an ingestion run."""
        self.run_id_manager.complete_run(run_id, "completed", summary)

# Global instances
RUN_ID_MANAGER = RunIdManager()
PROVENANCE_MANAGER = ProvenanceManager(RUN_ID_MANAGER)

def get_provenance_manager() -> ProvenanceManager:
    """Get the global provenance manager."""
    return PROVENANCE_MANAGER

def get_run_id_manager() -> RunIdManager:
    """Get the global run ID manager."""
    return RUN_ID_MANAGER