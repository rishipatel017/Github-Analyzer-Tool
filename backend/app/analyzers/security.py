from typing import Dict, Any, List
from app.analyzers.base import BaseAnalyzer
from app.services.git_ops import GitOperations
from app.utils.logger import setup_logger

logger = setup_logger(__name__)

class SecurityAnalyzer(BaseAnalyzer):
    """Analyzer for security vulnerabilities and secrets."""
    
    async def analyze(self, api_data: Dict[str, Any], repo_path: str) -> Dict[str, Any]:
        """Analyze repository security."""
        try:
            git_ops = GitOperations()
            
            # Search for secrets
            secrets = git_ops.search_for_secrets(repo_path)
            
            # Analyze dependencies
            dependencies = git_ops.analyze_dependencies(repo_path)
            
            # Check for security-related files
            security_files = self._check_security_files(repo_path)
            
            # Analyze code patterns
            code_patterns = self._analyze_code_patterns(repo_path)
            
            # Calculate security score
            security_score = self._calculate_security_score(secrets, dependencies, security_files)
            
            result = {
                "secrets_found": secrets,
                "secrets_count": len(secrets),
                "dependencies": dependencies,
                "security_files": security_files,
                "code_patterns": code_patterns,
                "security_score": security_score,
                "risk_level": self._get_risk_level(security_score),
                "recommendations": self._generate_recommendations(secrets, dependencies, security_files)
            }
            
            logger.info(f"Security analysis completed. Found {len(secrets)} potential secrets")
            return result
            
        except Exception as e:
            logger.error(f"Error in security analysis: {e}")
            return {"error": f"Security analysis failed: {str(e)}"}
    
    def _check_security_files(self, repo_path: str) -> Dict[str, bool]:
        """Check for presence of security-related files."""
        import os
        
        security_files = {
            ".github/workflows/": False,
            ".gitignore": False,
            "LICENSE": False,
            "SECURITY.md": False,
            ".env.example": False,
            "docker-compose.yml": False,
            "Dockerfile": False,
            "requirements.txt": False,
            "package.json": False,
            "Cargo.toml": False,
            "pom.xml": False,
            "build.gradle": False
        }
        
        for root, dirs, files in os.walk(repo_path):
            # Skip .git directory
            if '.git' in dirs:
                dirs.remove('.git')
            
            # Check for GitHub workflows
            if ".github" in root and "workflows" in root:
                security_files[".github/workflows/"] = True
            
            # Check files
            for file in files:
                if file in security_files:
                    security_files[file] = True
        
        return security_files
    
    def _analyze_code_patterns(self, repo_path: str) -> Dict[str, Any]:
        """Analyze code patterns for security issues."""
        import os
        import re
        
        patterns = {
            "hardcoded_urls": [],
            "debug_statements": [],
            "sql_injection_risks": [],
            "eval_usage": [],
            "shell_execution": []
        }
        
        # Regex patterns
        regex_patterns = {
            "hardcoded_urls": [
                r'https?://[^\s"\'`]+',
                r'ftp://[^\s"\'`]+',
                r'ssh://[^\s"\'`]+'
            ],
            "debug_statements": [
                r'console\.log\s*\(',
                r'print\s*\(',
                r'debugger;',
                r'alert\s*\('
            ],
            "sql_injection_risks": [
                r'execute\s*\(\s*["\'].*\+.*["\']',
                r'query\s*\(\s*["\'].*\+.*["\']',
                r'sprintf\s*\([^)]*\%s.*\+'
            ],
            "eval_usage": [
                r'eval\s*\(',
                r'exec\s*\(',
                r'system\s*\(',
                r'subprocess\.call\s*\('
            ],
            "shell_execution": [
                r'os\.system\s*\(',
                r'subprocess\.run\s*\(',
                r'child_process\.exec\s*\(',
                r'Runtime\.getRuntime\(\)\.exec'
            ]
        }
        
        # File extensions to analyze
        code_extensions = {'.py', '.js', '.ts', '.java', '.cpp', '.c', '.php', '.rb', '.go', '.rs'}
        
        for root, dirs, files in os.walk(repo_path):
            # Skip common non-source directories
            skip_dirs = {'.git', 'node_modules', '__pycache__', 'target', 'build', 'dist'}
            dirs[:] = [d for d in dirs if d not in skip_dirs]
            
            for file in files:
                if any(file.endswith(ext) for ext in code_extensions):
                    file_path = os.path.join(root, file)
                    
                    try:
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                            lines = content.split('\n')
                            
                            for pattern_type, pattern_list in regex_patterns.items():
                                for pattern in pattern_list:
                                    matches = re.finditer(pattern, content)
                                    for match in matches:
                                        line_num = content[:match.start()].count('\n') + 1
                                        line_content = lines[line_num - 1].strip() if line_num <= len(lines) else ""
                                        
                                        patterns[pattern_type].append({
                                            "file": os.path.relpath(file_path, repo_path),
                                            "line": line_num,
                                            "content": line_content[:100] + "..." if len(line_content) > 100 else line_content,
                                            "match": match.group()[:50] + "..." if len(match.group()) > 50 else match.group()
                                        })
                    
                    except (UnicodeDecodeError, PermissionError):
                        continue
        
        return patterns
    
    def _calculate_security_score(self, secrets: List, dependencies: Dict, 
                                 security_files: Dict[str, bool]) -> float:
        """Calculate security score (0-100, higher is better)."""
        score = 100
        
        # Deduct points for secrets found
        secrets_penalty = min(len(secrets) * 10, 50)  # Max 50 points deduction
        score -= secrets_penalty
        
        # Deduct points for missing security files
        missing_files = sum(1 for present in security_files.values() if not present)
        files_penalty = min(missing_files * 2, 20)  # Max 20 points deduction
        score -= files_penalty
        
        # Bonus points for having security measures
        if security_files.get(".gitignore"):
            score += 5
        if security_files.get("LICENSE"):
            score += 3
        if security_files.get("SECURITY.md"):
            score += 10
        
        return max(score, 0)
    
    def _get_risk_level(self, security_score: float) -> str:
        """Determine risk level based on security score."""
        if security_score >= 80:
            return "low"
        elif security_score >= 60:
            return "medium"
        elif security_score >= 40:
            return "high"
        else:
            return "critical"
    
    def _generate_recommendations(self, secrets: List, dependencies: Dict, 
                                  security_files: Dict[str, bool]) -> List[str]:
        """Generate security recommendations."""
        recommendations = []
        
        if secrets:
            recommendations.append(f"Remove {len(secrets)} potential secrets from the repository")
        
        if not security_files.get(".gitignore"):
            recommendations.append("Add a .gitignore file to prevent sensitive files from being committed")
        
        if not security_files.get("LICENSE"):
            recommendations.append("Add a LICENSE file to clarify usage terms")
        
        if not security_files.get("SECURITY.md"):
            recommendations.append("Add a SECURITY.md file to document security policies")
        
        # Check for dependency issues
        total_deps = sum(len(deps) for deps in dependencies.values())
        if total_deps > 50:
            recommendations.append("Consider reducing the number of dependencies to minimize attack surface")
        
        if not dependencies:
            recommendations.append("Regularly update dependencies to patch security vulnerabilities")
        
        return recommendations
