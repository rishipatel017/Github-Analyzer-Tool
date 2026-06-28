from typing import Dict, Any
from datetime import datetime
from app.analyzers.base import BaseAnalyzer
from app.utils.logger import setup_logger

logger = setup_logger(__name__)

class MetadataAnalyzer(BaseAnalyzer):
    """Analyzer for repository metadata and basic information."""
    
    async def analyze(self, api_data: Dict[str, Any], repo_path: str) -> Dict[str, Any]:
        """Analyze repository metadata."""
        try:
            repo_info = api_data.get("repository", {})
            languages = api_data.get("languages", {})
            
            if not repo_info:
                return {"error": "No repository data available"}
            
            # Extract key metadata
            metadata = {
                "repository": {
                    "name": repo_info.get("name", ""),
                    "full_name": repo_info.get("full_name", ""),
                    "description": repo_info.get("description", ""),
                    "language": repo_info.get("language", ""),
                    "stars": repo_info.get("stargazers_count", 0),
                    "forks": repo_info.get("forks_count", 0),
                    "open_issues": repo_info.get("open_issues_count", 0),
                    "watchers": repo_info.get("watchers_count", 0),
                    "created_at": repo_info.get("created_at", ""),
                    "updated_at": repo_info.get("updated_at", ""),
                    "pushed_at": repo_info.get("pushed_at", ""),
                    "size": repo_info.get("size", 0),
                    "default_branch": repo_info.get("default_branch", "main"),
                    "license": repo_info.get("license"),
                    "owner": {
                        "login": repo_info.get("owner", {}).get("login", ""),
                        "type": repo_info.get("owner", {}).get("type", ""),
                        "name": repo_info.get("owner", {}).get("name", "")
                    },
                    "is_private": repo_info.get("private", False),
                    "is_fork": repo_info.get("fork", False),
                    "has_issues": repo_info.get("has_issues", False),
                    "has_projects": repo_info.get("has_projects", False),
                    "has_wiki": repo_info.get("has_wiki", False),
                    "has_pages": repo_info.get("has_pages", False),
                    "archived": repo_info.get("archived", False),
                    "disabled": repo_info.get("disabled", False)
                },
                "languages": languages,
                "language_breakdown": self._calculate_language_breakdown(languages),
                "health_metrics": self._calculate_health_metrics(repo_info, api_data)
            }
            
            logger.info(f"Metadata analysis completed for {repo_info.get('full_name', 'unknown')}")
            return metadata
            
        except Exception as e:
            logger.error(f"Error in metadata analysis: {e}")
            return {"error": f"Metadata analysis failed: {str(e)}"}
    
    def _calculate_language_breakdown(self, languages: Dict[str, int]) -> Dict[str, Any]:
        """Calculate language usage percentages."""
        if not languages:
            return {}
        
        total_bytes = sum(languages.values())
        if total_bytes == 0:
            return {}
        
        breakdown = {}
        for language, bytes_count in languages.items():
            percentage = (bytes_count / total_bytes) * 100
            breakdown[language] = {
                "bytes": bytes_count,
                "percentage": round(percentage, 2)
            }
        
        # Sort by percentage
        sorted_breakdown = dict(
            sorted(breakdown.items(), key=lambda x: x[1]["percentage"], reverse=True)
        )
        
        return {
            "languages": sorted_breakdown,
            "total_bytes": total_bytes,
            "primary_language": max(languages, key=languages.get) if languages else None
        }
    
    def _calculate_health_metrics(self, repo_info: Dict[str, Any], api_data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate repository health metrics."""
        try:
            contributors = api_data.get("contributors", [])
            commits = api_data.get("commits", [])
            issues = api_data.get("issues", [])
            
            # Basic metrics
            stars = repo_info.get("stargazers_count", 0)
            forks = repo_info.get("forks_count", 0)
            open_issues = repo_info.get("open_issues_count", 0)
            
            # Calculate ratios
            fork_to_star_ratio = (forks / stars * 100) if stars > 0 else 0
            issue_to_star_ratio = (open_issues / stars * 100) if stars > 0 else 0
            
            # Activity metrics
            contributors_count = len(contributors)
            recent_commits = len([c for c in commits if self._is_recent_commit(c.get("commit", {}).get("author", {}).get("date"))])
            
            # Health score (0-100)
            health_score = self._calculate_health_score(
                stars, forks, open_issues, contributors_count, recent_commits
            )
            
            return {
                "contributor_count": contributors_count,
                "recent_commits_count": recent_commits,
                "fork_to_star_ratio": round(fork_to_star_ratio, 2),
                "issue_to_star_ratio": round(issue_to_star_ratio, 2),
                "health_score": health_score,
                "activity_level": self._get_activity_level(recent_commits, contributors_count),
                "maintenance_status": self._get_maintenance_status(repo_info, recent_commits)
            }
            
        except Exception as e:
            logger.error(f"Error calculating health metrics: {e}")
            return {}
    
    def _is_recent_commit(self, commit_date: str) -> bool:
        """Check if commit is within the last 30 days."""
        if not commit_date:
            return False
        
        try:
            from datetime import datetime, timedelta
            commit_dt = datetime.fromisoformat(commit_date.replace('Z', '+00:00'))
            thirty_days_ago = datetime.now().replace(tzinfo=commit_dt.tzinfo) - timedelta(days=30)
            return commit_dt > thirty_days_ago
        except:
            return False
    
    def _calculate_health_score(self, stars: int, forks: int, issues: int, 
                               contributors: int, recent_commits: int) -> float:
        """Calculate overall repository health score (0-100)."""
        score = 0
        
        # Community engagement (40 points)
        if stars > 1000:
            score += 20
        elif stars > 100:
            score += 15
        elif stars > 10:
            score += 10
        elif stars > 0:
            score += 5
        
        if forks > 100:
            score += 10
        elif forks > 10:
            score += 7
        elif forks > 0:
            score += 3
        
        if contributors > 10:
            score += 10
        elif contributors > 3:
            score += 7
        elif contributors > 1:
            score += 3
        
        # Activity (30 points)
        if recent_commits > 50:
            score += 15
        elif recent_commits > 10:
            score += 10
        elif recent_commits > 0:
            score += 5
        
        # Issue management (20 points)
        if issues == 0:
            score += 10
        elif issues < 10:
            score += 7
        elif issues < 50:
            score += 3
        
        # Bonus points for well-maintained repos (10 points)
        if stars > 0 and contributors > 0 and recent_commits > 0:
            score += 10
        
        return min(score, 100)
    
    def _get_activity_level(self, recent_commits: int, contributors: int) -> str:
        """Determine activity level based on recent activity."""
        if recent_commits > 50 and contributors > 5:
            return "very_high"
        elif recent_commits > 10 and contributors > 2:
            return "high"
        elif recent_commits > 0:
            return "moderate"
        else:
            return "low"
    
    def _get_maintenance_status(self, repo_info: Dict[str, Any], recent_commits: int) -> str:
        """Determine maintenance status."""
        if repo_info.get("archived", False):
            return "archived"
        elif repo_info.get("disabled", False):
            return "disabled"
        elif recent_commits > 10:
            return "active"
        elif recent_commits > 0:
            return "maintained"
        else:
            return "inactive"
