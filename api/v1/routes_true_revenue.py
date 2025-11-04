"""
TRUE Revenue API Routes

FastAPI routes for training, prediction, and explanation of revenue estimation
with strict anti-leakage controls and comprehensive error handling.
"""

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, validator
from typing import Dict, Any, List, Optional, Union
from datetime import datetime, date
import logging
import asyncio

from ingest_real.config import get_source_registry, SOURCE_REGISTRY
from ingest_real.roles import check_feature_matrix_leakage
from features.manifest import FeatureRegistry, get_feature_registry
from ml.train import TrainingPipeline
from ml.predict import PredictionPipeline
from ml.prior import PhysicsPrior

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["true-revenue"])

# Global instances
feature_registry = get_feature_registry()
source_registry = get_source_registry()

# Pydantic models for request/response
class TrainingRequest(BaseModel):
    """Request model for training endpoint."""
    start_date: date = Field(..., description="Start date for training data")
    end_date: date = Field(..., description="End date for training data")
    sectors: Optional[List[str]] = Field(None, description="Sectors to include")
    countries: Optional[List[str]] = Field(None, description="Countries to include")
    validation_split: float = Field(0.2, ge=0.1, le=0.5, description="Validation split ratio")
    test_split: float = Field(0.1, ge=0.05, le=0.3, description="Test split ratio")
    
    @validator('end_date')
    def validate_date_range(cls, v, values):
        if 'start_date' in values and v <= values['start_date']:
            raise ValueError('end_date must be after start_date')
        return v

class PredictionRequest(BaseModel):
    """Request model for prediction endpoint."""
    start_date: date = Field(..., description="Start date for prediction")
    end_date: date = Field(..., description="End date for prediction")
    aggregation: str = Field("monthly", pattern="^(monthly|annual)$", description="Aggregation level")
    include_intervals: bool = Field(True, description="Include prediction intervals")
    confidence_levels: Optional[List[float]] = Field(None, description="Confidence levels for intervals")

class TrainingResponse(BaseModel):
    """Response model for training endpoint."""
    run_id: str
    status: str
    metrics: Dict[str, float]
    feature_manifest_summary: Dict[str, Any]
    training_time_seconds: float
    model_artifacts: List[str]
    created_at: datetime

class PredictionResponse(BaseModel):
    """Response model for prediction endpoint."""
    company_id: str
    predictions: List[Dict[str, Any]]
    intervals: Optional[Dict[str, List[Dict[str, float]]]] = None
    confidence_scores: Dict[str, float]
    top_features: List[Dict[str, Any]]
    constraints_applied: List[str]
    metadata: Dict[str, Any]

class ModelRegistryResponse(BaseModel):
    """Response model for model registry endpoint."""
    active_models: List[Dict[str, Any]]
    training_windows: Dict[str, Dict[str, str]]
    feature_hashes: Dict[str, str]
    dataset_hashes: Dict[str, str]

class ExplanationResponse(BaseModel):
    """Response model for explanation endpoint."""
    company_id: str
    year_month: str
    feature_importances: List[Dict[str, Any]]
    local_explanations: Dict[str, Any]
    model_contributions: Dict[str, float]
    physics_prior_contribution: float
    uncertainty_breakdown: Dict[str, float]

# Dependency functions
def get_training_pipeline() -> TrainingPipeline:
    """Get training pipeline instance."""
    return TrainingPipeline()

def get_prediction_pipeline() -> PredictionPipeline:
    """Get prediction pipeline instance."""
    return PredictionPipeline()

def get_physics_prior() -> PhysicsPrior:
    """Get physics prior instance."""
    return PhysicsPrior()

# API Endpoints

@router.post("/ml/train", response_model=TrainingResponse)
async def train_model(
    request: TrainingRequest,
    background_tasks: BackgroundTasks,
    training_pipeline: TrainingPipeline = Depends(get_training_pipeline)
) -> TrainingResponse:
    """
    Train the revenue estimation model.
    
    This endpoint trains the ML stack using SEC EDGAR labels and feature data
    with strict anti-leakage controls.
    """
    try:
        # Validate feature matrix for leakage
        feature_columns = set(feature_registry.manifest.features.keys())
        source_registry.check_feature_matrix_leakage(feature_columns)
        
        # Start training
        run_id = await training_pipeline.start_training(
            start_date=request.start_date,
            end_date=request.end_date,
            sectors=request.sectors,
            countries=request.countries,
            validation_split=request.validation_split,
            test_split=request.test_split
        )
        
        # Get training results
        results = await training_pipeline.get_training_results(run_id)
        
        # Get feature manifest summary
        manifest_summary = feature_registry.get_feature_quality_report()
        
        return TrainingResponse(
            run_id=run_id,
            status=results.get("status", "completed"),
            metrics=results.get("metrics", {}),
            feature_manifest_summary=manifest_summary,
            training_time_seconds=results.get("training_time", 0.0),
            model_artifacts=results.get("artifacts", []),
            created_at=datetime.now()
        )
    
    except Exception as e:
        logger.error(f"Training failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/ml/predict/{company_id}", response_model=PredictionResponse)
