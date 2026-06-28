from typing import Dict, Any, List
from datetime import datetime, timedelta
from app.analyzers.base import BaseAnalyzer
from app.services.git_ops import GitOperations
from app.utils.logger import setup_logger

logger = setup_logger(__name__)

class ActivityAnalyzer(BaseAnalyzer):
    """Analyzer for repository activity and community engagement."""
    
    async def analyze(self, api_data: Dict[str, Any], repo_path: str) -> Dict[str, Any]:
        """Analyze repository activity."""
        try:
            contributors = api_data.get("contributors", [])
            commits = api_data.get("commits", [])
            issues = api_data.get("issues", [])
            repo_info = api_data.get("repository", {})
            
            git_ops = GitOperations()
            repo_stats = git_ops.get_repository_stats(repo_path)
            
            # Analyze commit patterns
            commit_analysis = self._analyze_commits(commits)
            
            # Analyze contributor patterns
            contributor_analysis = self._analyze_contributors(contributors, commits)
            
            # Analyze issue patterns
            issue_analysis = self._analyze_issues(issues)
            
            # Calculate activity metrics
            activity_metrics = self._calculate_activity_metrics(
                commits, contributors, issues, repo_stats
            )
            
            # Calculate bus factor
            bus_factor = self._calculate_bus_factor(contributors, commits)
            
            result = {
                "commit_analysis": commit_analysis,
                "contributor_analysis": contributor_analysis,
                "issue_analysis": issue_analysis,
                "activity_metrics": activity_metrics,
                "bus_factor": bus_factor,
                "community_health": self._assess_community_health(activity_metrics, bus_factor),
                "recommendations": self._generate_activity_recommendations(activity_metrics, bus_factor)
            }
            
            logger.info(f"Activity analysis completed for {repo_info.get('full_name', 'unknown')}")
            return result
            
        except Exception as e:
            logger.error(f"Error in activity analysis: {e}")
            return {"error": f"Activity analysis failed: {str(e)}"}
    
    def _analyze_commits(self, commits: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze commit patterns and frequency."""
        if not commits:
            return {"total_commits": 0, "frequency_analysis": {}}
        
        # Parse commit dates
        commit_dates = []
        for commit in commits:
            commit_date_str = commit.get("commit", {}).get("author", {}).get("date")
            if commit_date_str:
                try:
                    commit_date = datetime.fromisoformat(commit_date_str.replace('Z', '+00:00'))
                    commit_dates.append(commit_date)
                except:
                    continue
        
        if not commit_dates:
            return {"total_commits": len(commits), "frequency_analysis": {}}
        
        # Sort dates
        commit_dates.sort(reverse=True)
        
        # Calculate frequency metrics
        now = datetime.now().replace(tzinfo=commit_dates[0].tzinfo)
        
        # Time periods
        last_day = now - timedelta(days=1)
        last_week = now - timedelta(days=7)
        last_month = now - timedelta(days=30)
        last_year = now - timedelta(days=365)
        
        commits_last_day = len([d for d in commit_dates if d > last_day])
        commits_last_week = len([d for d in commit_dates if d > last_week])
        commits_last_month = len([d for d in commit_dates if d > last_month])
        commits_last_year = len([d for d in commit_dates if d > last_year])
        
        # Calculate average commits per day/week/month
        if len(commit_dates) > 1:
            time_span = (commit_dates[0] - commit_dates[-1]).days
            if time_span > 0:
                avg_commits_per_day = len(commit_dates) / time_span
                avg_commits_per_week = avg_commits_per_day * 7
                avg_commits_per_month = avg_commits_per_day * 30
            else:
                avg_commits_per_day = len(commit_dates)
                avg_commits_per_week = len(commit_dates)
                avg_commits_per_month = len(commit_dates)
        else:
            avg_commits_per_day = 0
            avg_commits_per_week = 0
            avg_commits_per_month = 0
        
        # Analyze commit patterns by day of week and hour
        day_counts = {}
        hour_counts = {}
        
        for commit_date in commit_dates:
            day_name = commit_date.strftime('%A')
            hour = commit_date.hour
            
            day_counts[day_name] = day_counts.get(day_name, 0) + 1
            hour_counts[hour] = hour_counts.get(hour, 0) + 1
        
        return {
            "total_commits": len(commits),
            "frequency_analysis": {
                "commits_last_day": commits_last_day,
                "commits_last_week": commits_last_week,
                "commits_last_month": commits_last_month,
                "commits_last_year": commits_last_year,
                "avg_commits_per_day": round(avg_commits_per_day, 2),
                "avg_commits_per_week": round(avg_commits_per_week, 2),
                "avg_commits_per_month": round(avg_commits_per_month, 2)
            },
            "pattern_analysis": {
                "most_active_day": max(day_counts, key=day_counts.get) if day_counts else None,
                "most_active_hour": max(hour_counts, key=hour_counts.get) if hour_counts else None,
                "day_distribution": day_counts,
                "hour_distribution": hour_counts
            }
        }
    
    def _analyze_contributors(self, contributors: List[Dict[str, Any]], 
                            commits: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze contributor patterns and distribution."""
        if not contributors:
            return {"total_contributors": 0, "distribution": {}}
        
        # Count contributions per contributor
        contributor_contributions = {}
        for contributor in contributors:
            username = contributor.get("login", "unknown")
            contributions = contributor.get("contributions", 0)
            contributor_contributions[username] = contributions
        
        # Sort by contributions
        sorted_contributors = sorted(
            contributor_contributions.items(), 
            key=lambda x: x[1], 
            reverse=True
        )
        
        # Calculate distribution
        total_contributions = sum(contributor_contributions.values())
        
        if total_contributions > 0:
            distribution = {
                username: {
                    "contributions": count,
                    "percentage": round((count / total_contributions) * 100, 2)
                }
                for username, count in sorted_contributors[:10]  # Top 10
            }
        else:
            distribution = {}
        
        # Identify top contributors
        top_contributor = sorted_contributors[0] if sorted_contributors else None
        
        # Calculate contributor diversity
        active_contributors = len([c for c in contributor_contributions.values() if c > 0])
        major_contributors = len([c for c in contributor_contributions.values() if c >= total_contributions * 0.1])
        
        return {
            "total_contributors": len(contributors),
            "active_contributors": active_contributors,
            "major_contributors": major_contributors,
            "top_contributor": {
                "username": top_contributor[0],
                "contributions": top_contributor[1],
                "percentage": round((top_contributor[1] / total_contributions) * 100, 2) if total_contributions > 0 else 0
            } if top_contributor else None,
            "distribution": distribution,
            "diversity_score": self._calculate_diversity_score(contributor_contributions)
        }
    
    def _analyze_issues(self, issues: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze issue patterns and resolution."""
        if not issues:
            return {"total_issues": 0, "analysis": {}}
        
        # Parse issue dates
        open_issues = []
        closed_issues = []
        
        for issue in issues:
            created_at_str = issue.get("created_at")
            if created_at_str:
                try:
                    created_at = datetime.fromisoformat(created_at_str.replace('Z', '+00:00'))
                    issue_data = {
                        "number": issue.get("number"),
                        "title": issue.get("title"),
                        "created_at": created_at,
                        "state": issue.get("state"),
                        "comments": issue.get("comments", 0),
                        "user": issue.get("user", {}).get("login", "unknown")
                    }
                    
                    if issue.get("state") == "open":
                        open_issues.append(issue_data)
                    else:
                        closed_issues.append(issue_data)
                except:
                    continue
        
        # Calculate metrics
        now = datetime.now().replace(tzinfo=open_issues[0]["created_at"].tzinfo if open_issues else datetime.now().astimezone().tzinfo)
        
        # Recent issues (last 30 days)
        thirty_days_ago = now - timedelta(days=30)
        recent_open = len([i for i in open_issues if i["created_at"] > thirty_days_ago])
        recent_closed = len([i for i in closed_issues if i["created_at"] > thirty_days_ago])
        
        # Average comments per issue
        all_issues = open_issues + closed_issues
        avg_comments = sum(i["comments"] for i in all_issues) / len(all_issues) if all_issues else 0
        
        # Issues without comments (might be neglected)
        issues_without_comments = len([i for i in all_issues if i["comments"] == 0])
        
        return {
            "total_issues": len(issues),
            "open_issues": len(open_issues),
            "closed_issues": len(closed_issues),
            "recent_activity": {
                "open_last_30_days": recent_open,
                "closed_last_30_days": recent_closed
            },
            "engagement_metrics": {
                "avg_comments_per_issue": round(avg_comments, 2),
                "issues_without_comments": issues_without_comments,
                "comment_rate": round(((len(all_issues) - issues_without_comments) / len(all_issues)) * 100, 2) if all_issues else 0
            }
        }
    
    def _calculate_activity_metrics(self, commits: List[Dict[str, Any]], 
                                   contributors: List[Dict[str, Any]], 
                                   issues: List[Dict[str, Any]], 
                                   repo_stats: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate overall activity metrics."""
        
        # Basic counts
        total_commits = len(commits)
        total_contributors = len(contributors)
        total_issues = len(issues)
        
        # Activity ratios
        commits_per_contributor = total_commits / total_contributors if total_contributors > 0 else 0
        issues_per_contributor = total_issues / total_contributors if total_contributors > 0 else 0
        
        # Repository age (if available)
        repo_age_days = repo_stats.get("active_days", 0)
        commits_per_day = total_commits / repo_age_days if repo_age_days > 0 else 0
        
        # Activity level classification
        activity_level = self._classify_activity_level(
            total_commits, total_contributors, commits_per_day
        )
        
        return {
            "total_commits": total_commits,
            "total_contributors": total_contributors,
            "total_issues": total_issues,
            "ratios": {
                "commits_per_contributor": round(commits_per_contributor, 2),
                "issues_per_contributor": round(issues_per_contributor, 2),
                "commits_per_day": round(commits_per_day, 2)
            },
            "activity_level": activity_level,
            "consistency_score": self._calculate_consistency_score(commits)
        }
    
    def _calculate_bus_factor(self, contributors: List[Dict[str, Any]], 
                             commits: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate bus factor (risk if key contributors leave)."""
        if not contributors:
            return {"bus_factor": 0, "risk_level": "unknown", "key_contributors": []}
        
        # Get contribution counts
        contributor_contributions = {}
        for contributor in contributors:
            username = contributor.get("login", "unknown")
            contributions = contributor.get("contributions", 0)
            contributor_contributions[username] = contributions
        
        total_contributions = sum(contributor_contributions.values())
        
        if total_contributions == 0:
            return {"bus_factor": 0, "risk_level": "unknown", "key_contributors": []}
        
        # Calculate cumulative contribution percentage
        sorted_contributors = sorted(
            contributor_contributions.items(), 
            key=lambda x: x[1], 
            reverse=True
        )
        
        cumulative_percentage = 0
        bus_factor = 0
        key_contributors = []
        
        for username, contributions in sorted_contributors:
            percentage = (contributions / total_contributions) * 100
            cumulative_percentage += percentage
            bus_factor += 1
            
            key_contributors.append({
                "username": username,
                "contributions": contributions,
                "percentage": round(percentage, 2)
            })
            
            if cumulative_percentage >= 50:  # 50% threshold
                break
        
        # Risk assessment
        if bus_factor == 1:
            risk_level = "critical"
        elif bus_factor <= 2:
            risk_level = "high"
        elif bus_factor <= 4:
            risk_level = "medium"
        else:
            risk_level = "low"
        
        return {
            "bus_factor": bus_factor,
            "risk_level": risk_level,
            "key_contributors": key_contributors,
            "total_contributors": len(contributors),
            "top_contributor_percentage": round(
                (sorted_contributors[0][1] / total_contributions) * 100, 2
            ) if sorted_contributors else 0
        }
    
    def _calculate_diversity_score(self, contributor_contributions: Dict[str, int]) -> float:
        """Calculate contributor diversity score (0-100)."""
        if not contributor_contributions:
            return 0
        
        total = sum(contributor_contributions.values())
        if total == 0:
            return 0
        
        # Calculate Gini coefficient (measure of inequality)
        contributions = sorted(contributor_contributions.values())
        n = len(contributions)
        
        if n == 1:
            return 0  # No diversity with single contributor
        
        cumulative_sum = sum((i + 1) * contributions[i] for i in range(n))
        gini = (2 * cumulative_sum) / (n * total) - (n + 1) / n
        
        # Convert to diversity score (inverse of Gini)
        diversity_score = (1 - gini) * 100
        return round(diversity_score, 2)
    
    def _classify_activity_level(self, commits: int, contributors: int, commits_per_day: float) -> str:
        """Classify repository activity level."""
        if commits_per_day > 1 and contributors > 5:
            return "very_high"
        elif commits_per_day > 0.5 and contributors > 2:
            return "high"
        elif commits_per_day > 0.1 and contributors > 1:
            return "moderate"
        elif commits > 0:
            return "low"
        else:
            return "inactive"
    
    def _calculate_consistency_score(self, commits: List[Dict[str, Any]]) -> float:
        """Calculate commit consistency score (0-100)."""
        if not commits:
            return 0
        
        # Parse commit dates
        commit_dates = []
        for commit in commits:
            commit_date_str = commit.get("commit", {}).get("author", {}).get("date")
            if commit_date_str:
                try:
                    commit_date = datetime.fromisoformat(commit_date_str.replace('Z', '+00:00'))
                    commit_dates.append(commit_date)
                except:
                    continue
        
        if len(commit_dates) < 2:
            return 0
        
        # Calculate time gaps between commits
        commit_dates.sort()
        gaps = []
        for i in range(1, len(commit_dates)):
            gap = (commit_dates[i-1] - commit_dates[i]).days
            gaps.append(gap)
        
        if not gaps:
            return 0
        
        # Consistency based on variance in gaps
        avg_gap = sum(gaps) / len(gaps)
        variance = sum((gap - avg_gap) ** 2 for gap in gaps) / len(gaps)
        
        # Lower variance = higher consistency
        if variance == 0:
            return 100
        
        # Normalize to 0-100 scale
        consistency_score = max(0, 100 - (variance / avg_gap) * 10) if avg_gap > 0 else 0
        return round(min(consistency_score, 100), 2)
    
    def _assess_community_health(self, activity_metrics: Dict[str, Any], 
                               bus_factor: Dict[str, Any]) -> Dict[str, Any]:
        """Assess overall community health."""
        activity_level = activity_metrics.get("activity_level", "inactive")
        bus_factor_risk = bus_factor.get("risk_level", "unknown")
        total_contributors = bus_factor.get("total_contributors", 0)
        
        # Health score calculation
        health_score = 50  # Base score
        
        # Activity bonuses
        if activity_level == "very_high":
            health_score += 30
        elif activity_level == "high":
            health_score += 20
        elif activity_level == "moderate":
            health_score += 10
        
        # Bus factor bonuses
        if bus_factor_risk == "low":
            health_score += 20
        elif bus_factor_risk == "medium":
            health_score += 10
        elif bus_factor_risk == "high":
            health_score -= 10
        elif bus_factor_risk == "critical":
            health_score -= 20
        
        # Contributor diversity bonus
        if total_contributors > 10:
            health_score += 10
        elif total_contributors > 5:
            health_score += 5
        
        health_score = max(0, min(100, health_score))
        
        return {
            "health_score": health_score,
            "health_status": self._get_health_status(health_score),
            "strengths": self._identify_strengths(activity_level, bus_factor_risk, total_contributors),
            "concerns": self._identify_concerns(activity_level, bus_factor_risk, total_contributors)
        }
    
    def _get_health_status(self, health_score: float) -> str:
        """Get health status based on score."""
        if health_score >= 80:
            return "excellent"
        elif health_score >= 60:
            return "good"
        elif health_score >= 40:
            return "fair"
        else:
            return "poor"
    
    def _identify_strengths(self, activity_level: str, bus_factor_risk: str, 
                          total_contributors: int) -> List[str]:
        """Identify community strengths."""
        strengths = []
        
        if activity_level in ["very_high", "high"]:
            strengths.append("High development activity")
        
        if bus_factor_risk in ["low", "medium"]:
            strengths.append("Diverse contributor base")
        
        if total_contributors > 10:
            strengths.append("Large community")
        
        if activity_level == "very_high" and bus_factor_risk == "low":
            strengths.append("Sustainable growth pattern")
        
        return strengths
    
    def _identify_concerns(self, activity_level: str, bus_factor_risk: str, 
                         total_contributors: int) -> List[str]:
        """Identify community concerns."""
        concerns = []
        
        if activity_level in ["low", "inactive"]:
            concerns.append("Low development activity")
        
        if bus_factor_risk in ["high", "critical"]:
            concerns.append("High dependency on few contributors")
        
        if total_contributors <= 2:
            concerns.append("Very small contributor base")
        
        if activity_level == "inactive" and bus_factor_risk == "critical":
            concerns.append("Project appears abandoned")
        
        return concerns
    
    def _generate_activity_recommendations(self, activity_metrics: Dict[str, Any], 
                                          bus_factor: Dict[str, Any]) -> List[str]:
        """Generate activity-based recommendations."""
        recommendations = []
        
        activity_level = activity_metrics.get("activity_level", "inactive")
        bus_factor_risk = bus_factor.get("risk_level", "unknown")
        total_contributors = bus_factor.get("total_contributors", 0)
        
        if activity_level in ["low", "inactive"]:
            recommendations.append("Increase development activity with regular commits")
            recommendations.append("Set up contribution guidelines to attract new contributors")
        
        if bus_factor_risk in ["high", "critical"]:
            recommendations.append("Reduce dependency on key contributors by mentoring new contributors")
            recommendations.append("Document critical knowledge and processes")
        
        if total_contributors <= 2:
            recommendations.append("Focus on community building and contributor onboarding")
        
        if activity_level == "moderate":
            recommendations.append("Maintain current activity level and focus on consistency")
        
        return recommendations
