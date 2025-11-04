"""
Feature Manifest Module for TRUE Revenue Pipeline

Manages feature registry, roles, completeness, and confidence reporting
for the revenue estimation pipeline.
"""

import json
from typing import Dict, Any, List, Optional, Set
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import logging

from ingest_real.roles import SourceRole

logger = logging.getLogger(__name__)

@dataclass
class FeatureDefinition:
    """Definition of a feature in the pipeline."""
    
    name: str
    source_role: SourceRole
    data_type: str
    unit: str
    description: str
    confidence_threshold: float = 0.5
    required: bool = False
    last_updated: Optional[str] = None
    completeness: float = 0.0
    quality_score: float = 0.0

@dataclass
class FeatureManifest:
    """Manifest of all features in the pipeline."""
    
    features: Dict[str, FeatureDefinition]
    last_updated: str
    version: str = "1.0.0"
    total_features: int = 0
    feature_roles: Dict[str, int] = None
    
    def __post_init__(self):
        if self.feature_roles is None:
            self.feature_roles = {}
        self.total_features = len(self.features)
        self._update_role_counts()
    
    def _update_role_counts(self):
        """Update role counts in manifest."""
        role_counts = {}
        for feature in self.features.values():
            role_name = feature.source_role.name
            role_counts[role_name] = role_counts.get(role_name, 0) + 1
        self.feature_roles = role_counts

class FeatureRegistry:
    """Registry for managing features and their roles."""
    
    def __init__(self):
        self.manifest = FeatureManifest(
            features={},
            last_updated=datetime.now(timezone.utc).isoformat()
        )
        self.feature_sources = {}
        self.quality_metrics = {}
    
    def register_feature(self,
                        name: str,
                        source_role: SourceRole,
                        data_type: str = "float",
                        unit: str = "unknown",
                        description: str = "",
                        confidence_threshold: float = 0.5,
                        required: bool = False) -> None:
        """Register a new feature in the pipeline."""
        feature_def = FeatureDefinition(
            name=name,
            source_role=source_role,
            data_type=data_type,
            unit=unit,
            description=description,
            confidence_threshold=confidence_threshold,
            required=required,
            last_updated=datetime.now(timezone.utc).isoformat()
        )
        
        self.manifest.features[name] = feature_def
        self.manifest.last_updated = datetime.now(timezone.utc).isoformat()
        self.manifest.total_features = len(self.manifest.features)
        self.manifest._update_role_counts()
        
        logger.info(f"Registered feature: {name} ({source_role.name})")
    
    def register_feature_source(self, feature_name: str, source_name: str) -> None:
        """Register the source of a feature."""
        if feature_name not in self.feature_sources:
            self.feature_sources[feature_name] = []
        
        if source_name not in self.feature_sources[feature_name]:
            self.feature_sources[feature_name].append(source_name)
    
    def get_features_by_role(self, role: SourceRole) -> List[str]:
        """Get all features with a specific role."""
        return [
            name for name, feature in self.manifest.features.items()
            if feature.source_role == role
        ]
    
    def get_feature_roles(self) -> Dict[str, int]:
        """Get count of features by role."""
        return self.manifest.feature_roles.copy()
    
    def validate_feature_matrix(self, feature_columns: Set[str]) -> List[str]:
        """Validate feature matrix for role violations."""
        violations = []
        
        for column in feature_columns:
            if column in self.manifest.features:
                feature = self.manifest.features[column]
                
                # Check if feature is being used correctly
                if feature.source_role == SourceRole.LABEL:
                    violations.append(f"LABEL feature {column} found in feature matrix")
                elif feature.source_role == SourceRole.CONSTRAINT:
                    violations.append(f"CONSTRAINT feature {column} found in feature matrix")
                elif feature.source_role == SourceRole.ID_QUALITY:
                    # Check for forbidden financial data
                    if any(term in column.lower() for term in ["price", "ratio", "ps", "pe", "market_cap"]):
                        violations.append(f"ID_QUALITY feature {column} contains forbidden financial data")
        
        return violations
    
    def update_feature_quality(self, 
                              feature_name: str,
                              completeness: float,
                              quality_score: float) -> None:
        """Update quality metrics for a feature."""
        if feature_name in self.manifest.features:
            self.manifest.features[feature_name].completeness = completeness
            self.manifest.features[feature_name].quality_score = quality_score
            self.manifest.features[feature_name].last_updated = datetime.now(timezone.utc).isoformat()
        
        self.quality_metrics[feature_name] = {
            "completeness": completeness,
            "quality_score": quality_score,
            "last_updated": datetime.now(timezone.utc).isoformat()
        }
    
    def get_feature_quality_report(self) -> Dict[str, Any]:
        """Get comprehensive quality report for all features."""
        report = {
            "summary": {
                "total_features": self.manifest.total_features,
                "features_by_role": self.manifest.feature_roles,
                "average_completeness": 0.0,
                "average_quality": 0.0,
                "low_quality_features": [],
                "missing_features": []
            },
            "features": {}
        }
        
        total_completeness = 0
        total_quality = 0
        low_quality_count = 0
        
        for name, feature in self.manifest.features.items():
            feature_report = {
                "name": name,
                "role": feature.source_role.name,
                "completeness": feature.completeness,
                "quality_score": feature.quality_score,
                "required": feature.required,
                "last_updated": feature.last_updated,
                "sources": self.feature_sources.get(name, [])
            }
            
            report["features"][name] = feature_report
            
            total_completeness += feature.completeness
            total_quality += feature.quality_score
            
            # Identify low quality features
            if feature.quality_score < 0.5:
                report["summary"]["low_quality_features"].append(name)
                low_quality_count += 1
            
            # Identify missing required features
            if feature.required and feature.completeness < 0.8:
                report["summary"]["missing_features"].append(name)
        
        if self.manifest.total_features > 0:
            report["summary"]["average_completeness"] = total_completeness / self.manifest.total_features
            report["summary"]["average_quality"] = total_quality / self.manifest.total_features
        
        report["summary"]["low_quality_count"] = low_quality_count
        report["summary"]["missing_count"] = len(report["summary"]["missing_features"])
        
        return report
    
    def export_manifest(self, format: str = "json") -> str:
        """Export feature manifest in specified format."""
        if format == "json":
            return json.dumps(asdict(self.manifest), indent=2, default=str)
        else:
            raise ValueError(f"Unsupported export format: {format}")
    
    def import_manifest(self, manifest_data: Dict[str, Any]) -> None:
        """Import feature manifest from data."""
        try:
            # Clear existing features
            self.manifest.features.clear()
            
            # Import features
            for name, feature_data in manifest_data.get("features", {}).items():
                feature_def = FeatureDefinition(**feature_data)
                self.manifest.features[name] = feature_def
            
            # Update manifest metadata
            self.manifest.last_updated = manifest_data.get("last_updated", datetime.now(timezone.utc).isoformat())
            self.manifest.version = manifest_data.get("version", "1.0.0")
            self.manifest.total_features = len(self.manifest.features)
            self.manifest._update_role_counts()
            
            logger.info(f"Imported manifest with {self.manifest.total_features} features")
        
        except Exception as e:
            logger.error(f"Failed to import manifest: {e}")
            raise

