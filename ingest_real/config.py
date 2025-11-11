"""
Source Configuration and Registry for TRUE Revenue Pipeline

Defines source configurations with strict role assignments and anti-leakage guards.
"""

import os
from dataclasses import dataclass, field
from typing import Dict, Optional, List, Any
from enum import Enum
import logging

from .roles import SourceRole, validate_source_role, ANTI_LEAKAGE_RULES

logger = logging.getLogger(__name__)

@dataclass
class SourceConfig:
    """Configuration for a data source."""
    
    name: str
    base_url: str
    role: SourceRole
    enabled: bool = True
    api_key_env: Optional[str] = None
    rate_limit: float = 1.0  # requests per second
    licensed_flag_env: Optional[str] = None
    description: str = ""
    retry_attempts: int = 3
    timeout_seconds: int = 30
    headers: Dict[str, str] = field(default_factory=dict)
    
    def __post_init__(self):
        """Validate configuration after initialization."""
        # Check if API key is required and available
        if self.api_key_env and not os.getenv(self.api_key_env):
            logger.warning(f"API key not found for {self.name} (env: {self.api_key_env})")
        
        # Check if licensed access is required
        if self.licensed_flag_env:
            licensed = os.getenv(self.licensed_flag_env, "false").lower() == "true"
            if not licensed:
                logger.warning(f"Licensed access not enabled for {self.name} (env: {self.licensed_flag_env})")
                self.enabled = False
        
        # Validate role assignment
        if self.name in ANTI_LEAKAGE_RULES:
            expected_role = ANTI_LEAKAGE_RULES[self.name]["role"]
            if self.role != expected_role:
                raise ValueError(f"Anti-leakage violation: {self.name} must have role {expected_role.name}, not {self.role.name}")

