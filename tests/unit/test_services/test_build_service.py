"""
Unit tests for BuildService.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import subprocess
from pathlib import Path

from core.services.build_service import BuildService
from core.models.response import AgentResponse, ErrorCode


class TestBuildService:
    """Test BuildService functionality."""
    
    def test_detects_nodejs_project(self, temp_dir):
        """Test detects Node.js project (package.json)."""
        service = BuildService()
        
        # Create a Node.js project structure
        project_dir = temp_dir / 'nodejs-project'
        project_dir.mkdir()
        (project_dir / 'package.json').write_text('{"name": "test"}')
        
        response = service.detect_project_type(project_dir)
        
        assert response.success is True
        assert response.data['type'] == 'nodejs'
        assert 'package.json' in response.data['setup_files']
    
    def test_detects_python_project_requirements(self, temp_dir):
        """Test detects Python project (requirements.txt)."""
        service = BuildService()
        
        project_dir = temp_dir / 'python-project'
        project_dir.mkdir()
        (project_dir / 'requirements.txt').write_text('flask==2.0.0')
        
        response = service.detect_project_type(project_dir)
        
        assert response.success is True
        assert response.data['type'] == 'python'
        assert 'requirements.txt' in response.data['setup_files']
    
    def test_detects_python_project_setup_py(self, temp_dir):
        """Test detects Python project (setup.py)."""
        service = BuildService()
        
        project_dir = temp_dir / 'python-project'
        project_dir.mkdir()
        (project_dir / 'setup.py').write_text('from setuptools import setup')
        
        response = service.detect_project_type(project_dir)
        
        assert response.success is True
        assert response.data['type'] == 'python'
        assert 'setup.py' in response.data['setup_files']
    
    def test_detects_python_project_pyproject_toml(self, temp_dir):
        """Test detects Python project (pyproject.toml)."""
        service = BuildService()
        
        project_dir = temp_dir / 'python-project'
        project_dir.mkdir()
        (project_dir / 'pyproject.toml').write_text('[tool.poetry]')
        
        response = service.detect_project_type(project_dir)
        
        assert response.success is True
        assert response.data['type'] == 'python'
        assert 'pyproject.toml' in response.data['setup_files']
    
    def test_detects_docker_project_dockerfile(self, temp_dir):
        """Test detects Docker project (Dockerfile)."""
        service = BuildService()
        
        project_dir = temp_dir / 'docker-project'
        project_dir.mkdir()
        (project_dir / 'Dockerfile').write_text('FROM node:14')
        
        response = service.detect_project_type(project_dir)
        
        assert response.success is True
        assert response.data['type'] == 'docker'
        assert response.data['has_docker'] is True
    
    def test_detects_docker_project_docker_compose(self, temp_dir):
        """Test detects Docker project (docker-compose.yml)."""
        service = BuildService()
        
        project_dir = temp_dir / 'docker-project'
        project_dir.mkdir()
        (project_dir / 'docker-compose.yml').write_text('version: "3"')
        
        response = service.detect_project_type(project_dir)
        
        assert response.success is True
        assert response.data['type'] == 'docker'
        assert response.data['has_docker'] is True
    
    def test_detects_go_project(self, temp_dir):
        """Test detects Go project (go.mod)."""
        service = BuildService()
        
        project_dir = temp_dir / 'go-project'
        project_dir.mkdir()
        (project_dir / 'go.mod').write_text('module example.com/myapp')
        
        response = service.detect_project_type(project_dir)
        
        assert response.success is True
        assert response.data['type'] == 'go'
        assert 'go.mod' in response.data['setup_files']
    
    def test_detects_rust_project(self, temp_dir):
        """Test detects Rust project (Cargo.toml)."""
        service = BuildService()
        
        project_dir = temp_dir / 'rust-project'
        project_dir.mkdir()
        (project_dir / 'Cargo.toml').write_text('[package]')
        
        response = service.detect_project_type(project_dir)
        
        assert response.success is True
        assert response.data['type'] == 'rust'
        assert 'Cargo.toml' in response.data['setup_files']
    
    def test_returns_unknown_for_unrecognized_projects(self, temp_dir):
        """Test returns unknown for unrecognized projects."""
        service = BuildService()
        
        project_dir = temp_dir / 'unknown-project'
        project_dir.mkdir()
        (project_dir / 'README.md').write_text('# Test Project')
        
        response = service.detect_project_type(project_dir)
        
        assert response.success is True
        assert response.data['type'] == 'unknown'
        assert response.data['has_docker'] is False
        assert response.data['setup_files'] == []
    
    def test_multi_type_projects_detected(self, temp_dir):
        """Test multi-type projects are detected."""
        service = BuildService()
        
        project_dir = temp_dir / 'multi-project'
        project_dir.mkdir()
        (project_dir / 'package.json').write_text('{"name": "test"}')
        (project_dir / 'Dockerfile').write_text('FROM node:14')
        
        response = service.detect_project_type(project_dir)
        
        assert response.success is True
        # Should detect as nodejs (first match)
        assert response.data['type'] == 'nodejs'
        assert response.data['has_docker'] is True
        assert 'package.json' in response.data['setup_files']
    
    def test_build_failure_returns_build_failed_error(self, temp_dir):
        """Test build failure returns BUILD_FAILED error."""
        service = BuildService()
        
        project_dir = temp_dir / 'nodejs-project'
        project_dir.mkdir()
        (project_dir / 'package.json').write_text('{"name": "test"}')
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=1,
                stdout='',
                stderr='npm ERR! Install failed'
            )
            
            response = service.build(project_dir, 'nodejs')
        
        assert response.success is False
        assert response.error_code == ErrorCode.BUILD_FAILED
    
    def test_unsupported_type_returns_unsupported_project_type_error(self, temp_dir):
        """Test unsupported type returns UNSUPPORTED_PROJECT_TYPE error."""
        service = BuildService()
        
        project_dir = temp_dir / 'project'
        project_dir.mkdir()
        
        response = service.build(project_dir, 'fortran')
        
        assert response.success is False
        assert response.error_code == ErrorCode.UNSUPPORTED_PROJECT_TYPE
        assert 'Unsupported project type' in response.error_message
    
    def test_get_available_tools_returns_list_of_tools(self):
        """Test get_available_tools returns list of tools."""
        service = BuildService()
        
        response = service.get_available_tools()
        
        assert response.success is True
        assert 'tools' in response.data
        assert isinstance(response.data['tools'], list)
        assert response.data['python'] is True
    
    def test_detect_nonexistent_path_returns_not_found(self, temp_dir):
        """Test detect on nonexistent path returns NOT_FOUND."""
        service = BuildService()
        
        nonexistent = temp_dir / 'does-not-exist'
        response = service.detect_project_type(nonexistent)
        
        assert response.success is False
        assert response.error_code == ErrorCode.NOT_FOUND
        assert 'not found' in response.error_message
    
    def test_build_nonexistent_path_returns_not_found(self, temp_dir):
        """Test build on nonexistent path returns NOT_FOUND."""
        service = BuildService()
        
        nonexistent = temp_dir / 'does-not-exist'
        response = service.build(nonexistent, 'nodejs')
        
        assert response.success is False
        assert response.error_code == ErrorCode.NOT_FOUND
        assert 'not found' in response.error_message
    
    def test_nodejs_build_success(self, temp_dir):
        """Test successful Node.js build."""
        service = BuildService()
        
        project_dir = temp_dir / 'nodejs-project'
        project_dir.mkdir()
        (project_dir / 'package.json').write_text('{"name": "test"}')
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout='added 42 packages',
                stderr=''
            )
            
            response = service.build(project_dir, 'nodejs')
        
        assert response.success is True
        assert response.data['success'] is True
        assert 'added 42 packages' in response.data['output']
        mock_run.assert_called_once()
        assert mock_run.call_args[0][0] == ['npm', 'install']
    
    def test_python_build_success_with_requirements(self, temp_dir):
        """Test successful Python build with requirements.txt."""
        service = BuildService()
        
        project_dir = temp_dir / 'python-project'
        project_dir.mkdir()
        (project_dir / 'requirements.txt').write_text('flask==2.0.0')
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout='Successfully installed flask',
                stderr=''
            )
            
            response = service.build(project_dir, 'python')
        
        assert response.success is True
        assert response.data['success'] is True
    
    def test_python_build_success_without_requirements(self, temp_dir):
        """Test successful Python build without requirements.txt."""
        service = BuildService()
        
        project_dir = temp_dir / 'python-project'
        project_dir.mkdir()
        (project_dir / 'setup.py').write_text('from setuptools import setup')
        
        with patch('subprocess.run') as mock_run:
            # First call creates venv
            mock_run.return_value = Mock(returncode=0, stdout='', stderr='')
            
            response = service.build(project_dir, 'python')
        
        assert response.success is True
        assert response.data['success'] is True
        assert 'No requirements.txt found' in response.data['output']
    
    def test_go_build_success(self, temp_dir):
        """Test successful Go build."""
        service = BuildService()
        
        project_dir = temp_dir / 'go-project'
        project_dir.mkdir()
        (project_dir / 'go.mod').write_text('module test')
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout='',
                stderr=''
            )
            
            response = service.build(project_dir, 'go')
        
        assert response.success is True
        assert response.data['success'] is True
    
    def test_rust_build_success(self, temp_dir):
        """Test successful Rust build."""
        service = BuildService()
        
        project_dir = temp_dir / 'rust-project'
        project_dir.mkdir()
        (project_dir / 'Cargo.toml').write_text('[package]')
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout='Compiling test',
                stderr=''
            )
            
            response = service.build(project_dir, 'rust')
        
        assert response.success is True
        assert response.data['success'] is True
    
    def test_docker_build_with_dockerfile(self, temp_dir):
        """Test Docker build with Dockerfile."""
        service = BuildService()
        
        project_dir = temp_dir / 'docker-project'
        project_dir.mkdir()
        (project_dir / 'Dockerfile').write_text('FROM node:14')
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout='Successfully built',
                stderr=''
            )
            
            response = service.build(project_dir, 'docker')
        
        # Build may succeed or be skipped if docker not available
        assert response.success is True
        if not response.data.get('skipped'):
            assert response.data['success'] is True
    
    def test_docker_build_with_compose(self, temp_dir):
        """Test Docker build with docker-compose.yml."""
        service = BuildService()
        
        project_dir = temp_dir / 'docker-project'
        project_dir.mkdir()
        (project_dir / 'docker-compose.yml').write_text('version: "3"')
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout='Creating containers',
                stderr=''
            )
            
            response = service.build(project_dir, 'docker')
        
        # May be skipped if docker not installed
        assert response.success is True
    
    def test_build_skipped_when_tool_not_available(self, temp_dir):
        """Test build is skipped when required tool not available."""
        service = BuildService()
        service.available_tools = []  # Simulate no tools available
        
        project_dir = temp_dir / 'go-project'
        project_dir.mkdir()
        
        response = service.build(project_dir, 'go')
        
        assert response.success is True
        assert response.data['skipped'] is True
        assert 'Go not installed' in response.data['reason']
    
    def test_build_timeout_returns_timeout_error(self, temp_dir):
        """Test build timeout returns TIMEOUT error."""
        service = BuildService()
        
        project_dir = temp_dir / 'nodejs-project'
        project_dir.mkdir()
        
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.TimeoutExpired(
                cmd=['npm', 'install'],
                timeout=300
            )
            
            response = service.build(project_dir, 'nodejs')
        
        assert response.success is False
        assert response.error_code == ErrorCode.TIMEOUT
        assert 'Build timeout' in response.error_message
    
    def test_build_exception_returns_build_failed(self, temp_dir):
        """Test build exception returns BUILD_FAILED."""
        service = BuildService()
        
        project_dir = temp_dir / 'nodejs-project'
        project_dir.mkdir()
        
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = Exception("Unexpected error")
            
            response = service.build(project_dir, 'nodejs')
        
        assert response.success is False
        assert response.error_code == ErrorCode.BUILD_FAILED
    
    def test_detect_project_type_includes_duration(self, temp_dir):
        """Test detect_project_type includes duration_ms."""
        service = BuildService()
        
        project_dir = temp_dir / 'project'
        project_dir.mkdir()
        
        response = service.detect_project_type(project_dir)
        
        assert response.metadata.duration_ms is not None
        assert isinstance(response.metadata.duration_ms, int)
    
    def test_build_includes_duration(self, temp_dir):
        """Test build includes duration_ms."""
        service = BuildService()
        
        project_dir = temp_dir / 'python-project'
        project_dir.mkdir()
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout='', stderr='')
            
            response = service.build(project_dir, 'python')
        
        assert response.metadata.duration_ms is not None
        assert isinstance(response.metadata.duration_ms, int)
    
    def test_python_build_creates_venv(self, temp_dir):
        """Test Python build creates virtual environment."""
        service = BuildService()
        
        project_dir = temp_dir / 'python-project'
        project_dir.mkdir()
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout='', stderr='')
            
            service.build(project_dir, 'python')
        
        # First call should be to create venv
        first_call = mock_run.call_args_list[0]
        assert 'venv' in first_call[0][0]
    
    def test_build_timeout_parameter_used(self, temp_dir):
        """Test build timeout parameter is used."""
        service = BuildService()
        
        project_dir = temp_dir / 'nodejs-project'
        project_dir.mkdir()
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout='', stderr='')
            
            service.build(project_dir, 'nodejs', timeout=600)
        
        call_kwargs = mock_run.call_args[1]
        assert call_kwargs['timeout'] == 600
    
    def test_detect_handles_permission_error(self, temp_dir):
        """Test detect handles permission errors gracefully."""
        service = BuildService()
        
        project_dir = temp_dir / 'project'
        project_dir.mkdir()
        
        with patch.object(Path, 'iterdir') as mock_iterdir:
            mock_iterdir.side_effect = PermissionError("Access denied")
            
            response = service.detect_project_type(project_dir)
        
        assert response.success is False
        assert response.error_code == ErrorCode.OPERATION_FAILED
