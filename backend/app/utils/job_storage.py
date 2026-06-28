from typing import Dict, Any
from datetime import datetime

# In-memory job storage (replace with Redis in production)
jobs: Dict[str, Dict[str, Any]] = {}

def get_job(job_id: str) -> Dict[str, Any]:
    """Get job by ID."""
    return jobs.get(job_id)

def set_job(job_id: str, job_data: Dict[str, Any]) -> None:
    """Set job data."""
    jobs[job_id] = job_data

def update_job_status(job_id: str, status: str, **kwargs) -> None:
    """Update job status and additional fields."""
    if job_id in jobs:
        jobs[job_id]["status"] = status
        jobs[job_id].update(kwargs)
        if "completed_at" in kwargs:
            jobs[job_id]["completed_at"] = kwargs["completed_at"]

def list_jobs() -> Dict[str, Dict[str, Any]]:
    """List all jobs."""
    return jobs.copy()
