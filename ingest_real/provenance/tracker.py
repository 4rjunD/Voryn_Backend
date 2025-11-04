"""
Provenance tracking for data ingestion pipeline.
"""

import json
import uuid
from datetime import datetime
from typing import Dict, Any, Optional, List
from pathlib import Path
import logging

from .models import IngestionRun, DataProvenance, IngestionError, RunStatus

logger = logging.getLogger(__name__)


class ProvenanceTracker:
    """Tracks data provenance and lineage for ingestion runs."""
    
    def __init__(self, storage_path: str = "data/provenance"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.runs: Dict[str, IngestionRun] = {}
    
    def start_run(self, source: str, notes: Optional[str] = None) -> str:
        """Start a new ingestion run."""
        run_id = str(uuid.uuid4())
        run = IngestionRun(
            run_id=run_id,
            source=source,
            started_at=datetime.utcnow(),
            status=RunStatus.RUNNING,
            notes=notes
        )
        
        self.runs[run_id] = run
        self._save_run_metadata(run)
        
        logger.info(f"Started ingestion run {run_id} for source {source}")
        return run_id
    
    def complete_run(self, run_id: str, records_processed: int = 0, 
                    records_failed: int = 0, notes: Optional[str] = None):
        """Mark an ingestion run as completed."""
        if run_id not in self.runs:
            raise ValueError(f"Unknown run ID: {run_id}")
        
        run = self.runs[run_id]
        run.status = RunStatus.COMPLETED
        run.completed_at = datetime.utcnow()
        run.records_processed = records_processed
        run.records_failed = records_failed
        if notes:
            run.notes = notes
        
        self._save_run_metadata(run)
        logger.info(f"Completed ingestion run {run_id}: {records_processed} processed, {records_failed} failed")
    
    def fail_run(self, run_id: str, error_message: str):
        """Mark an ingestion run as failed."""
        if run_id not in self.runs:
            raise ValueError(f"Unknown run ID: {run_id}")
        
        run = self.runs[run_id]
        run.status = RunStatus.FAILED
        run.completed_at = datetime.utcnow()
        run.error_message = error_message
        
        self._save_run_metadata(run)
        logger.error(f"Failed ingestion run {run_id}: {error_message}")
    
    def record_provenance(self, run_id: str, source_name: str, source_url: str,
                         raw_blob_path: Optional[str] = None,
                         license_terms: Optional[str] = None,
                         original_currency: Optional[str] = None,
                         original_units: Optional[str] = None,
                         confidence_score: float = 1.0,
                         data_completeness: float = 1.0,
                         imputation_flag: bool = False) -> DataProvenance:
        """Record provenance information for a data record."""
        provenance = DataProvenance(
            source_name=source_name,
            source_url=source_url,
            fetch_timestamp=datetime.utcnow(),
            run_id=run_id,
            raw_blob_path=raw_blob_path,
            license_terms=license_terms,
            original_currency=original_currency,
            original_units=original_units,
            confidence_score=confidence_score,
            data_completeness=data_completeness,
            imputation_flag=imputation_flag
        )
        
        self._save_provenance(provenance)
        return provenance
    
    def record_error(self, run_id: str, source: str, uri: str, error_message: str,
                    backoff_attempts: int = 0):
        """Record an error during ingestion."""
        error = IngestionError(
            run_id=run_id,
            source=source,
            uri=uri,
            error_message=error_message,
            backoff_attempts=backoff_attempts
        )
        
        self._save_error(error)
        logger.error(f"Recorded error for run {run_id}: {error_message}")
    
    def get_run(self, run_id: str) -> Optional[IngestionRun]:
        """Get an ingestion run by ID."""
        return self.runs.get(run_id)
    
    def get_runs_by_source(self, source: str) -> List[IngestionRun]:
        """Get all runs for a specific source."""
        return [run for run in self.runs.values() if run.source == source]
    
    def get_recent_runs(self, limit: int = 10) -> List[IngestionRun]:
        """Get the most recent ingestion runs."""
        return sorted(self.runs.values(), key=lambda x: x.started_at, reverse=True)[:limit]
    
    def _save_run_metadata(self, run: IngestionRun):
        """Save run metadata to storage."""
        run_file = self.storage_path / f"run_{run.run_id}.json"
        with open(run_file, 'w') as f:
            json.dump(run.to_dict(), f, indent=2)
    
    def _save_provenance(self, provenance: DataProvenance):
        """Save provenance information to storage."""
        provenance_file = self.storage_path / f"provenance_{provenance.run_id}_{datetime.utcnow().timestamp()}.json"
        with open(provenance_file, 'w') as f:
            json.dump(provenance.to_dict(), f, indent=2)
    
    def _save_error(self, error: IngestionError):
        """Save error information to storage."""
        error_file = self.storage_path / f"error_{error.run_id}_{datetime.utcnow().timestamp()}.json"
        with open(error_file, 'w') as f:
            json.dump(error.to_dict(), f, indent=2)
