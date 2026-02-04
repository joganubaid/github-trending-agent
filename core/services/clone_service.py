"""
Clone service for repository operations.
"""

import time
import logging
import subprocess
import shutil
from pathlib import Path
from typing import Optional

from core.models.response import AgentResponse, ErrorCode
from utils.validation import validate_github_url, validate_repo_name, sanitize_path_component

logger = logging.getLogger(__name__)


class CloneService:
    """Service for cloning and managing repositories."""
    
    def __init__(self, workspace: Path):
        """
        Initialize the clone service.
        
        Args:
            workspace: Base directory for cloning repositories
        """
        self.workspace = Path(workspace)
        self.workspace.mkdir(parents=True, exist_ok=True)
    
    def get_repo_path(self, repo_name: str) -> Path:
        """
        Get the path where a repository would be cloned.
        
        Args:
            repo_name: Repository name (owner/repo format)
            
        Returns:
            Path to repository directory
        """
        safe_name = sanitize_path_component(repo_name)
        return self.workspace / safe_name
    
    def clone(self, repo_url: str, repo_name: str, force: bool = False, timeout: int = 300) -> AgentResponse:
        """
        Clone a repository (idempotent operation).
        
        Args:
            repo_url: GitHub repository URL
            repo_name: Repository name (owner/repo format)
            force: If True, remove existing repo and clone fresh
            timeout: Clone timeout in seconds
            
        Returns:
            AgentResponse with clone status
        """
        start_time = time.time()
        
        # Validate URL and repo name
        if not validate_github_url(repo_url):
            return AgentResponse.error(
                code=ErrorCode.INVALID_URL,
                message=f"Invalid GitHub URL: {repo_url}",
                duration_ms=int((time.time() - start_time) * 1000)
            )
        
        if not validate_repo_name(repo_name):
            return AgentResponse.error(
                code=ErrorCode.INVALID_INPUT,
                message=f"Invalid repository name: {repo_name}",
                duration_ms=int((time.time() - start_time) * 1000)
            )
        
        repo_path = self.get_repo_path(repo_name)
        
        # Check if already exists
        if repo_path.exists() and not force:
            duration_ms = int((time.time() - start_time) * 1000)
            return AgentResponse.ok(
                data={
                    'action': 'already_exists',
                    'repo_name': repo_name,
                    'repo_path': str(repo_path),
                    'message': f'Repository already exists at {repo_path}'
                },
                duration_ms=duration_ms
            )
        
        # Remove if exists and force=True
        if repo_path.exists():
            try:
                shutil.rmtree(repo_path)
                logger.info(f"Removed existing repository at {repo_path}")
            except Exception as e:
                return AgentResponse.error(
                    code=ErrorCode.OPERATION_FAILED,
                    message=f"Failed to remove existing repository: {str(e)}",
                    duration_ms=int((time.time() - start_time) * 1000)
                )
        
        # Clone the repository
        logger.info(f"Cloning {repo_name} from {repo_url}...")
        try:
            result = subprocess.run(
                ['git', 'clone', repo_url, str(repo_path)],
                check=True,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            duration_ms = int((time.time() - start_time) * 1000)
            
            return AgentResponse.ok(
                data={
                    'action': 'cloned',
                    'repo_name': repo_name,
                    'repo_path': str(repo_path),
                    'message': f'Successfully cloned {repo_name}'
                },
                duration_ms=duration_ms
            )
        
        except subprocess.TimeoutExpired:
            return AgentResponse.error(
                code=ErrorCode.TIMEOUT,
                message=f"Clone timeout after {timeout} seconds",
                duration_ms=int((time.time() - start_time) * 1000)
            )
        
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to clone {repo_name}: {e.stderr}")
            return AgentResponse.error(
                code=ErrorCode.CLONE_FAILED,
                message=f"Git clone failed: {e.stderr}",
                duration_ms=int((time.time() - start_time) * 1000)
            )
        
        except Exception as e:
            logger.error(f"Unexpected error cloning {repo_name}: {e}", exc_info=True)
            return AgentResponse.error(
                code=ErrorCode.OPERATION_FAILED,
                message=f"Failed to clone repository: {str(e)}",
                duration_ms=int((time.time() - start_time) * 1000)
            )
    
    def delete(self, repo_name: str) -> AgentResponse:
        """
        Delete a cloned repository.
        
        Args:
            repo_name: Repository name (owner/repo format)
            
        Returns:
            AgentResponse with deletion status
        """
        start_time = time.time()
        
        repo_path = self.get_repo_path(repo_name)
        
        if not repo_path.exists():
            return AgentResponse.error(
                code=ErrorCode.NOT_FOUND,
                message=f"Repository not found at {repo_path}",
                duration_ms=int((time.time() - start_time) * 1000)
            )
        
        try:
            shutil.rmtree(repo_path)
            duration_ms = int((time.time() - start_time) * 1000)
            
            return AgentResponse.ok(
                data={
                    'action': 'deleted',
                    'repo_name': repo_name,
                    'repo_path': str(repo_path),
                    'message': f'Successfully deleted {repo_name}'
                },
                duration_ms=duration_ms
            )
        
        except Exception as e:
            logger.error(f"Failed to delete {repo_name}: {e}", exc_info=True)
            return AgentResponse.error(
                code=ErrorCode.OPERATION_FAILED,
                message=f"Failed to delete repository: {str(e)}",
                duration_ms=int((time.time() - start_time) * 1000)
            )
