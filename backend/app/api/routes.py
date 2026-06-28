from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Dict, Any
import uuid
from datetime import datetime

from app.api.models import (
    AnalysisRequest, 
    JobResponse, 
    AnalysisResult, 
    JobStatus
)
from app.workers.processor import process_repository_analysis
from app.utils.job_storage import set_job, get_job, list_jobs
from app.utils.logger import setup_logger

logger = setup_logger(__name__)
router = APIRouter()

@router.post("/analyze", response_model=JobResponse)
async def start_analysis(request: AnalysisRequest, background_tasks: BackgroundTasks):
    """Start repository analysis and return job ID."""
    job_id = str(uuid.uuid4())
    
    # Initialize job
    job_data = {
        "job_id": job_id,
        "status": JobStatus.pending,
        "url": str(request.url),
        "modules": request.modules,
        "created_at": datetime.now(),
        "result": None,
        "error": None
    }
    set_job(job_id, job_data)
    
    # Start background processing
    background_tasks.add_task(
        process_repository_analysis, 
        job_id, 
        str(request.url), 
        request.modules
    )
    
    logger.info(f"Started analysis job {job_id} for {request.url}")
    
    return JobResponse(
        job_id=job_id,
        status=JobStatus.pending,
        message="Analysis started successfully"
    )

@router.get("/status/{job_id}", response_model=JobResponse)
async def get_job_status(job_id: str):
    """Get the current status of an analysis job."""
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return JobResponse(
        job_id=job_id,
        status=job["status"],
        message=job.get("error")
    )

@router.get("/result/{job_id}", response_model=AnalysisResult)
async def get_analysis_result(job_id: str):
    """Get the complete analysis results."""
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job["status"] != JobStatus.completed:
        raise HTTPException(
            status_code=400, 
            detail=f"Job not completed. Current status: {job['status']}"
        )
    
    if job["error"]:
        raise HTTPException(status_code=500, detail=job["error"])
    
    return job["result"]

@router.get("/jobs")
async def list_jobs():
    """List all jobs (for debugging)."""
    jobs_data = list_jobs()
    return {
        "jobs": [
            {
                "job_id": job_id,
                "status": job["status"],
                "created_at": job["created_at"].isoformat(),
                "url": job["url"]
            }
            for job_id, job in jobs_data.items()
        ]
    }
