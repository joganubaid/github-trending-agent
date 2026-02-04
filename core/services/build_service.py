"""
Build service for project detection and building.
"""

import sys
import time
import logging
import subprocess
from pathlib import Path
from typing import Dict, List, Optional

from core.models.response import AgentResponse, ErrorCode
from utils.platform import get_pip_path

logger = logging.getLogger(__name__)


class BuildService:
    """Service for detecting and building projects."""
    
    def __init__(self):
        """Initialize the build service."""
        self.available_tools = self._detect_tools()
    
    def _detect_tools(self) -> List[str]:
        """
        Detect which build tools are available on the system.
        
        Returns:
            List of available tool names
        """
        tools = []
        tool_checks = {
            'npm': ['npm', '--version'],
            'docker': ['docker', '--version'],
            'cargo': ['cargo', '--version'],
            'go': ['go', 'version'],
        }
        
        for tool, cmd in tool_checks.items():
            try:
                subprocess.run(cmd, capture_output=True, timeout=10, check=False)
                tools.append(tool)
            except (subprocess.SubprocessError, FileNotFoundError, OSError):
                pass
            except Exception:
                pass
        
        return tools
    
    def get_available_tools(self) -> AgentResponse:
        """
        Get list of available build tools.
        
        Returns:
            AgentResponse with available tools
        """
        return AgentResponse.ok(
            data={
                'tools': self.available_tools,
                'python': True,  # Python is always available
            }
        )
    
    def detect_project_type(self, repo_path: Path) -> AgentResponse:
        """
        Detect the project type based on files present.
        
        Args:
            repo_path: Path to repository
            
        Returns:
            AgentResponse with project type information
        """
        start_time = time.time()
        
        if not repo_path.exists():
            return AgentResponse.error(
                code=ErrorCode.NOT_FOUND,
                message=f"Repository path not found: {repo_path}",
                duration_ms=int((time.time() - start_time) * 1000)
            )
        
        try:
            files = {f.name for f in repo_path.iterdir() if f.is_file()}
            
            project_info = {
                'type': 'unknown',
                'setup_files': [],
                'has_docker': False
            }
            
            # Check for Docker
            if 'Dockerfile' in files or 'docker-compose.yml' in files:
                project_info['has_docker'] = True
                project_info['type'] = 'docker'
            
            # Check for Node.js
            if 'package.json' in files:
                project_info['type'] = 'nodejs'
                project_info['setup_files'].append('package.json')
            
            # Check for Python
            python_files = ['requirements.txt', 'pyproject.toml', 'setup.py']
            found_python = [f for f in python_files if f in files]
            if found_python:
                if project_info['type'] == 'unknown':
                    project_info['type'] = 'python'
                project_info['setup_files'].extend(found_python)
            
            # Check for Go
            if 'go.mod' in files:
                project_info['type'] = 'go'
                project_info['setup_files'].append('go.mod')
            
            # Check for Rust
            if 'Cargo.toml' in files:
                project_info['type'] = 'rust'
                project_info['setup_files'].append('Cargo.toml')
            
            duration_ms = int((time.time() - start_time) * 1000)
            
            return AgentResponse.ok(
                data=project_info,
                duration_ms=duration_ms
            )
        
        except Exception as e:
            logger.error(f"Error detecting project type: {e}", exc_info=True)
            return AgentResponse.error(
                code=ErrorCode.OPERATION_FAILED,
                message=f"Failed to detect project type: {str(e)}",
                duration_ms=int((time.time() - start_time) * 1000)
            )
    
    def build(self, repo_path: Path, project_type: str, timeout: int = 300) -> AgentResponse:
        """
        Build a project based on its type.
        
        Args:
            repo_path: Path to repository
            project_type: Type of project (nodejs, python, go, rust, docker)
            timeout: Build timeout in seconds
            
        Returns:
            AgentResponse with build status
        """
        start_time = time.time()
        
        if not repo_path.exists():
            return AgentResponse.error(
                code=ErrorCode.NOT_FOUND,
                message=f"Repository path not found: {repo_path}",
                duration_ms=int((time.time() - start_time) * 1000)
            )
        
        try:
            result = {
                'success': False,
                'output': '',
                'skipped': False,
                'reason': None
            }
            
            # Docker build
            if project_type == 'docker':
                if 'docker' not in self.available_tools:
                    result['skipped'] = True
                    result['reason'] = 'Docker not installed'
                    return AgentResponse.ok(data=result, duration_ms=int((time.time() - start_time) * 1000))
                
                if (repo_path / 'docker-compose.yml').exists():
                    cmd = ['docker-compose', 'up', '-d']
                else:
                    cmd = ['docker', 'build', '-t', 'test-repo', '.']
                
                proc = subprocess.run(
                    cmd, cwd=repo_path, capture_output=True,
                    text=True, timeout=timeout
                )
                result['output'] = proc.stdout + proc.stderr
                result['success'] = proc.returncode == 0
            
            # Node.js build
            elif project_type == 'nodejs':
                if 'npm' not in self.available_tools:
                    result['skipped'] = True
                    result['reason'] = 'npm not installed'
                    return AgentResponse.ok(data=result, duration_ms=int((time.time() - start_time) * 1000))
                
                proc = subprocess.run(
                    ['npm', 'install'], cwd=repo_path,
                    capture_output=True, text=True, timeout=timeout
                )
                result['output'] = proc.stdout + proc.stderr
                result['success'] = proc.returncode == 0
            
            # Python build
            elif project_type == 'python':
                # Create venv
                subprocess.run(
                    ['python', '-m', 'venv', 'venv'],
                    cwd=repo_path, timeout=timeout
                )
                
                # Install requirements if exists
                if (repo_path / 'requirements.txt').exists():
                    venv_path = repo_path / 'venv'
                    pip_cmd = str(get_pip_path(venv_path))
                    
                    proc = subprocess.run(
                        [pip_cmd, 'install', '-r', 'requirements.txt'],
                        cwd=repo_path, capture_output=True,
                        text=True, timeout=timeout
                    )
                    result['output'] = proc.stdout + proc.stderr
                    result['success'] = proc.returncode == 0
                else:
                    result['success'] = True
                    result['output'] = 'No requirements.txt found, venv created'
            
            # Go build
            elif project_type == 'go':
                if 'go' not in self.available_tools:
                    result['skipped'] = True
                    result['reason'] = 'Go not installed'
                    return AgentResponse.ok(data=result, duration_ms=int((time.time() - start_time) * 1000))
                
                proc = subprocess.run(
                    ['go', 'build'], cwd=repo_path,
                    capture_output=True, text=True, timeout=timeout
                )
                result['output'] = proc.stdout + proc.stderr
                result['success'] = proc.returncode == 0
            
            # Rust build
            elif project_type == 'rust':
                if 'cargo' not in self.available_tools:
                    result['skipped'] = True
                    result['reason'] = 'Rust not installed'
                    return AgentResponse.ok(data=result, duration_ms=int((time.time() - start_time) * 1000))
                
                proc = subprocess.run(
                    ['cargo', 'build'], cwd=repo_path,
                    capture_output=True, text=True, timeout=timeout
                )
                result['output'] = proc.stdout + proc.stderr
                result['success'] = proc.returncode == 0
            
            # Unknown project type
            else:
                return AgentResponse.error(
                    code=ErrorCode.UNSUPPORTED_PROJECT_TYPE,
                    message=f"Unsupported project type: {project_type}",
                    duration_ms=int((time.time() - start_time) * 1000)
                )
            
            duration_ms = int((time.time() - start_time) * 1000)
            
            if result['success']:
                return AgentResponse.ok(data=result, duration_ms=duration_ms)
            elif result['skipped']:
                return AgentResponse.ok(data=result, duration_ms=duration_ms)
            else:
                return AgentResponse.error(
                    code=ErrorCode.BUILD_FAILED,
                    message=f"Build failed for {project_type} project",
                    duration_ms=duration_ms
                )
        
        except subprocess.TimeoutExpired:
            return AgentResponse.error(
                code=ErrorCode.TIMEOUT,
                message=f"Build timeout after {timeout} seconds",
                duration_ms=int((time.time() - start_time) * 1000)
            )
        
        except Exception as e:
            logger.error(f"Build error: {e}", exc_info=True)
            return AgentResponse.error(
                code=ErrorCode.BUILD_FAILED,
                message=f"Build failed: {str(e)}",
                duration_ms=int((time.time() - start_time) * 1000)
            )
