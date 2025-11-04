"""
Source Role Definitions for TRUE Revenue Pipeline

Defines strict role assignments to prevent data leakage and ensure proper
separation of concerns in the revenue estimation pipeline.
"""

from enum import Enum, auto
from typing import Set, Dict, Any
import logging

logger = logging.getLogger(__name__)

class SourceRole(Enum):
    """Defines the role of each data source in the revenue estimation pipeline."""
    
    # FEATURE sources: Used as predictive features in ML models
    FEATURE = auto()
    
    # CONSTRAINT sources: Used only for validation and constraint checking
    CONSTRAINT = auto()
    
    # LABEL sources: Used only as ground truth labels for training
    LABEL = auto()
    
    # ID_QUALITY sources: Used for entity identification and quality assessment
    ID_QUALITY = auto()

# Role validation rules
ROLE_RULES = {
    SourceRole.FEATURE: {
        "description": "Predictive features for ML models",
        "allowed_usage": ["training_features", "inference_features"],
        "forbidden_usage": ["labels", "constraints"]
    },
    SourceRole.CONSTRAINT: {
        "description": "Validation constraints only",
        "allowed_usage": ["constraint_checking", "validation"],
        "forbidden_usage": ["training_features", "inference_features", "labels"]
    },
    SourceRole.LABEL: {
        "description": "Ground truth labels for training only",
        "allowed_usage": ["training_labels", "evaluation"],
        "forbidden_usage": ["training_features", "inference_features", "constraints"]
    },
    SourceRole.ID_QUALITY: {
        "description": "Entity identification and quality assessment",
        "allowed_usage": ["entity_resolution", "quality_scoring"],
        "forbidden_usage": ["training_features", "inference_features", "labels", "constraints"]
    }
}

# Anti-leakage rules
ANTI_LEAKAGE_RULES = {
    "SEC_EDGAR": {
        "role": SourceRole.LABEL,
        "strict_rule": "May ONLY appear as labels, never as features",
        "enforcement": "Hard fail if detected in feature matrix"
    },
    "ALPHA_VANTAGE": {
        "role": SourceRole.ID_QUALITY,
        "strict_rule": "Must NOT be used as predictive features",
        "enforcement": "Only binary shock indicators allowed when MARKET_SHOCKS=true"
    },
    "YAHOO_FINANCE": {
        "role": SourceRole.ID_QUALITY,
        "strict_rule": "Must NOT be used as predictive features", 
        "enforcement": "Only binary shock indicators allowed when MARKET_SHOCKS=true"
    }
}

def validate_source_role(source_name: str, role: SourceRole, usage_context: str) -> bool:
    """
    Validate that a source is being used according to its assigned role.
    
    Args:
        source_name: Name of the data source
        role: Assigned role of the source
        usage_context: How the source is being used
        
    Returns:
        True if usage is valid, False otherwise
        
    Raises:
        ValueError: If usage violates role rules or anti-leakage rules
    """
    # Check anti-leakage rules first
    if source_name in ANTI_LEAKAGE_RULES:
        rule = ANTI_LEAKAGE_RULES[source_name]
        if role != rule["role"]:
            raise ValueError(f"Anti-leakage violation: {source_name} must have role {rule['role'].name}, not {role.name}")
        
        if usage_context in rule["forbidden_usage"]:
            raise ValueError(f"Anti-leakage violation: {source_name} {rule['strict_rule']}")
    
    # Check role-based rules
    if role in ROLE_RULES:
        rule = ROLE_RULES[role]
        if usage_context in rule["forbidden_usage"]:
            raise ValueError(f"Role violation: {role.name} sources cannot be used for {usage_context}")
    
    return True

def get_allowed_usage(role: SourceRole) -> Set[str]:
    """Get allowed usage contexts for a given role."""
    if role in ROLE_RULES:
        return set(ROLE_RULES[role]["allowed_usage"])
    return set()

def get_forbidden_usage(role: SourceRole) -> Set[str]:
    """Get forbidden usage contexts for a given role."""
    if role in ROLE_RULES:
        return set(ROLE_RULES[role]["forbidden_usage"])
    return set()

def check_feature_matrix_leakage(feature_columns: Set[str], source_registry: Dict[str, Any]) -> None:
    """
    Check for data leakage in feature matrix.
    
    Args:
        feature_columns: Set of column names in feature matrix
        source_registry: Registry of data sources with their roles
        
    Raises:
        ValueError: If leakage is detected
    """
    leakage_violations = []
    
    for source_name, source_config in source_registry.items():
        if source_config.role == SourceRole.LABEL:
            # Check if any label columns appear in features
            label_columns = [col for col in feature_columns if source_name.lower() in col.lower()]
            if label_columns:
                leakage_violations.append(f"LABEL source {source_name} found in features: {label_columns}")
        
        elif source_config.role == SourceRole.CONSTRAINT:
            # Check if any constraint columns appear in features
            constraint_columns = [col for col in feature_columns if source_name.lower() in col.lower()]
            if constraint_columns:
                leakage_violations.append(f"CONSTRAINT source {source_name} found in features: {constraint_columns}")
        
        elif source_config.role == SourceRole.ID_QUALITY:
            # Check for forbidden financial data in features
            if source_name in ["ALPHA_VANTAGE", "YAHOO_FINANCE"]:
                forbidden_columns = [col for col in feature_columns 
                                   if any(term in col.lower() for term in ["price", "ratio", "ps", "pe", "market_cap"])]
                if forbidden_columns:
                    leakage_violations.append(f"ID_QUALITY source {source_name} forbidden data in features: {forbidden_columns}")
    
    if leakage_violations:
        raise ValueError(f"Feature matrix leakage detected:\n" + "\n".join(leakage_violations))

def log_role_usage(source_name: str, role: SourceRole, usage_context: str) -> None:
    """Log source usage for audit purposes."""
    logger.info(f"Source usage: {source_name} ({role.name}) used for {usage_context}")


