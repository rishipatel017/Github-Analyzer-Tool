import os
import tempfile
import shutil
from typing import List, Dict, Any, Optional
from pathlib import Path
import git
from datetime import datetime, timedelta
import re
from app.utils.logger import setup_logger

logger = setup_logger(__name__)

class GitOperations:
    def __init__(self):
        self.temp_dir = None
    
    async def clone_repository(self, url: str, depth: int = 1) -> str:
        """Clone a repository to a temporary directory."""
        try:
            # Create temporary directory
            self.temp_dir = tempfile.mkdtemp(prefix="github_scan_")
            
            # Clone with shallow depth for speed
            repo = git.Repo.clone_from(
                url,
                self.temp_dir,
                depth=depth,
                single_branch=True
            )
            
            logger.info(f"Successfully cloned {url} to {self.temp_dir}")
            return self.temp_dir
            
        except git.exc.GitCommandError as e:
            logger.error(f"Failed to clone repository: {e}")
            if self.temp_dir and os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
            raise
        except Exception as e:
            logger.error(f"Unexpected error during clone: {e}")
            if self.temp_dir and os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
            raise
    
    def cleanup(self):
        """Clean up temporary directory."""
        if self.temp_dir and os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
            logger.info(f"Cleaned up temporary directory: {self.temp_dir}")
            self.temp_dir = None
    
    def get_file_tree(self, path: str, max_depth: int = 3) -> Dict[str, Any]:
        """Get file tree structure of the repository."""
        def build_tree(directory: Path, current_depth: int = 0) -> Dict[str, Any]:
            if current_depth >= max_depth:
                return {}
            
            tree = {}
            try:
                for item in directory.iterdir():
                    # Skip hidden files and directories
                    if item.name.startswith('.'):
                        continue
                    
                    if item.is_file():
                        tree[item.name] = {
                            "type": "file",
                            "size": item.stat().st_size,
                            "extension": item.suffix.lower()
                        }
                    elif item.is_dir():
                        subtree = build_tree(item, current_depth + 1)
                        if subtree:  # Only include non-empty directories
                            tree[item.name] = {
                                "type": "directory",
                                "children": subtree
                            }
            except PermissionError:
                pass
            
            return tree
        
        return build_tree(Path(path))
    
    def get_repository_stats(self, path: str) -> Dict[str, Any]:
        """Get basic repository statistics."""
        try:
            repo = git.Repo(path)
            
            # Get commit history
            commits = list(repo.iter_commits(max_count=1000))
            
            # Get all branches
            branches = [branch.name for branch in repo.branches]
            
            # Get remotes
            remotes = [remote.name for remote in repo.remotes]
            
            # Get total lines of code (approximate)
            total_lines = 0
            file_extensions = {}
            
            for root, dirs, files in os.walk(path):
                # Skip .git directory
                if '.git' in dirs:
                    dirs.remove('.git')
                
                for file in files:
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            lines = sum(1 for _ in f)
                            total_lines += lines
                            
                            ext = Path(file).suffix.lower()
                            file_extensions[ext] = file_extensions.get(ext, 0) + 1
                    except (UnicodeDecodeError, PermissionError):
                        continue
            
            return {
                "total_commits": len(commits),
                "total_branches": len(branches),
                "total_remotes": len(remotes),
                "total_lines": total_lines,
                "file_extensions": file_extensions,
                "first_commit": commits[-1].committed_datetime.isoformat() if commits else None,
                "last_commit": commits[0].committed_datetime.isoformat() if commits else None,
                "active_days": (commits[0].committed_datetime - commits[-1].committed_datetime).days if len(commits) > 1 else 0
            }
            
        except Exception as e:
            logger.error(f"Error getting repository stats: {e}")
            return {}
    
    def search_for_secrets(self, path: str) -> List[Dict[str, Any]]:
        """Search for potential secrets in the repository."""
        secret_patterns = [
            (r'(?i)(password|passwd|pwd)\s*[:=]\s*["\']?([^"\'\s]+)', "password"),
            (r'(?i)(api[_-]?key|apikey)\s*[:=]\s*["\']?([^"\'\s]+)', "api_key"),
            (r'(?i)(secret[_-]?key|secret)\s*[:=]\s*["\']?([^"\'\s]+)', "secret"),
            (r'(?i)(token|access[_-]?token)\s*[:=]\s*["\']?([^"\'\s]+)', "token"),
            (r'(?i)(private[_-]?key|privatekey)\s*[:=]\s*["\']?([^"\'\s]+)', "private_key"),
            (r'-----BEGIN [A-Z]+ KEY-----', "pem_key"),
            (r'[A-Za-z0-9+/]{32,}={0,2}', "base64_string"),  # Potential base64 encoded data
        ]
        
        secrets_found = []
        
        for root, dirs, files in os.walk(path):
            # Skip .git and common non-source directories
            if '.git' in dirs:
                dirs.remove('.git')
            if 'node_modules' in dirs:
                dirs.remove('node_modules')
            if '__pycache__' in dirs:
                dirs.remove('__pycache__')
            
            for file in files:
                file_path = os.path.join(root, file)
                
                # Skip binary files and very large files
                try:
                    file_size = os.path.getsize(file_path)
                    if file_size > 1024 * 1024:  # 1MB limit
                        continue
                    
                    # Try to read as text
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                        
                        for pattern, secret_type in secret_patterns:
                            matches = re.finditer(pattern, content)
                            for match in matches:
                                # Skip common false positives
                                if self._is_false_positive(match.group(), secret_type):
                                    continue
                                
                                secrets_found.append({
                                    "type": secret_type,
                                    "file": os.path.relpath(file_path, path),
                                    "line": content[:match.start()].count('\n') + 1,
                                    "match": match.group()[:50] + "..." if len(match.group()) > 50 else match.group()
                                })
                
                except (UnicodeDecodeError, PermissionError, OSError):
                    continue
        
        return secrets_found
    
    def _is_false_positive(self, match: str, secret_type: str) -> bool:
        """Filter out common false positives."""
        false_positives = [
            "password", "secret", "key", "token", "api",
            "your_password_here", "your_api_key_here",
            "example", "test", "demo", "sample",
            "localhost", "127.0.0.1", "0.0.0.0"
        ]
        
        match_lower = match.lower()
        return any(fp in match_lower for fp in false_positives)
    
    def analyze_dependencies(self, path: str) -> Dict[str, Any]:
        """Analyze project dependencies."""
        dependencies = {}
        
        # Look for common dependency files
        dependency_files = {
            "package.json": "npm",
            "requirements.txt": "pip",
            "Pipfile": "pipenv",
            "poetry.lock": "poetry",
            "Cargo.toml": "cargo",
            "pom.xml": "maven",
            "build.gradle": "gradle",
            "Gemfile": "bundler",
            "composer.json": "composer"
        }
        
        for file, manager in dependency_files.items():
            file_path = os.path.join(path, file)
            if os.path.exists(file_path):
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                        dependencies[manager] = self._parse_dependencies(content, manager)
                except Exception as e:
                    logger.warning(f"Failed to parse {file}: {e}")
        
        return dependencies
    
    def _parse_dependencies(self, content: str, manager: str) -> List[Dict[str, Any]]:
        """Parse dependencies from different package manager formats."""
        deps = []
        
        try:
            if manager == "npm":
                import json
                data = json.loads(content)
                for name, version in data.get("dependencies", {}).items():
                    deps.append({"name": name, "version": version, "manager": "npm"})
                for name, version in data.get("devDependencies", {}).items():
                    deps.append({"name": name, "version": version, "manager": "npm", "dev": True})
            
            elif manager == "pip":
                for line in content.split('\n'):
                    line = line.strip()
                    if line and not line.startswith('#'):
                        if '==' in line:
                            name, version = line.split('==', 1)
                            deps.append({"name": name.strip(), "version": version.strip(), "manager": "pip"})
                        elif '>=' in line:
                            name, version = line.split('>=', 1)
                            deps.append({"name": name.strip(), "version": f">={version.strip()}", "manager": "pip"})
                        else:
                            deps.append({"name": line, "version": "latest", "manager": "pip"})
        
        except Exception as e:
            logger.warning(f"Error parsing dependencies for {manager}: {e}")
        
        return deps
