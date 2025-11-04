"""
Voryn TRUE Revenue Pipeline - Data Ingestion Module

This module implements a production-grade data ingestion pipeline with strict
anti-leakage rules and proper source role assignments for revenue estimation.

Key Components:
- Source registry with role-based access control
- Connectors for various data sources
- Feature engineering with confidence scoring
- Provenance tracking and audit trails
"""

from .config import SourceConfig, SourceRegistry
from .roles import SourceRole
from .provenance import ProvenanceTracker
from .http_client import HTTPClient, RateLimiter
from .utils import DataParser, UnitConverter

__version__ = "1.0.0"
__all__ = [
    "SourceConfig",
    "SourceRegistry", 
    "SOURCE_ROLE",
    "SourceRole",
    "ProvenanceManager",
    "RunIdManager",
    "HTTPClient",
    "RateLimiter",
    "DataParser",
    "UnitConverter"
]