class SourceRegistry:
    """Registry of all data sources with their configurations."""
    
    def __init__(self):
        self._sources: Dict[str, SourceConfig] = {}
        self._initialize_sources()
    
    def _initialize_sources(self):
        """Initialize all data sources with their configurations."""
        
        # FEATURE sources - Used as predictive features
        feature_sources = [
            SourceConfig(
                name="OPEC",
                base_url="https://www.opec.org/opec_web/en/data_graphs/330.htm",
                role=SourceRole.FEATURE,
                rate_limit=0.5,  # 2 requests per second
                description="Oil production data from OPEC countries"
            ),
            SourceConfig(
                name="JODI",
                base_url="https://www.jodidata.org/api/data",
                role=SourceRole.FEATURE,
                rate_limit=1.0,
                description="Joint Organisations Data Initiative oil supply/demand data"
            ),
            SourceConfig(
                name="NUPRC",
                base_url="https://www.nuprc.gov.ng",
                role=SourceRole.FEATURE,
                rate_limit=0.5,
                description="Nigerian Upstream Petroleum Regulatory Commission production data"
            ),
            SourceConfig(
                name="UN_COMTRADE",
                base_url="https://comtradeapi.un.org/data/v1",  # Subscription API endpoint
                role=SourceRole.FEATURE,
                api_key_env="COMTRADE_API_KEY",  # Subscription key required
                rate_limit=1.0,
                description="UN Comtrade international trade value data (requires subscription key from comtradedeveloper.un.org)"
            ),
            SourceConfig(
                name="EIA",
                base_url="https://api.eia.gov/v2",
                role=SourceRole.FEATURE,
                api_key_env="EIA_API_KEY",
                rate_limit=0.5,
                description="U.S. Energy Information Administration oil/gas pricing"
            ),
            SourceConfig(
                name="ICE",
                base_url="https://www.theice.com/api",
                role=SourceRole.FEATURE,
                licensed_flag_env="LICENSED_ICE",
                rate_limit=1.0,
                description="Intercontinental Exchange Brent crude futures"
            ),
            SourceConfig(
                name="PLATTS",
                base_url="https://api.platts.com",
                role=SourceRole.FEATURE,
                licensed_flag_env="LICENSED_PLATTS",
                rate_limit=1.0,
                description="S&P Global Platts oil price assessments"
            ),
            SourceConfig(
                name="GHGRP",
                base_url="https://ghgdata.epa.gov/ghgp/service",
                role=SourceRole.FEATURE,
                rate_limit=1.0,
                description="Greenhouse Gas Reporting Program emissions data"
            ),
            SourceConfig(
                name="AISHUB",
                base_url="https://www.aishub.net",  # Note: api.aishub.net may not resolve, using www
                role=SourceRole.FEATURE,
                api_key_env="AISHUB_API_KEY",
                rate_limit=1.0,
                description="AIS vessel tracking and maritime data (API endpoint may require verification)"
            )
        ]
        
        # CONSTRAINT sources - Used only for validation
        constraint_sources = [
            SourceConfig(
                name="EITI",
                base_url="https://eiti.org",  # Note: No REST API found, may need data download/scraping
                role=SourceRole.CONSTRAINT,
                rate_limit=0.5,
                description="Extractive Industries Transparency Initiative payment data (may require data download/scraping approach)"
            ),
            SourceConfig(
                name="FIRS",
                base_url="https://www.firs.gov.ng/api",
                role=SourceRole.CONSTRAINT,
                enabled=os.getenv("FIRS_ENABLED", "false").lower() == "true",
                rate_limit=1.0,
                description="Nigerian Federal Inland Revenue Service tax data"
            )
        ]
        
        # LABEL sources - Used only as ground truth
        label_sources = [
            SourceConfig(
                name="SEC_EDGAR",
                base_url="https://data.sec.gov",  # Base URL for SEC data APIs
                role=SourceRole.LABEL,
                rate_limit=10.0,  # 10 requests per second (SEC recommendation)
                api_key_env=None,  # No API key - uses SEC_EMAIL env var for User-Agent header
                description="SEC EDGAR U.S. company financial filings (FREE - no API key needed, just SEC_EMAIL env var)"
            )
        ]
        
        # ID_QUALITY sources - Used for entity identification
        id_quality_sources = [
            SourceConfig(
                name="LEI",
                base_url="https://api.gleif.org",
                role=SourceRole.ID_QUALITY,
                rate_limit=0.6,
                description="Legal Entity Identifier database (GLEIF public API)"
            ),
            SourceConfig(
                name="UKCH",
                base_url="https://api.company-information.service.gov.uk",
                role=SourceRole.ID_QUALITY,
                api_key_env="UKCH_API_KEY",
                rate_limit=0.1,
                description="UK Companies House company data"
            ),
            SourceConfig(
                name="OPENSANCTIONS",
                base_url="https://api.opensanctions.org",
                role=SourceRole.ID_QUALITY,
                rate_limit=0.5,
                description="OpenSanctions compliance database"
            ),
            # Optional market shock indicators (not features)
            SourceConfig(
                name="ALPHA_VANTAGE",
                base_url="https://www.alphavantage.co/query",
                role=SourceRole.ID_QUALITY,
                enabled=os.getenv("MARKET_SHOCKS", "false").lower() == "true",
                api_key_env="ALPHA_VANTAGE_API_KEY",
                rate_limit=0.2,  # 5 requests per minute
                description="Alpha Vantage for market shock indicators only"
            ),
            SourceConfig(
                name="YAHOO_FINANCE",
                base_url="https://query1.finance.yahoo.com/v8/finance",
                role=SourceRole.ID_QUALITY,
                enabled=os.getenv("MARKET_SHOCKS", "false").lower() == "true",
                rate_limit=0.5,
                description="Yahoo Finance for market shock indicators only"
            )
        ]
        
        # Register all sources
        all_sources = feature_sources + constraint_sources + label_sources + id_quality_sources
        
        for source in all_sources:
            self._sources[source.name] = source
            logger.info(f"Registered source: {source.name} ({source.role.name})")
    
    def get_source(self, name: str) -> Optional[SourceConfig]:
        """Get source configuration by name."""
        return self._sources.get(name)
    
    def get_sources_by_role(self, role: SourceRole) -> List[SourceConfig]:
        """Get all sources with a specific role."""
        return [source for source in self._sources.values() if source.role == role]
    
    def get_enabled_sources(self) -> List[SourceConfig]:
        """Get all enabled sources."""
        return [source for source in self._sources.values() if source.enabled]
    
    def get_feature_sources(self) -> List[SourceConfig]:
        """Get all feature sources (for ML training/inference)."""
        return self.get_sources_by_role(SourceRole.FEATURE)
    
    def get_constraint_sources(self) -> List[SourceConfig]:
        """Get all constraint sources (for validation)."""
        return self.get_sources_by_role(SourceRole.CONSTRAINT)
    
    def get_label_sources(self) -> List[SourceConfig]:
        """Get all label sources (for training)."""
        return self.get_sources_by_role(SourceRole.LABEL)
    
    def get_id_quality_sources(self) -> List[SourceConfig]:
        """Get all ID/quality sources."""
        return self.get_sources_by_role(SourceRole.ID_QUALITY)
    
    def get_all_sources(self) -> List[SourceConfig]:
        """Get all sources."""
        return list(self._sources.values())
    
    @property
    def sources(self) -> Dict[str, SourceConfig]:
        """Get all sources as a dictionary."""
        return self._sources.copy()
    
    def validate_usage(self, source_name: str, usage_context: str) -> bool:
        """Validate that a source is being used correctly."""
        source = self.get_source(source_name)
        if not source:
            raise ValueError(f"Unknown source: {source_name}")
        
        return validate_source_role(source_name, source.role, usage_context)
    
    def check_feature_matrix_leakage(self, feature_columns: set) -> None:
        """Check for data leakage in feature matrix."""
        from .roles import check_feature_matrix_leakage
        check_feature_matrix_leakage(feature_columns, self._sources)
    
    def get_api_key(self, source_name: str) -> Optional[str]:
        """Get API key for a source if configured."""
        source = self.get_source(source_name)
        if source and source.api_key_env:
            return os.getenv(source.api_key_env)
        return None
    
    def is_licensed(self, source_name: str) -> bool:
        """Check if a source requires licensed access and if it's enabled."""
        source = self.get_source(source_name)
        if not source or not source.licensed_flag_env:
            return True  # No license required
        
        return os.getenv(source.licensed_flag_env, "false").lower() == "true"

# Global registry instance
SOURCE_REGISTRY = SourceRegistry()

# Convenience access
def get_source_registry() -> SourceRegistry:
    """Get the global source registry."""
    return SOURCE_REGISTRY

def get_feature_sources() -> List[SourceConfig]:
    """Get all feature sources."""
    return SOURCE_REGISTRY.get_feature_sources()

def get_constraint_sources() -> List[SourceConfig]:
    """Get all constraint sources."""
    return SOURCE_REGISTRY.get_constraint_sources()

def get_label_sources() -> List[SourceConfig]:
    """Get all label sources."""
    return SOURCE_REGISTRY.get_label_sources()

def get_id_quality_sources() -> List[SourceConfig]:
    """Get all ID/quality sources."""
    return SOURCE_REGISTRY.get_id_quality_sources()