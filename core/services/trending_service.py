"""
Trending service for fetching trending repositories.
"""

import time
import logging
from typing import List, Optional

from core.models.response import AgentResponse, ErrorCode
from core.models.repo import Repository
from fetch_trending import TrendingFetcher

logger = logging.getLogger(__name__)


class TrendingService:
    """Service for fetching trending repositories."""
    
    def __init__(self, language: Optional[str] = None, since: str = 'daily'):
        """
        Initialize the trending service.
        
        Args:
            language: Programming language filter
            since: Time period (daily, weekly, monthly)
        """
        self.language = language
        self.since = since
    
    def fetch(self, keywords: Optional[List[str]] = None, limit: Optional[int] = None) -> AgentResponse:
        """
        Fetch trending repositories.
        
        Args:
            keywords: Keywords to filter repositories
            limit: Maximum number of repositories to return
            
        Returns:
            AgentResponse with repository data
        """
        start_time = time.time()
        
        try:
            fetcher = TrendingFetcher(language=self.language, since=self.since)
            repos_data = fetcher.fetch_trending(keywords=keywords)
            
            if not repos_data:
                return AgentResponse.error(
                    code=ErrorCode.NOT_FOUND,
                    message="No trending repositories found",
                    duration_ms=int((time.time() - start_time) * 1000)
                )
            
            # Convert to Repository objects
            repositories = []
            for repo_data in repos_data:
                repo = Repository(
                    name=repo_data['name'],
                    url=repo_data['url'],
                    description=repo_data.get('description', ''),
                    language=repo_data.get('language'),
                    stars_today=repo_data.get('stars_today'),
                    fetched_at=repo_data.get('fetched_at')
                )
                repositories.append(repo)
            
            # Apply limit if specified
            if limit:
                repositories = repositories[:limit]
            
            duration_ms = int((time.time() - start_time) * 1000)
            
            return AgentResponse.ok(
                data={
                    'repos': [r.to_dict() for r in repositories],
                    'count': len(repositories),
                    'language': self.language,
                    'since': self.since,
                    'keywords': keywords
                },
                duration_ms=duration_ms
            )
        
        except Exception as e:
            logger.error(f"Error fetching trending repos: {e}", exc_info=True)
            return AgentResponse.error(
                code=ErrorCode.NETWORK_ERROR,
                message=f"Failed to fetch trending repositories: {str(e)}",
                duration_ms=int((time.time() - start_time) * 1000)
            )
