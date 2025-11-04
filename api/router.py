#!/usr/bin/env python3
"""
API Router for Voryn Web APIs
Organizes all API endpoints into a clean router structure
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

# Create API router with version prefix
api_router = APIRouter(prefix="/api/v1", tags=["API v1"])

# Pydantic models for API requests/responses
class HealthResponse(BaseModel):
    status: str
    timestamp: str
    version: str
    components: Dict[str, Any]

class AnalysisRequest(BaseModel):
    company_list: List[str]
    time_window: List[str]
    sector: Optional[str] = None
    currency: str = "USD"
    jurisdiction: Optional[str] = None
    tax_rules_version: str = "2024"

class AnalysisResponse(BaseModel):
    analysis_id: str
    status: str
    message: str
    results: Optional[Dict[str, Any]] = None

class RevenuePredictionRequest(BaseModel):
    volume_bbl: Optional[float] = None
    price_usd_bbl: Optional[float] = None
    product_type: str = "crude"
    country: str = "Nigeria"
    company_type: str = "international"

class RevenuePredictionResponse(BaseModel):
    company_id: str
    estimated_revenue: float
    confidence: float
    uncertainty: float
    timestamp: str

class SourceStatusResponse(BaseModel):
    total_sources: int
    sources: Dict[str, Dict[str, Any]]
    timestamp: str

# API endpoints
@api_router.get("/health", response_model=HealthResponse)
async def api_health_check(
    components_available: bool = True
):
    """
    Health check endpoint for API monitoring.
    
    Returns status of all API components.
    """
    try:
        from app_mvp_fixed import TRUE_REVENUE_AVAILABLE, source_registry, physics_prior
        from app_mvp_fixed import metrics_collector, structured_logger
        
        components = {}
        if components_available and TRUE_REVENUE_AVAILABLE:
            components = {
                "source_registry": "healthy" if source_registry else "not_available",
                "physics_prior": "healthy" if physics_prior else "not_available",
                "metrics_collector": "healthy" if metrics_collector else "not_available",
                "structured_logger": "healthy" if structured_logger else "not_available"
            }
        else:
            components = {"status": "basic_mode"}
        
        return HealthResponse(
            status="healthy",
            timestamp=datetime.now().isoformat(),
            version="2.0.0",
            components=components
        )
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/sources", response_model=SourceStatusResponse)
async def get_data_sources_status():
    """
    Get status of all configured data sources.
    
    Returns information about:
    - Which sources are enabled
    - API key configuration status
    - Rate limits
    - Source roles (FEATURE, LABEL, etc.)
    """
    try:
        from app_mvp_fixed import TRUE_REVENUE_AVAILABLE, source_registry
        import os
        
        if not TRUE_REVENUE_AVAILABLE or not source_registry:
            return SourceStatusResponse(
                total_sources=0,
                sources={},
                timestamp=datetime.now().isoformat()
            )
        
        sources = source_registry.get_all_sources()
        status = {}
        
        for source in sources:
            # Check if API key is configured
            api_key_configured = False
            if source.api_key_env:
                api_key = os.getenv(source.api_key_env)
                api_key_configured = api_key and not api_key.startswith('your_') and 'here' not in api_key.lower()
            else:
                api_key_configured = True  # No API key needed
            
            status[source.name] = {
                "enabled": source.enabled and api_key_configured,
                "role": source.role.value if hasattr(source.role, 'value') else str(source.role),
                "rate_limit": source.rate_limit,
                "description": source.description,
                "api_key_configured": api_key_configured,
                "base_url": source.base_url
            }
        
        return SourceStatusResponse(
            total_sources=len(sources),
            sources=status,
            timestamp=datetime.now().isoformat()
        )
    except Exception as e:
        logger.error(f"Failed to get sources status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/predict/{company_id}", response_model=RevenuePredictionResponse)
async def predict_revenue(
    company_id: str,
    request: RevenuePredictionRequest
):
    """
    Predict revenue for a specific company using TRUE Revenue Pipeline.
    
    Args:
        company_id: Unique identifier for the company
        request: Prediction parameters (volume, price, product type, etc.)
    
    Returns:
        Revenue prediction with confidence and uncertainty metrics
    """
    try:
        from app_mvp_fixed import TRUE_REVENUE_AVAILABLE, physics_prior, metrics_collector
        
        if not TRUE_REVENUE_AVAILABLE or not physics_prior:
            raise HTTPException(
                status_code=503, 
                detail="TRUE Revenue Pipeline not available"
            )
        
        # Try to get real company data if volume/price not provided
        volume_bbl = request.volume_bbl
        price_usd_bbl = request.price_usd_bbl
        
        if not volume_bbl or not price_usd_bbl:
            try:
                from data.company_real_data import get_company_data
                company_data = get_company_data(company_id)
                if company_data:
                    volume_bbl = volume_bbl or company_data.get("production_bbl_annual", 1000000)
                    price_usd_bbl = price_usd_bbl or company_data.get("price_realized_usd_bbl", 80.0)
                    logger.info(f"Using real data for {company_id}: {volume_bbl:,.0f} bbl @ ${price_usd_bbl:.2f}/bbl")
            except ImportError:
                pass
        
        # Use defaults if still not set
        volume_bbl = volume_bbl or 1000000
        price_usd_bbl = price_usd_bbl or 80.0
        
        # Use physics prior for estimation
        result = physics_prior.estimate_revenue(
            volume_bbl=volume_bbl,
            price_usd_bbl=price_usd_bbl,
            product_type=request.product_type,
            country=request.country,
            company_type=request.company_type
        )
        
        if metrics_collector:
            metrics_collector.record_revenue_estimate(
                company_id, 
                "physics_prior", 
                result.estimated_revenue
            )
        
        return RevenuePredictionResponse(
            company_id=company_id,
            estimated_revenue=result.estimated_revenue,
            confidence=result.confidence,
            uncertainty=result.uncertainty,
            timestamp=datetime.now().isoformat()
        )
    except Exception as e:
        logger.error(f"Prediction failed for {company_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/companies/{company_id}/revenue")
async def get_company_revenue(
    company_id: str,
    year: Optional[int] = Query(None, description="Year for revenue data"),
    quarter: Optional[int] = Query(None, description="Quarter (1-4)")
):
    """
    Get historical revenue data for a company.
    
    Args:
        company_id: Company identifier
        year: Optional year filter
        quarter: Optional quarter filter
    """
    try:
        from app_mvp_fixed import analysis_storage
        
        # Search through completed analyses
        company_data = []
        for analysis_id, analysis in analysis_storage.items():
            if analysis.get("status") == "completed":
                results = analysis.get("results", {})
                companies = results.get("companies", [])
                for company in companies:
                    if company["company_id"] == company_id:
                        company_data.append(company)
        
        if not company_data:
            raise HTTPException(
                status_code=404,
                detail=f"No revenue data found for company {company_id}"
            )
        
        return {
            "company_id": company_id,
            "data": company_data,
            "count": len(company_data),
            "timestamp": datetime.now().isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get revenue for {company_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/analyses")
async def list_all_analyses(
    status: Optional[str] = Query(None, description="Filter by status (running, completed, failed)"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of results")
):
    """
    List all analyses with optional filtering.
    
    Args:
        status: Filter by analysis status
        limit: Maximum number of results to return
    """
    try:
        from app_mvp_fixed import analysis_storage
        
        analyses = []
        for analysis_id, analysis in analysis_storage.items():
            if status and analysis.get("status") != status:
                continue
            
            analyses.append({
                "analysis_id": analysis_id,
                "status": analysis.get("status"),
                "started_at": analysis.get("started_at"),
                "completed_at": analysis.get("completed_at"),
                "companies": analysis.get("request", {}).get("company_list", []),
                "time_window": analysis.get("request", {}).get("time_window", [])
            })
        
        # Sort by started_at (newest first)
        analyses.sort(key=lambda x: x.get("started_at", ""), reverse=True)
        
        return {
            "analyses": analyses[:limit],
            "total": len(analyses),
            "limit": limit,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to list analyses: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/docs")
async def api_documentation():
    """
    Get API documentation in JSON format.
    """
    return {
        "api_version": "2.0.0",
        "base_url": "/api/v1",
        "endpoints": {
            "GET /api/v1/health": "Health check endpoint",
            "GET /api/v1/sources": "Get data sources status",
            "POST /api/v1/predict/{company_id}": "Predict revenue for a company",
            "GET /api/v1/companies/{company_id}/revenue": "Get company revenue data",
            "GET /api/v1/analyses": "List all analyses",
            "GET /api/v1/docs": "This documentation"
        },
        "authentication": {
            "type": "None required for MVP",
            "note": "Future versions may require API keys"
        },
        "rate_limits": {
            "default": "10 requests/second",
            "note": "Rate limits may vary by endpoint"
        },
        "timestamp": datetime.now().isoformat()
    }

