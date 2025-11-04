"""
Configuration settings for Voryn under-reporting detection agent.
"""
from pydantic_settings import BaseSettings
from typing import Dict, List, Optional
from datetime import datetime
import os

class VorynConfig(BaseSettings):
    """Main configuration class for Voryn agent."""
    
    # Data processing settings
    default_encoding: str = "utf-8"
    supported_formats: List[str] = ["csv", "xlsx", "json", "pdf"]
    max_file_size_mb: int = 100
    chunk_size: int = 10000
    
    # Entity resolution settings
    fuzzy_threshold: float = 0.85
    max_entity_candidates: int = 10
    
    # Model settings
    ensemble_models: List[str] = ["xgboost", "lightgbm", "random_forest", "elastic_net", "svr", "mlp"]
    cv_folds: int = 5
    test_size: float = 0.2
    random_state: int = 42
    
    # Tax computation settings
    default_tax_rate: float = 0.25
    confidence_threshold: float = 0.7
    discrepancy_threshold: float = 0.1
    
    # Output settings
    output_formats: List[str] = ["csv", "json", "pdf"]
    report_template: str = "templates/english_report.html"
    
    # Logging settings
    log_level: str = "INFO"
    log_file: str = "logs/voryn.log"
    
    # Redis settings
    redis_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/0"
    
    # Database settings
    database_url: str = "sqlite:///voryn.db"
    
    # API settings
    gleif_contact_email: str = "ops@voryn.ai"
    eiti_app_email: str = "ops@voryn.ai"
    
    # Logging format
    log_format: str = "json"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"  # Ignore extra fields from .env instead of raising errors

# Global configuration instance
config = VorynConfig()

# Create necessary directories
os.makedirs("logs", exist_ok=True)
os.makedirs("data", exist_ok=True)
os.makedirs("output", exist_ok=True)
os.makedirs("models", exist_ok=True)
os.makedirs("templates", exist_ok=True)
os.makedirs("audit", exist_ok=True)
