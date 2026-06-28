from pydantic import BaseModel, HttpUrl
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum

class AnalysisModule(str, Enum):
    metadata = "metadata"
    security = "security"
    activity = "activity"
    community = "community"
    quality = "quality"
    dependencies = "dependencies"
    ai_insights = "ai_insights"

class AnalysisRequest(BaseModel):
    url: HttpUrl
    modules: List[AnalysisModule] = [AnalysisModule.metadata]
    
class JobStatus(str, Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"

class JobResponse(BaseModel):
    job_id: str
    status: JobStatus
    message: Optional[str] = None

class RepositoryMetadata(BaseModel):
    name: str
    full_name: str
    description: Optional[str]
    language: Optional[str]
    stars: int
    forks: int
    open_issues: int
    created_at: datetime
    updated_at: datetime
    pushed_at: datetime
    size: int
    default_branch: str
    license: Optional[Dict[str, Any]]
    owner: Dict[str, Any]

class SecurityAnalysis(BaseModel):
    secrets_found: List[Dict[str, Any]]
    vulnerabilities: List[Dict[str, Any]]
    sensitive_files: List[str]
    security_score: float

class ActivityAnalysis(BaseModel):
    total_commits: int
    contributors_count: int
    recent_activity: Dict[str, int]
    commit_frequency: float
    bus_factor: int

class AnalysisResult(BaseModel):
    job_id: str
    status: JobStatus
    repository: RepositoryMetadata
    security: Optional[SecurityAnalysis] = None
    activity: Optional[ActivityAnalysis] = None
    analysis_time: datetime
    error: Optional[str] = None
