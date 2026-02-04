"""Storage service for database operations with AgentResponse"""
import time
from typing import Optional, List, Dict, Any
from ..models.response import AgentResponse, ErrorCode
from ..storage.database import Database
from ..storage.repository import RepositoryStore

class StorageService:
    """Service for data persistence with structured responses"""
    
    def __init__(self, db_path: str = None):
        self.db = Database(db_path)
        self.store = RepositoryStore(self.db)
    
    def save_trending_repos(self, repos: List[Dict], period: str = 'daily') -> AgentResponse:
        """Save trending repos to database"""
        start_time = time.time()
        
        try:
            saved_count = 0
            for i, repo in enumerate(repos):
                repo_id = self.store.upsert_repo(repo)
                self.store.add_trending_entry(repo_id, period, rank=i+1, 
                                              stars_today=repo.get('stars_today'))
                saved_count += 1
            
            duration_ms = int((time.time() - start_time) * 1000)
            return AgentResponse.ok(
                data={'saved_count': saved_count, 'period': period},
                duration_ms=duration_ms
            )
        except Exception as e:
            return AgentResponse.error(ErrorCode.OPERATION_FAILED, str(e))
    
    def get_trending(self, period: str = 'daily', limit: int = 25) -> AgentResponse:
        """Get trending repos from database"""
        start_time = time.time()
        
        try:
            repos = self.store.get_trending_repos(period, limit)
            duration_ms = int((time.time() - start_time) * 1000)
            
            return AgentResponse.ok(
                data={'repos': repos, 'count': len(repos), 'period': period},
                duration_ms=duration_ms,
                cache_hit=True
            )
        except Exception as e:
            return AgentResponse.error(ErrorCode.OPERATION_FAILED, str(e))
    
    def save_processing_result(self, repo_name: str, status: str, 
                               project_type: str = None, **kwargs) -> AgentResponse:
        """Save processing result"""
        start_time = time.time()
        
        try:
            repo = self.store.get_repo_by_name(repo_name)
            if not repo:
                return AgentResponse.error(ErrorCode.NOT_FOUND, f"Repository {repo_name} not found")
            
            self.store.save_processing_result(
                repo_id=repo['id'],
                status=status,
                project_type=project_type,
                **kwargs
            )
            
            duration_ms = int((time.time() - start_time) * 1000)
            return AgentResponse.ok(
                data={'repo': repo_name, 'status': status},
                duration_ms=duration_ms
            )
        except Exception as e:
            return AgentResponse.error(ErrorCode.OPERATION_FAILED, str(e))
    
    def get_statistics(self) -> AgentResponse:
        """Get database statistics"""
        start_time = time.time()
        
        try:
            stats = self.store.get_statistics()
            duration_ms = int((time.time() - start_time) * 1000)
            
            return AgentResponse.ok(data=stats, duration_ms=duration_ms)
        except Exception as e:
            return AgentResponse.error(ErrorCode.OPERATION_FAILED, str(e))
    
    def search(self, query: str, limit: int = 20) -> AgentResponse:
        """Search repositories"""
        start_time = time.time()
        
        try:
            repos = self.store.search_repos(query, limit)
            duration_ms = int((time.time() - start_time) * 1000)
            
            return AgentResponse.ok(
                data={'repos': repos, 'count': len(repos), 'query': query},
                duration_ms=duration_ms
            )
        except Exception as e:
            return AgentResponse.error(ErrorCode.OPERATION_FAILED, str(e))
