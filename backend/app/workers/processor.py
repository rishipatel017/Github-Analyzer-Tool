import asyncio
from typing import List, Dict, Any
from datetime import datetime
import traceback

from app.utils.job_storage import get_job, update_job_status
from app.api.models import (
    AnalysisResult, 
    RepositoryMetadata, 
    SecurityAnalysis, 
    ActivityAnalysis,
    AnalysisModule,
    JobStatus
)
from app.services.github_api import GitHubAPIClient
from app.services.git_ops import GitOperations
from app.analyzers.metadata import MetadataAnalyzer
from app.analyzers.security import SecurityAnalyzer
from app.analyzers.activity import ActivityAnalyzer
from app.utils.logger import setup_logger

logger = setup_logger(__name__)

async def process_repository_analysis(job_id: str, url: str, modules: List[AnalysisModule]):
    """Process a repository analysis job."""
    
    # Update job status to processing
    update_job_status(job_id, JobStatus.processing)
    logger.info(f"Processing job {job_id} for {url}")
    
    github_client = None
    git_ops = None
    
    try:
        # Initialize clients
        github_client = GitHubAPIClient()
        git_ops = GitOperations()
        
        # Parse GitHub URL
        repo_info = github_client.parse_github_url(url)
        owner = repo_info["owner"]
        repo = repo_info["repo"]
        
        # Fetch repository data from GitHub API
        api_data = await github_client.get_repository_stats(owner, repo)
        
        # Clone repository for local analysis
        repo_path = await git_ops.clone_repository(url)
        
        # Initialize analyzers
        metadata_analyzer = MetadataAnalyzer()
        security_analyzer = SecurityAnalyzer()
        activity_analyzer = ActivityAnalyzer()
        
        # Run selected analysis modules
        results = {}
        
        if AnalysisModule.metadata in modules:
            results["metadata"] = await metadata_analyzer.analyze(api_data, repo_path)
        
        if AnalysisModule.security in modules:
            results["security"] = await security_analyzer.analyze(api_data, repo_path)
        
        if AnalysisModule.activity in modules:
            results["activity"] = await activity_analyzer.analyze(api_data, repo_path)
        
        # Build final result
        analysis_result = AnalysisResult(
            job_id=job_id,
            status=JobStatus.completed,
            repository=results.get("metadata", {}).get("repository", {}),
            security=results.get("security"),
            activity=results.get("activity"),
            analysis_time=datetime.now()
        )
        
        # Update job with results
        update_job_status(job_id, JobStatus.completed, 
                       result=analysis_result, 
                       completed_at=datetime.now())
        
        logger.info(f"Completed analysis job {job_id}")
        
    except Exception as e:
        error_msg = f"Analysis failed: {str(e)}"
        logger.error(f"Error processing job {job_id}: {error_msg}")
        logger.error(traceback.format_exc())
        
        # Update job with error
        update_job_status(job_id, JobStatus.failed, 
                       error=error_msg, 
                       completed_at=datetime.now())
    
    finally:
        # Cleanup resources
        if git_ops:
            git_ops.cleanup()
        if github_client:
            await github_client.close()
