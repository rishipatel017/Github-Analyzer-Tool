import httpx
import os
from typing import Dict, Any, Optional, List
from datetime import datetime
import re
from app.utils.logger import setup_logger

logger = setup_logger(__name__)

class GitHubAPIClient:
    def __init__(self, token: Optional[str] = None):
        self.token = token or os.getenv("GITHUB_TOKEN")
        self.base_url = "https://api.github.com"
        self.headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "GitHub-OmniScan/1.0"
        }
        if self.token:
            self.headers["Authorization"] = f"token {self.token}"
        
        self.client = httpx.AsyncClient(headers=self.headers)
    
    async def close(self):
        await self.client.aclose()
    
    def parse_github_url(self, url: str) -> Dict[str, str]:
        """Parse GitHub URL to extract owner and repo name."""
        # Handle various GitHub URL formats
        patterns = [
            r'github\.com/([^/]+)/([^/]+?)(?:\.git)?/?$',
            r'github\.com/([^/]+)/([^/]+?)(?:\.git)?/tree/([^/]+)',
            r'github\.com/([^/]+)/([^/]+?)(?:\.git)?/blob/([^/]+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return {
                    "owner": match.group(1),
                    "repo": match.group(2).replace(".git", ""),
                    "branch": match.group(3) if len(match.groups()) > 2 else "main"
                }
        
        raise ValueError("Invalid GitHub URL format")
    
    async def get_repository_info(self, owner: str, repo: str) -> Dict[str, Any]:
        """Get basic repository information."""
        url = f"{self.base_url}/repos/{owner}/{repo}"
        
        try:
            response = await self.client.get(url)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to fetch repo info: {e}")
            raise
    
    async def get_contributors(self, owner: str, repo: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Get repository contributors."""
        url = f"{self.base_url}/repos/{owner}/{repo}/contributors"
        params = {"per_page": min(limit, 100)}
        
        try:
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to fetch contributors: {e}")
            return []
    
    async def get_commits(self, owner: str, repo: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent commits."""
        url = f"{self.base_url}/repos/{owner}/{repo}/commits"
        params = {"per_page": min(limit, 100)}
        
        try:
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to fetch commits: {e}")
            return []
    
    async def get_issues(self, owner: str, repo: str, state: str = "open", limit: int = 100) -> List[Dict[str, Any]]:
        """Get repository issues."""
        url = f"{self.base_url}/repos/{owner}/{repo}/issues"
        params = {"state": state, "per_page": min(limit, 100)}
        
        try:
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to fetch issues: {e}")
            return []
    
    async def get_languages(self, owner: str, repo: str) -> Dict[str, int]:
        """Get repository language breakdown."""
        url = f"{self.base_url}/repos/{owner}/{repo}/languages"
        
        try:
            response = await self.client.get(url)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to fetch languages: {e}")
            return {}
    
    async def get_repository_stats(self, owner: str, repo: str) -> Dict[str, Any]:
        """Get comprehensive repository statistics."""
        # Fetch data concurrently
        import asyncio
        
        tasks = [
            self.get_repository_info(owner, repo),
            self.get_contributors(owner, repo),
            self.get_commits(owner, repo),
            self.get_issues(owner, repo),
            self.get_languages(owner, repo)
        ]
        
        try:
            repo_info, contributors, commits, issues, languages = await asyncio.gather(*tasks, return_exceptions=True)
            
            return {
                "repository": repo_info if not isinstance(repo_info, Exception) else None,
                "contributors": contributors if not isinstance(contributors, Exception) else [],
                "commits": commits if not isinstance(commits, Exception) else [],
                "issues": issues if not isinstance(issues, Exception) else [],
                "languages": languages if not isinstance(languages, Exception) else {}
            }
        except Exception as e:
            logger.error(f"Error fetching repository stats: {e}")
            return {}
