"""
FastAPI web application for Voryn agent.
Provides REST API endpoints for under-reporting detection.
"""
from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import os
import json
import logging
from datetime import datetime
import uuid

from voryn_agent import VorynAgent
from config import config

# Import ingestion framework
from ingest_real import REGISTRY, ENABLED_SOURCES
from ingest_real.tasks import (
    run_opec_ingest, run_jodi_ingest, run_eiti_ingest, run_lei_ingest,
    run_companies_house_ingest, run_nuprc_ingest, run_ghgrp_ingest,
    run_opensanctions_ingest, run_aishub_ingest, CELERY_BEAT_SCHEDULE
)
from ingest_real.connectors import (
    OPECConnector, JODIConnector, EITIConnector, LEIConnector,
    CompaniesHouseConnector, NUPRCConnector, GHGRPConnector,
    OpenSanctionsConnector, AISHubConnector
)

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Voryn Under-Reporting Detection Agent",
    description="AI-powered tax under-reporting detection system",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global agent instance
voryn_agent = None

# Pydantic models for API
class AnalysisRequest(BaseModel):
    company_list: List[str]
    time_window: List[str]  # [start_date, end_date] in YYYY-MM format
    sector: Optional[str] = None
    currency: str = "USD"
    jurisdiction: str = "US"
    tax_rules_version: str = "2024"

class AnalysisResponse(BaseModel):
    analysis_id: str
    status: str
    message: str
    results: Optional[Dict[str, Any]] = None

class CompanyMetrics(BaseModel):
    company_id: str
    estimated_revenue: float
    expected_tax: float
    reported_tax: float
    tax_gap: float
    discrepancy_score: float
    confidence_score: float
    risk_score: float

# In-memory storage for demo (use database in production)
analysis_storage = {}

@app.on_event("startup")
async def startup_event():
    """Initialize the Voryn agent on startup."""
    global voryn_agent
    voryn_agent = VorynAgent(jurisdiction="US", tax_rules_version="2024")
    logger.info("Voryn agent initialized")

