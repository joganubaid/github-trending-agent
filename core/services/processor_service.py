"""
Processor service for orchestrating repository processing.
"""

import time
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any

from core.models.response import AgentResponse, ErrorCode
from core.models.state import RepoState, RepoStateTracker
from core.models.repo import ProcessedRepository
from core.services.trending_service import TrendingService
from core.services.clone_service import CloneService
from core.services.build_service import BuildService

logger = logging.getLogger(__name__)


class ProcessorService:
    """Main orchestrator for processing trending repositories."""
    
    def __init__(self, workspace: Path, timeout: int = 300, storage_service=None):
        """
        Initialize the processor service.
        
        Args:
            workspace: Workspace directory for cloning repos
            timeout: Timeout for operations in seconds
            storage_service: Optional storage service for database persistence
        """
        self.workspace = Path(workspace)
        self.timeout = timeout
        self.storage_service = storage_service
        
        # Initialize services
        self.clone_service = CloneService(workspace)
        self.build_service = BuildService()
        
        # Initialize state tracker
        self.state_tracker = RepoStateTracker()
    
    def get_state(self, repo_name: str) -> AgentResponse:
        """
        Get the current state of a repository.
        
        Args:
            repo_name: Repository name
            
        Returns:
            AgentResponse with state information
        """
        state = self.state_tracker.get_state(repo_name)
        history = self.state_tracker.get_history(repo_name)
        
        if state is None:
            return AgentResponse.error(
                code=ErrorCode.NOT_FOUND,
                message=f"Repository {repo_name} not tracked"
            )
        
        return AgentResponse.ok(
            data={
                'repo_name': repo_name,
                'current_state': state.value,
                'history': [h.to_dict() for h in history]
            }
        )
    
    def list_states(self) -> AgentResponse:
        """
        List all tracked repository states.
        
        Returns:
            AgentResponse with all states
        """
        all_states = self.state_tracker.get_all_states()
        
        # Group by state
        by_state = {}
        for repo_name, state in all_states.items():
            if state not in by_state:
                by_state[state] = []
            by_state[state].append(repo_name)
        
        return AgentResponse.ok(
            data={
                'total': len(all_states),
                'by_state': by_state,
                'all_states': all_states
            }
        )
    
    def process_trending(
        self,
        language: Optional[str] = None,
        since: str = 'daily',
        limit: Optional[int] = None,
        keywords: Optional[List[str]] = None,
        skip_existing: bool = True
    ) -> AgentResponse:
        """
        Process trending repositories.
        
        Args:
            language: Programming language filter
            since: Time period (daily, weekly, monthly)
            limit: Maximum number of repositories to process
            keywords: Keywords to filter repositories
            skip_existing: Skip repositories that have already been processed
            
        Returns:
            AgentResponse with processing results
        """
        start_time = time.time()
        
        # Track results
        processed_repos: List[ProcessedRepository] = []
        failed_repos: List[Dict[str, Any]] = []
        skipped_repos: List[str] = []
        
        try:
            # Fetch trending repositories
            trending_service = TrendingService(language=language, since=since)
            fetch_response = trending_service.fetch(keywords=keywords, limit=limit)
            
            if not fetch_response.success:
                return fetch_response
            
            repos_data = fetch_response.data['repos']
            
            # Save trending repos to database if storage service is available
            if self.storage_service:
                self.storage_service.save_trending_repos(repos_data, period=since)
            
            logger.info(f"Processing {len(repos_data)} trending repositories")
            
            # Process each repository
            for repo_data in repos_data:
                repo_name = repo_data['name']
                repo_url = repo_data['url']
                
                try:
                    # Track state
                    self.state_tracker.transition(repo_name, RepoState.PENDING)
                    
                    # Check if already processed
                    if skip_existing:
                        existing_state = self.state_tracker.get_state(repo_name)
                        if existing_state in [RepoState.BUILD_SUCCESS, RepoState.BUILD_FAILED, RepoState.SKIPPED]:
                            logger.info(f"Skipping {repo_name} - already processed")
                            skipped_repos.append(repo_name)
                            continue
                    
                    # Clone repository
                    self.state_tracker.transition(repo_name, RepoState.CLONING)
                    clone_response = self.clone_service.clone(
                        repo_url=repo_url,
                        repo_name=repo_name,
                        timeout=self.timeout
                    )
                    
                    if not clone_response.success:
                        self.state_tracker.transition(
                            repo_name,
                            RepoState.CLONE_FAILED,
                            details=clone_response.error_message
                        )
                        failed_repos.append({
                            'repo_name': repo_name,
                            'error': clone_response.error_message,
                            'stage': 'clone'
                        })
                        continue
                    
                    self.state_tracker.transition(repo_name, RepoState.CLONED)
                    
                    # Detect project type
                    self.state_tracker.transition(repo_name, RepoState.DETECTING)
                    repo_path = self.clone_service.get_repo_path(repo_name)
                    detect_response = self.build_service.detect_project_type(repo_path)
                    
                    if not detect_response.success:
                        self.state_tracker.transition(
                            repo_name,
                            RepoState.ERROR,
                            details=detect_response.error_message
                        )
                        failed_repos.append({
                            'repo_name': repo_name,
                            'error': detect_response.error_message,
                            'stage': 'detect'
                        })
                        continue
                    
                    project_info = detect_response.data
                    project_type = project_info['type']
                    has_docker = project_info['has_docker']
                    
                    # Build project
                    self.state_tracker.transition(repo_name, RepoState.BUILDING)
                    build_response = self.build_service.build(
                        repo_path=repo_path,
                        project_type=project_type,
                        timeout=self.timeout
                    )
                    
                    # Create processed repository
                    processed_repo = ProcessedRepository(
                        name=repo_name,
                        url=repo_url,
                        description=repo_data.get('description', ''),
                        language=repo_data.get('language'),
                        stars_today=repo_data.get('stars_today'),
                        fetched_at=repo_data.get('fetched_at'),
                        project_type=project_type,
                        has_docker=has_docker
                    )
                    
                    if build_response.success:
                        build_data = build_response.data
                        
                        if build_data.get('skipped'):
                            self.state_tracker.transition(
                                repo_name,
                                RepoState.SKIPPED,
                                details=build_data.get('reason')
                            )
                            processed_repo.state = RepoState.SKIPPED.value
                            processed_repo.setup_output = build_data.get('reason', '')
                        else:
                            self.state_tracker.transition(repo_name, RepoState.BUILD_SUCCESS)
                            processed_repo.state = RepoState.BUILD_SUCCESS.value
                            processed_repo.setup_output = build_data.get('output', '')[:500]
                    else:
                        self.state_tracker.transition(
                            repo_name,
                            RepoState.BUILD_FAILED,
                            details=build_response.error_message
                        )
                        processed_repo.state = RepoState.BUILD_FAILED.value
                        processed_repo.errors.append(build_response.error_message)
                    
                    processed_repos.append(processed_repo)
                    
                    # Save to database if storage service is available
                    if self.storage_service:
                        status_map = {
                            RepoState.BUILD_SUCCESS.value: 'success',
                            RepoState.BUILD_FAILED.value: 'failed',
                            RepoState.SKIPPED.value: 'skipped'
                        }
                        self.storage_service.save_processing_result(
                            repo_name=repo_name,
                            status=status_map.get(processed_repo.state, 'unknown'),
                            project_type=project_type,
                            has_docker=has_docker,
                            setup_output=processed_repo.setup_output,
                            errors=processed_repo.errors
                        )
                
                except Exception as e:
                    logger.error(f"Error processing {repo_name}: {e}", exc_info=True)
                    self.state_tracker.transition(
                        repo_name,
                        RepoState.ERROR,
                        details=str(e)
                    )
                    failed_repos.append({
                        'repo_name': repo_name,
                        'error': str(e),
                        'stage': 'unknown'
                    })
            
            duration_ms = int((time.time() - start_time) * 1000)
            
            # Build summary
            summary = {
                'total_fetched': len(repos_data),
                'processed': len(processed_repos),
                'failed': len(failed_repos),
                'skipped': len(skipped_repos),
                'successful': len([r for r in processed_repos if r.state == RepoState.BUILD_SUCCESS.value]),
                'build_failed': len([r for r in processed_repos if r.state == RepoState.BUILD_FAILED.value])
            }
            
            return AgentResponse.ok(
                data={
                    'processed': [r.to_dict() for r in processed_repos],
                    'failed': failed_repos,
                    'skipped': skipped_repos,
                    'summary': summary
                },
                duration_ms=duration_ms
            )
        
        except Exception as e:
            logger.error(f"Error in process_trending: {e}", exc_info=True)
            return AgentResponse.error(
                code=ErrorCode.OPERATION_FAILED,
                message=f"Failed to process trending repositories: {str(e)}",
                duration_ms=int((time.time() - start_time) * 1000)
            )