async def predict_revenue(
    company_id: str,
    request: PredictionRequest,
    prediction_pipeline: PredictionPipeline = Depends(get_prediction_pipeline)
) -> PredictionResponse:
    """
    Predict revenue for a specific company.
    
    This endpoint generates revenue predictions with uncertainty intervals
    and constraint validation.
    """
    try:
        # Validate company ID
        if not company_id or len(company_id) < 3:
            raise HTTPException(status_code=400, detail="Invalid company ID")
        
        # Generate predictions
        predictions = await prediction_pipeline.predict_company_revenue(
            company_id=company_id,
            start_date=request.start_date,
            end_date=request.end_date,
            aggregation=request.aggregation,
            include_intervals=request.include_intervals,
            confidence_levels=request.confidence_levels
        )
        
        return PredictionResponse(
            company_id=company_id,
            predictions=predictions.get("predictions", []),
            intervals=predictions.get("intervals"),
            confidence_scores=predictions.get("confidence_scores", {}),
            top_features=predictions.get("top_features", []),
            constraints_applied=predictions.get("constraints_applied", []),
            metadata=predictions.get("metadata", {})
        )
    
    except Exception as e:
        logger.error(f"Prediction failed for {company_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/ml/models/registry", response_model=ModelRegistryResponse)
async def get_model_registry(
    prediction_pipeline: PredictionPipeline = Depends(get_prediction_pipeline)
) -> ModelRegistryResponse:
    """
    Get active model registry information.
    
    Returns information about active models, training windows, and feature hashes.
    """
    try:
        registry_info = await prediction_pipeline.get_model_registry()
        
        return ModelRegistryResponse(
            active_models=registry_info.get("active_models", []),
            training_windows=registry_info.get("training_windows", {}),
            feature_hashes=registry_info.get("feature_hashes", {}),
            dataset_hashes=registry_info.get("dataset_hashes", {})
        )
    
    except Exception as e:
        logger.error(f"Failed to get model registry: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/ml/explain/{company_id}", response_model=ExplanationResponse)
async def explain_prediction(
    company_id: str,
    year_month: str,
    prediction_pipeline: PredictionPipeline = Depends(get_prediction_pipeline)
) -> ExplanationResponse:
    """
    Explain a specific prediction for a company.
    
    Provides feature importance, local explanations, and uncertainty breakdown.
    """
    try:
        # Validate inputs
        if not company_id or len(company_id) < 3:
            raise HTTPException(status_code=400, detail="Invalid company ID")
        
        if not year_month or len(year_month) != 7:  # YYYY-MM format
            raise HTTPException(status_code=400, detail="Invalid year_month format (use YYYY-MM)")
        
        # Get explanation
        explanation = await prediction_pipeline.explain_prediction(
            company_id=company_id,
            year_month=year_month
        )
        
        return ExplanationResponse(
            company_id=company_id,
            year_month=year_month,
            feature_importances=explanation.get("feature_importances", []),
            local_explanations=explanation.get("local_explanations", {}),
            model_contributions=explanation.get("model_contributions", {}),
            physics_prior_contribution=explanation.get("physics_prior_contribution", 0.0),
            uncertainty_breakdown=explanation.get("uncertainty_breakdown", {})
        )
    
    except Exception as e:
        logger.error(f"Explanation failed for {company_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def health_check() -> Dict[str, Any]:
    """Health check endpoint."""
    try:
        # Check source registry
        sources = source_registry.get_enabled_sources()
        feature_sources = source_registry.get_feature_sources()
        
        # Check feature registry
        manifest = feature_registry.manifest
        quality_report = feature_registry.get_feature_quality_report()
        
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "sources": {
                "total_enabled": len(sources),
                "feature_sources": len(feature_sources),
                "status": "operational"
            },
            "features": {
                "total_features": manifest.total_features,
                "features_by_role": manifest.feature_roles,
                "average_quality": quality_report["summary"]["average_quality"],
                "status": "operational"
            },
            "version": "1.0.0"
        }
    
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "error": str(e),
            "version": "1.0.0"
        }

@router.get("/sources/status")
async def get_sources_status() -> Dict[str, Any]:
    """Get status of all data sources."""
    try:
        sources = source_registry.get_enabled_sources()
        
        status_info = {}
        for source in sources:
            status_info[source.name] = {
                "role": source.role.name,
                "enabled": source.enabled,
                "rate_limit": source.rate_limit,
                "description": source.description,
                "api_key_configured": source.api_key_env is not None,
                "licensed": source_registry.is_licensed(source.name)
            }
        
        return {
            "sources": status_info,
            "total_sources": len(sources),
            "feature_sources": len(source_registry.get_feature_sources()),
            "constraint_sources": len(source_registry.get_constraint_sources()),
            "label_sources": len(source_registry.get_label_sources()),
            "id_quality_sources": len(source_registry.get_id_quality_sources())
        }
    
    except Exception as e:
        logger.error(f"Failed to get sources status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/features/manifest")
async def get_features_manifest() -> Dict[str, Any]:
    """Get feature manifest and quality report."""
    try:
        manifest = feature_registry.manifest
        quality_report = feature_registry.get_feature_quality_report()
        
        return {
            "manifest": {
                "version": manifest.version,
                "last_updated": manifest.last_updated,
                "total_features": manifest.total_features,
                "features_by_role": manifest.feature_roles
            },
            "quality_report": quality_report,
            "feature_definitions": {
                name: {
                    "role": feature.source_role.name,
                    "data_type": feature.data_type,
                    "unit": feature.unit,
                    "description": feature.description,
                    "required": feature.required,
                    "completeness": feature.completeness,
                    "quality_score": feature.quality_score
                } for name, feature in manifest.features.items()
            }
        }
    
    except Exception as e:
        logger.error(f"Failed to get features manifest: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Error handlers should be added to the FastAPI app, not the router
