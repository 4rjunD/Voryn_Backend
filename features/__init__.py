"""
Feature Engineering Module for TRUE Revenue Pipeline

Implements feature allocation, engineering, and manifest management
for the revenue estimation pipeline.
"""

from .allocation import CompanyAllocator, AllocationResult
from .engineering import FeatureEngineer
from .manifest import FeatureManifest, FeatureRegistry

__all__ = [
    "CompanyAllocator",
    "AllocationResult",
    "FeatureEngineer", 
    "FeatureManifest",
    "FeatureRegistry"
]


