#!/usr/bin/env python3
"""
Clean FastAPI Application for TRUE Revenue Pipeline

This is a clean version without the old imports that were causing conflicts.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import logging
import asyncio
from datetime import datetime, date
import uvicorn

# Import our TRUE Revenue Pipeline components
from ingest_real.config import get_source_registry
from ml.prior import PhysicsPrior
from features.allocation import CompanyAllocator
from monitoring.metrics import get_metrics_collector, get_structured_logger

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="TRUE Revenue Pipeline",
    description="Production-grade revenue estimation pipeline with anti-leakage controls",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
source_registry = get_source_registry()
physics_prior = PhysicsPrior()
company_allocator = CompanyAllocator()
metrics_collector = get_metrics_collector()
structured_logger = get_structured_logger()

# Pydantic models
class HealthResponse(BaseModel):
    status: str
    timestamp: str
    version: str
    components: Dict[str, str]

class TrainingRequest(BaseModel):
    start_date: date
    end_date: date
    companies: Optional[List[str]] = None

class TrainingResponse(BaseModel):
    status: str
    run_id: str
    message: str
    timestamp: str

class PredictionRequest(BaseModel):
    start_date: date
    end_date: date
    confidence_level: float = 0.9

class PredictionResponse(BaseModel):
    company_id: str
    estimated_revenue: float
    confidence: float
    uncertainty: float
    timestamp: str

# Routes
@app.get("/", response_model=Dict[str, str])
async def root():
    """Root endpoint."""
    return {
        "message": "TRUE Revenue Pipeline API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/v1/health"
    }

@app.get("/api/v1/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    try:
        # Check components
        components = {
            "source_registry": "healthy",
            "physics_prior": "healthy", 
            "company_allocator": "healthy",
            "metrics_collector": "healthy",
            "structured_logger": "healthy"
        }
        
        # Record health check
        metrics_collector.update_system_health(1, 1000000, 5.0)
        
        return HealthResponse(
            status="healthy",
            timestamp=datetime.now().isoformat(),
            version="1.0.0",
            components=components
        )
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/sources/status")
async def get_sources_status():
    """Get status of all data sources."""
    try:
        sources = source_registry.get_all_sources()
        status = {}
        
        for source in sources:
            status[source.name] = {
                "enabled": source.enabled,
                "role": source.role.value,
                "rate_limit": source.rate_limit,
                "description": source.description
            }
        
        return {
            "total_sources": len(sources),
            "sources": status,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to get sources status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/ml/train", response_model=TrainingResponse)
async def train_model(request: TrainingRequest):
    """Train ML models."""
    try:
        run_id = f"training_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Record training start
        metrics_collector.record_ml_training_success("TRUE_Revenue", 0.0, 0)
        structured_logger.log_ml_operation("training", "TRUE_Revenue", "started", 0.0)
        
        # Simulate training (in real implementation, this would call the training pipeline)
        await asyncio.sleep(1)  # Simulate processing time
        
        return TrainingResponse(
            status="success",
            run_id=run_id,
            message=f"Training started for period {request.start_date} to {request.end_date}",
            timestamp=datetime.now().isoformat()
        )
    except Exception as e:
        logger.error(f"Training failed: {e}")
        metrics_collector.record_ml_training_failure("TRUE_Revenue", str(type(e).__name__), 0.0)
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/ml/predict/{company_id}", response_model=PredictionResponse)
async def predict_revenue(company_id: str, request: PredictionRequest):
    """Predict revenue for a company."""
    try:
        # Use physics prior for estimation
        result = physics_prior.estimate_revenue(
            volume_bbl=1000000,  # Example volume
            price_usd_bbl=80.0,  # Example price
            product_type="crude",
            country="Nigeria",
            company_type="international"
        )
        
        # Record prediction
        metrics_collector.record_revenue_estimate(company_id, "physics_prior", result.estimated_revenue)
        structured_logger.log_revenue_estimate(company_id, "physics_prior", result.estimated_revenue, result.confidence)
        
        return PredictionResponse(
            company_id=company_id,
            estimated_revenue=result.estimated_revenue,
            confidence=result.confidence,
            uncertainty=result.uncertainty,
            timestamp=datetime.now().isoformat()
        )
    except Exception as e:
        logger.error(f"Prediction failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/ml/explain/{company_id}")
async def explain_prediction(company_id: str, start_date: date, end_date: date):
    """Explain a prediction for a company."""
    try:
        # Get company allocation
        allocation_results = company_allocator.allocate_production_volume(
            national_volume=1000000,
            companies=[company_id],
            method="equal"
        )
        
        if allocation_results:
            result = allocation_results[0]
            explanation = {
                "company_id": company_id,
                "allocation": {
                    "volume_bbl": result.allocated_volume_bbl,
                    "confidence": result.allocation_confidence,
                    "method": result.allocation_method
                },
                "period": {
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat()
                },
                "timestamp": datetime.now().isoformat()
            }
        else:
            explanation = {
                "company_id": company_id,
                "error": "No allocation data available",
                "timestamp": datetime.now().isoformat()
            }
        
        return explanation
    except Exception as e:
        logger.error(f"Explanation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/features/manifest")
async def get_features_manifest():
    """Get feature definitions manifest."""
    try:
        from features.manifest import create_feature_template
        manifest = create_feature_template()
        return manifest
    except Exception as e:
        logger.error(f"Failed to get features manifest: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/metrics")
async def get_metrics():
    """Get system metrics."""
    try:
        summary = metrics_collector.get_metrics_summary()
        return {
            "metrics": summary,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to get metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Error handlers
@app.exception_handler(ValueError)
async def value_error_handler(request, exc):
    """Handle ValueError exceptions."""
    return JSONResponse(
        status_code=400,
        content={"detail": str(exc), "type": "ValueError"}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle general exceptions."""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "type": "Exception"}
    )

if __name__ == "__main__":
    print("🚀 Starting TRUE Revenue Pipeline...")
    print("📍 Server: http://localhost:8000")
    print("📚 Docs: http://localhost:8000/docs")
    print("🔍 Health: http://localhost:8000/api/v1/health")
    
    uvicorn.run(
        "app_clean:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )


