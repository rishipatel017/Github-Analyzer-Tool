from abc import ABC, abstractmethod
from typing import Dict, Any

class BaseAnalyzer(ABC):
    """Base class for all repository analyzers."""
    
    @abstractmethod
    async def analyze(self, api_data: Dict[str, Any], repo_path: str) -> Dict[str, Any]:
        """
        Analyze repository data.
        
        Args:
            api_data: Data fetched from GitHub API
            repo_path: Local path to cloned repository
            
        Returns:
            Analysis results as a dictionary
        """
        pass
