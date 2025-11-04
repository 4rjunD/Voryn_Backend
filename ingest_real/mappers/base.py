"""
Base mapper class for database operations
"""

from abc import ABC, abstractmethod
from typing import Iterable, List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class BaseMapper(ABC):
    """Base class for all data mappers"""
    
    def __init__(self, db_session):
        self.db = db_session
    
    @abstractmethod
    def upsert_many(self, table: str, rows: Iterable[Dict[str, Any]], 
                   conflict_cols: List[str]) -> int:
        """
        Upsert many rows into a table
        
        Args:
            table: Target table name
            rows: Iterable of row dictionaries
            conflict_cols: Columns to check for conflicts
            
        Returns:
            Number of rows inserted/updated
        """
        pass
    
    def validate_row(self, row: Dict[str, Any], required_fields: List[str]) -> bool:
        """
        Validate that a row contains required fields
        
        Args:
            row: Row dictionary to validate
            required_fields: List of required field names
            
        Returns:
            True if valid, False otherwise
        """
        missing_fields = [field for field in required_fields if field not in row or row[field] is None]
        if missing_fields:
            logger.warning(f"Row missing required fields: {missing_fields}")
            return False
        return True
    
    def clean_row(self, row: Dict[str, Any]) -> Dict[str, Any]:
        """
        Clean and normalize a row dictionary
        
        Args:
            row: Raw row dictionary
            
        Returns:
            Cleaned row dictionary
        """
        cleaned = {}
        for key, value in row.items():
            if value is not None:
                # Convert to appropriate types
                if isinstance(value, str) and value.strip() == "":
                    continue
                cleaned[key] = value
        return cleaned
    
    def add_provenance(self, row: Dict[str, Any], provenance: Dict[str, Any]) -> Dict[str, Any]:
        """
        Add provenance fields to a row
        
        Args:
            row: Row dictionary
            provenance: Provenance information
            
        Returns:
            Row with provenance fields added
        """
        row_with_provenance = row.copy()
        row_with_provenance.update(provenance)
        return row_with_provenance