@app.get("/", response_class=HTMLResponse)
async def root():
    """Root endpoint with API documentation."""
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Voryn Under-Reporting Detection Agent</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; }
            .header { background-color: #f0f0f0; padding: 20px; border-radius: 5px; }
            .endpoint { background-color: #f9f9f9; padding: 15px; margin: 10px 0; border-left: 4px solid #2196F3; }
            .method { font-weight: bold; color: #2c3e50; }
        </style>
    </head>
    <body>
        <div class="header">
            <h1>Voryn Under-Reporting Detection Agent</h1>
            <p>AI-powered tax under-reporting detection system</p>
        </div>
        
        <h2>API Endpoints</h2>
        
        <div class="endpoint">
            <span class="method">POST</span> /analyze - Start analysis
            <p>Submit companies and time window for analysis</p>
        </div>
        
        <div class="endpoint">
            <span class="method">GET</span> /analysis/{analysis_id} - Get analysis results
            <p>Retrieve results for a specific analysis</p>
        </div>
        
        <div class="endpoint">
            <span class="method">POST</span> /upload - Upload data files
            <p>Upload CSV, Excel, JSON, or PDF files for analysis</p>
        </div>
        
        <div class="endpoint">
            <span class="method">GET</span> /download/{analysis_id}/{format} - Download results
            <p>Download analysis results in CSV, JSON, or PDF format</p>
        </div>
        
        <div class="endpoint">
            <span class="method">GET</span> /reports/{analysis_id}/{company} - Get company report
            <p>Get detailed HTML report for a specific company</p>
        </div>
        
        <h2>Interactive API Documentation</h2>
        <p>Visit <a href="/docs">/docs</a> for interactive API documentation with Swagger UI.</p>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

@app.post("/analyze", response_model=AnalysisResponse)
async def analyze_companies(request: AnalysisRequest, background_tasks: BackgroundTasks):
    """Start analysis for a list of companies."""
    try:
        # Generate analysis ID
        analysis_id = str(uuid.uuid4())
        
        # Validate time window
        if len(request.time_window) != 2:
            raise HTTPException(status_code=400, detail="Time window must have exactly 2 dates")
        
        time_window = (request.time_window[0], request.time_window[1])
        
        # Store analysis request
        analysis_storage[analysis_id] = {
            "status": "running",
            "request": request.dict(),
            "started_at": datetime.now().isoformat(),
            "results": None
        }
        
        # Run analysis in background
        background_tasks.add_task(
            run_analysis_background,
            analysis_id,
            request.company_list,
            time_window,
            request.sector,
            request.currency,
            request.jurisdiction,
            request.tax_rules_version
        )
        
        return AnalysisResponse(
            analysis_id=analysis_id,
            status="running",
            message="Analysis started successfully"
        )
        
    except Exception as e:
        logger.error(f"Error starting analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

async def run_analysis_background(analysis_id: str, company_list: List[str], 
                                time_window: tuple, sector: Optional[str], 
                                currency: str, jurisdiction: str, tax_rules_version: str):
    """Run analysis in background."""
    try:
        # Initialize agent with request parameters
        agent = VorynAgent(jurisdiction=jurisdiction, tax_rules_version=tax_rules_version)
        
        # Run analysis
        results = agent.analyze_companies(
            company_list=company_list,
            time_window=time_window,
            sector=sector,
            currency=currency
        )
        
        # Update storage
        analysis_storage[analysis_id].update({
            "status": "completed",
            "results": results,
            "completed_at": datetime.now().isoformat()
        })
        
        logger.info(f"Analysis {analysis_id} completed successfully")
        
    except Exception as e:
        logger.error(f"Error in background analysis {analysis_id}: {str(e)}")
        analysis_storage[analysis_id].update({
            "status": "failed",
            "error": str(e),
            "failed_at": datetime.now().isoformat()
        })

@app.get("/analysis/{analysis_id}", response_model=AnalysisResponse)
async def get_analysis_results(analysis_id: str):
    """Get analysis results by ID."""
    if analysis_id not in analysis_storage:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    analysis = analysis_storage[analysis_id]
    
    return AnalysisResponse(
        analysis_id=analysis_id,
        status=analysis["status"],
        message="Analysis completed" if analysis["status"] == "completed" else "Analysis in progress",
        results=analysis.get("results")
    )

@app.post("/upload")
async def upload_files(files: List[UploadFile] = File(...)):
    """Upload data files for analysis."""
    try:
        uploaded_files = []
        
        for file in files:
            # Validate file type
            if not file.filename.lower().endswith(('.csv', '.xlsx', '.json', '.pdf')):
                raise HTTPException(status_code=400, detail=f"Unsupported file type: {file.filename}")
            
            # Save file
            file_path = os.path.join("data", file.filename)
            os.makedirs("data", exist_ok=True)
            
            with open(file_path, "wb") as buffer:
                content = await file.read()
                buffer.write(content)
            
            uploaded_files.append(file_path)
        
        return {
            "message": f"Successfully uploaded {len(uploaded_files)} files",
            "files": uploaded_files
        }
        
    except Exception as e:
        logger.error(f"Error uploading files: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/download/{analysis_id}/{format}")
async def download_results(analysis_id: str, format: str):
    """Download analysis results in specified format."""
    if analysis_id not in analysis_storage:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    analysis = analysis_storage[analysis_id]
    if analysis["status"] != "completed":
        raise HTTPException(status_code=400, detail="Analysis not completed yet")
    
    results = analysis["results"]
    export_paths = results.get("export_paths", {})
    
    if format not in export_paths:
        raise HTTPException(status_code=400, detail=f"Format {format} not available")
    
    file_path = export_paths[format]
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(
        path=file_path,
        filename=f"voryn_analysis_{analysis_id}.{format}",
        media_type="application/octet-stream"
    )

@app.get("/reports/{analysis_id}/{company}")
async def get_company_report(analysis_id: str, company: str):
    """Get detailed report for a specific company."""
    if analysis_id not in analysis_storage:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    analysis = analysis_storage[analysis_id]
    if analysis["status"] != "completed":
        raise HTTPException(status_code=400, detail="Analysis not completed yet")
    
    results = analysis["results"]
    reports = results.get("reports", {})
    
    if company not in reports:
        raise HTTPException(status_code=404, detail=f"Report for company {company} not found")
    
    report_path = reports[company]["report_path"]
    if not os.path.exists(report_path):
        raise HTTPException(status_code=404, detail="Report file not found")
    
    return FileResponse(
        path=report_path,
        filename=f"voryn_report_{company}.html",
        media_type="text/html"
    )

@app.get("/metrics/{analysis_id}")
async def get_company_metrics(analysis_id: str):
    """Get metrics for all companies in an analysis."""
    # Only use real data - no fallbacks
    try:
        with open("data/raw/company_data_real.json", "r") as f:
            real_data = json.load(f)
        
        # Convert real data to metrics format
        metrics = []
        for company in real_data:
            metrics.append(CompanyMetrics(
                company_id=company["identifier"],
                estimated_revenue=float(company.get("estimated_revenue", 0)),
                expected_tax=float(company.get("expected_tax", 0)),
                reported_tax=float(company.get("reported_tax", 0)),
                tax_gap=float(company.get("tax_gap", 0)),
                discrepancy_score=float(company.get("discrepancy_score", 0)),
                confidence_score=float(company.get("confidence_score", 0.8)),
                risk_score=float(company.get("discrepancy_score", 0))  # Use discrepancy as risk
            ))
        
        return {"metrics": metrics}
    
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Real data not found - system requires public API data sources")

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "agent_initialized": voryn_agent is not None
    }

@app.get("/analyses")
async def list_analyses():
    """List all analyses."""
    return {
        "analyses": [
            {
                "analysis_id": analysis_id,
                "status": analysis["status"],
                "started_at": analysis.get("started_at"),
                "completed_at": analysis.get("completed_at"),
                "companies": analysis["request"]["company_list"]
            }
            for analysis_id, analysis in analysis_storage.items()
        ]
    }

@app.get("/data/real")
async def get_real_data():
    """Get real scraped data."""
    try:
        with open("data/raw/company_data_real.json", "r") as f:
            real_data = json.load(f)
        return {"data": real_data, "count": len(real_data)}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Real data not found")

# =============================================================================
# DATA INGESTION ENDPOINTS
# =============================================================================

@app.get("/ingest/sources")
async def get_ingestion_sources():
    """Get list of available data sources."""
    return {
        "sources": [
            {
                "name": name,
                "enabled": config.enabled,
                "base_url": config.base_url,
                "rate_limit": {
                    "requests_per_min": config.rate_limit.requests_per_min,
                    "burst": config.rate_limit.burst
                },
                "notes": config.notes
            }
            for name, config in ENABLED_SOURCES.items()
        ]
    }

@app.post("/ingest/trigger")
async def trigger_ingestion(source: str, params: Dict[str, Any] = None):
    """Trigger data ingestion for a specific source."""
    if source not in ENABLED_SOURCES:
        raise HTTPException(status_code=400, detail=f"Unknown source: {source}")
    
    if params is None:
        params = {}
    
    # Map source to task
    task_mapping = {
        "OPEC": run_opec_ingest,
        "JODI": run_jodi_ingest,
        "EITI": run_eiti_ingest,
        "LEI": run_lei_ingest,
        "UKCH": run_companies_house_ingest,
        "NUPRC": run_nuprc_ingest,
        "GHGRP": run_ghgrp_ingest,
        "OSAN": run_opensanctions_ingest,
        "AISHUB": run_aishub_ingest
    }
    
    try:
        task = task_mapping[source]
        result = task.delay(**params)
        
        return {
            "source": source,
            "task_id": result.id,
            "status": "queued",
            "parameters": params,
            "message": f"Ingestion task queued for {source}"
        }
    except Exception as e:
        logger.error(f"Error triggering ingestion for {source}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to trigger ingestion: {str(e)}")

@app.get("/ingest/status/{task_id}")
async def get_ingestion_status(task_id: str):
    """Get status of an ingestion task."""
    try:
        from celery.result import AsyncResult
        result = AsyncResult(task_id)
        
        return {
            "task_id": task_id,
            "status": result.status,
            "result": result.result if result.ready() else None,
            "info": result.info
        }
    except Exception as e:
        logger.error(f"Error getting task status for {task_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get task status: {str(e)}")

@app.get("/ingest/schedules")
async def get_ingestion_schedules():
    """Get Celery Beat schedules for automatic ingestion."""
    return {
        "schedules": CELERY_BEAT_SCHEDULE,
        "message": "Scheduled ingestion tasks"
    }

@app.post("/ingest/backfill")
async def trigger_backfill(source: str, start_date: str = None, end_date: str = None, 
                          country: str = None, **kwargs):
    """Trigger backfill for historical data."""
    if source not in ENABLED_SOURCES:
        raise HTTPException(status_code=400, detail=f"Unknown source: {source}")
    
    # Build parameters
    params = {}
    if start_date:
        params["start_date"] = start_date
    if end_date:
        params["end_date"] = end_date
    if country:
        params["country"] = country
    params.update(kwargs)
    
    try:
        # Use the same task mapping as trigger_ingestion
        task_mapping = {
            "OPEC": run_opec_ingest,
            "JODI": run_jodi_ingest,
            "EITI": run_eiti_ingest,
            "LEI": run_lei_ingest,
            "UKCH": run_companies_house_ingest,
            "NUPRC": run_nuprc_ingest,
            "GHGRP": run_ghgrp_ingest,
            "OSAN": run_opensanctions_ingest,
            "AISHUB": run_aishub_ingest
        }
        
        task = task_mapping[source]
        result = task.delay(**params)
        
        return {
            "source": source,
            "task_id": result.id,
            "status": "queued",
            "parameters": params,
            "message": f"Backfill task queued for {source}"
        }
    except Exception as e:
        logger.error(f"Error triggering backfill for {source}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to trigger backfill: {str(e)}")

@app.get("/ingest/health")
async def get_ingestion_health():
    """Get health status of ingestion services."""
    try:
        # Check if Celery is running
        from celery import current_app
        inspect = current_app.control.inspect()
        stats = inspect.stats()
        
        return {
            "celery_connected": stats is not None,
            "active_sources": len(ENABLED_SOURCES),
            "scheduled_tasks": len(CELERY_BEAT_SCHEDULE),
            "status": "healthy" if stats else "unhealthy"
        }
    except Exception as e:
        logger.error(f"Error checking ingestion health: {e}")
        return {
            "celery_connected": False,
            "active_sources": len(ENABLED_SOURCES),
            "scheduled_tasks": len(CELERY_BEAT_SCHEDULE),
            "status": "unhealthy",
            "error": str(e)
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
