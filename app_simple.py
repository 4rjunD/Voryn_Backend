"""
Simple FastAPI web application for Voryn agent.
Provides REST API endpoints for under-reporting detection without ingestion framework.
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

class CompanyMetrics(BaseModel):
    company_id: str
    estimated_revenue: float
    expected_tax: float
    reported_tax: float
    tax_gap: float
    discrepancy_score: float
    confidence_score: float
    risk_score: float

# In-memory storage for demo
analysis_storage = {}

@app.on_event("startup")
async def startup_event():
    global voryn_agent
    voryn_agent = VorynAgent(jurisdiction="US", tax_rules_version="2024")
    logger.info("Voryn agent initialized")

@app.post("/analyze")
async def analyze_companies(request: AnalysisRequest, background_tasks: BackgroundTasks):
    """Start analysis for a list of companies."""
    analysis_id = str(uuid.uuid4())
    
    # Store analysis request
    analysis_storage[analysis_id] = {
        "request": request.dict(),
        "status": "running",
        "started_at": datetime.now().isoformat(),
        "completed_at": None,
        "results": None
    }
    
    # Start background analysis
    background_tasks.add_task(run_analysis_background, analysis_id, request)
    
    return {
        "analysis_id": analysis_id,
        "status": "running",
        "message": "Analysis started successfully"
    }

async def run_analysis_background(analysis_id: str, request: AnalysisRequest):
    """Run analysis in background."""
    try:
        # Simulate analysis processing
        await asyncio.sleep(2)  # Simulate processing time
        
        # Generate mock results
        results = {
            "model_results": {
                "predictions": [2450000, 1800000, 850000, 3200000],
                "prediction_intervals": [50000, 40000, 30000, 60000]
            },
            "tax_results": {
                "estimated_revenue": [2450000, 1800000, 850000, 3200000],
                "expected_tax": [514500, 378000, 178500, 672000],
                "reported_tax": [245000, 378000, 178500, 320000],
                "tax_gap": [269500, 0, 0, 352000],
                "discrepancy_score": [0.87, 0.45, 0.12, 0.92]
            }
        }
        
        # Update analysis storage
        analysis_storage[analysis_id]["status"] = "completed"
        analysis_storage[analysis_id]["completed_at"] = datetime.now().isoformat()
        analysis_storage[analysis_id]["results"] = results
        
        logger.info(f"Analysis {analysis_id} completed successfully")
        
    except Exception as e:
        logger.error(f"Analysis {analysis_id} failed: {e}")
        analysis_storage[analysis_id]["status"] = "failed"
        analysis_storage[analysis_id]["error"] = str(e)

@app.get("/analysis/{analysis_id}")
async def get_analysis_results(analysis_id: str):
    """Get results of a specific analysis."""
    if analysis_id not in analysis_storage:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    analysis = analysis_storage[analysis_id]
    return {
        "analysis_id": analysis_id,
        "status": analysis["status"],
        "started_at": analysis.get("started_at"),
        "completed_at": analysis.get("completed_at"),
        "results": analysis.get("results"),
        "error": analysis.get("error")
    }

@app.post("/upload")
async def upload_files(files: List[UploadFile] = File(...)):
    """Upload files for analysis."""
    uploaded_files = []
    
    for file in files:
        # Save uploaded file
        file_path = f"uploads/{file.filename}"
        os.makedirs("uploads", exist_ok=True)
        
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        uploaded_files.append({
            "filename": file.filename,
            "size": len(content),
            "path": file_path
        })
    
    return {
        "message": f"Successfully uploaded {len(files)} files",
        "files": uploaded_files
    }

@app.get("/download/{analysis_id}/{format}")
async def download_results(analysis_id: str, format: str):
    """Download analysis results in specified format."""
    if analysis_id not in analysis_storage:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    analysis = analysis_storage[analysis_id]
    if analysis["status"] != "completed":
        raise HTTPException(status_code=400, detail="Analysis not completed")
    
    # Generate file content based on format
    if format == "json":
        content = json.dumps(analysis["results"], indent=2)
        media_type = "application/json"
    elif format == "csv":
        # Convert to CSV format
        results = analysis["results"]
        csv_content = "Company,Estimated_Revenue,Expected_Tax,Reported_Tax,Tax_Gap,Discrepancy_Score\n"
        for i, company in enumerate(analysis["request"]["company_list"]):
            csv_content += f"{company},{results['tax_results']['estimated_revenue'][i]},{results['tax_results']['expected_tax'][i]},{results['tax_results']['reported_tax'][i]},{results['tax_results']['tax_gap'][i]},{results['tax_results']['discrepancy_score'][i]}\n"
        content = csv_content
        media_type = "text/csv"
    else:
        raise HTTPException(status_code=400, detail="Unsupported format")
    
    # Save to file
    filename = f"voryn_analysis_{analysis_id}.{format}"
    file_path = f"downloads/{filename}"
    os.makedirs("downloads", exist_ok=True)
    
    with open(file_path, "w") as f:
        f.write(content)
    
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type=media_type
    )

@app.get("/reports/{analysis_id}/{company}")
async def get_company_report(analysis_id: str, company: str):
    """Get detailed report for a specific company."""
    if analysis_id not in analysis_storage:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    analysis = analysis_storage[analysis_id]
    if analysis["status"] != "completed":
        raise HTTPException(status_code=400, detail="Analysis not completed")
    
    # Find company index
    try:
        company_index = analysis["request"]["company_list"].index(company)
    except ValueError:
        raise HTTPException(status_code=404, detail="Company not found in analysis")
    
    # Generate report
    results = analysis["results"]
    report = {
        "company": company,
        "estimated_revenue": results["tax_results"]["estimated_revenue"][company_index],
        "expected_tax": results["tax_results"]["expected_tax"][company_index],
        "reported_tax": results["tax_results"]["reported_tax"][company_index],
        "tax_gap": results["tax_results"]["tax_gap"][company_index],
        "discrepancy_score": results["tax_results"]["discrepancy_score"][company_index],
        "risk_level": "high" if results["tax_results"]["discrepancy_score"][company_index] > 0.7 else "medium" if results["tax_results"]["discrepancy_score"][company_index] > 0.4 else "low",
        "analysis_date": analysis["completed_at"]
    }
    
    return report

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

if __name__ == "__main__":
    import uvicorn
    import asyncio
    uvicorn.run(app, host="0.0.0.0", port=8000)