# Global feature registry instance
FEATURE_REGISTRY = FeatureRegistry()

def get_feature_registry() -> FeatureRegistry:
    """Get the global feature registry."""
    return FEATURE_REGISTRY

def create_feature_template() -> Dict[str, Any]:
    """Create template for feature definitions."""
    return {
        "features": {
            "allocated_volume_bbl": {
                "name": "allocated_volume_bbl",
                "source_role": "FEATURE",
                "data_type": "float",
                "unit": "bbl",
                "description": "Allocated production volume in barrels",
                "confidence_threshold": 0.7,
                "required": True
            },
            "realized_price_usd_bbl": {
                "name": "realized_price_usd_bbl",
                "source_role": "FEATURE",
                "data_type": "float",
                "unit": "USD/bbl",
                "description": "Realized price per barrel in USD",
                "confidence_threshold": 0.8,
                "required": True
            },
            "trade_value_usd": {
                "name": "trade_value_usd",
                "source_role": "FEATURE",
                "data_type": "float",
                "unit": "USD",
                "description": "Trade value in USD",
                "confidence_threshold": 0.6,
                "required": False
            },
            "eiti_payments_usd": {
                "name": "eiti_payments_usd",
                "source_role": "CONSTRAINT",
                "data_type": "float",
                "unit": "USD",
                "description": "EITI payment data for constraint checking",
                "confidence_threshold": 0.5,
                "required": False
            },
            "sec_us_gaap_revenues_usd": {
                "name": "sec_us_gaap_revenues_usd",
                "source_role": "LABEL",
                "data_type": "float",
                "unit": "USD",
                "description": "SEC EDGAR US-GAAP revenue data for training labels",
                "confidence_threshold": 0.9,
                "required": True
            }
        },
        "last_updated": datetime.now(timezone.utc).isoformat(),
        "version": "1.0.0"
    }
