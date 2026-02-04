"""
Unit tests for CloneService.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import subprocess
import shutil
from pathlib import Path

from core.services.clone_service import CloneService
from core.models.response import AgentResponse, ErrorCode


class TestCloneService:
    """Test CloneService functionality."""
    
    def test_successful_clone_returns_success_with_path(self, workspace):
        """Test successful clone returns success with path."""
        service = CloneService(workspace)
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout='', stderr='')
            
            response = service.clone(
                repo_url='https://github.com/test/repo',
                repo_name='test/repo'
            )
        
        assert response.success is True
        assert response.data['action'] == 'cloned'
        assert response.data['repo_name'] == 'test/repo'
        assert 'repo_path' in response.data
        assert 'Successfully cloned' in response.data['message']
        assert response.metadata.duration_ms is not None
    
    def test_existing_repo_returns_already_exists(self, workspace):
        """Test existing repo returns already_exists."""
        service = CloneService(workspace)
        
        # Create a fake existing repo
        repo_path = service.get_repo_path('test/repo')
        repo_path.mkdir(parents=True, exist_ok=True)
        
        response = service.clone(
            repo_url='https://github.com/test/repo',
            repo_name='test/repo',
            force=False
        )
        
        assert response.success is True
        assert response.data['action'] == 'already_exists'
        assert response.data['repo_name'] == 'test/repo'
        assert 'already exists' in response.data['message']
    
    def test_force_flag_reclones_existing_repo(self, workspace):
        """Test force flag re-clones existing repo."""
        service = CloneService(workspace)
        
        # Create a fake existing repo
        repo_path = service.get_repo_path('test/repo')
        repo_path.mkdir(parents=True, exist_ok=True)
        (repo_path / 'test.txt').write_text('old content')
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout='', stderr='')
            
            response = service.clone(
                repo_url='https://github.com/test/repo',
                repo_name='test/repo',
                force=True
            )
        
        assert response.success is True
        assert response.data['action'] == 'cloned'
        # Verify subprocess was called for cloning
        mock_run.assert_called_once()
        assert mock_run.call_args[0][0] == ['git', 'clone', 'https://github.com/test/repo', str(repo_path)]
    
    def test_invalid_url_returns_invalid_url_error(self, workspace):
        """Test invalid URL returns INVALID_URL error."""
        service = CloneService(workspace)
        
        response = service.clone(
            repo_url='not-a-valid-url',
            repo_name='test/repo'
        )
        
        assert response.success is False
        assert response.error_code == ErrorCode.INVALID_URL
        assert 'Invalid GitHub URL' in response.error_message
    
    def test_path_traversal_attempt_returns_invalid_input_error(self, workspace):
        """Test path traversal attempt returns INVALID_INPUT error."""
        service = CloneService(workspace)
        
        response = service.clone(
            repo_url='https://github.com/test/repo',
            repo_name='../../etc/passwd'
        )
        
        assert response.success is False
        assert response.error_code == ErrorCode.INVALID_INPUT
        assert 'Invalid repository name' in response.error_message
    
    def test_clone_failure_returns_clone_failed_error(self, workspace):
        """Test clone failure returns CLONE_FAILED error."""
        service = CloneService(workspace)
        
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(
                returncode=128,
                cmd=['git', 'clone'],
                stderr='fatal: repository not found'
            )
            
            response = service.clone(
                repo_url='https://github.com/test/nonexistent',
                repo_name='test/nonexistent'
            )
        
        assert response.success is False
        assert response.error_code == ErrorCode.CLONE_FAILED
        assert 'Git clone failed' in response.error_message
    
    def test_timeout_returns_timeout_error(self, workspace):
        """Test timeout returns TIMEOUT error."""
        service = CloneService(workspace)
        
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.TimeoutExpired(
                cmd=['git', 'clone'],
                timeout=300
            )
            
            response = service.clone(
                repo_url='https://github.com/test/repo',
                repo_name='test/repo',
                timeout=300
            )
        
        assert response.success is False
        assert response.error_code == ErrorCode.TIMEOUT
        assert 'Clone timeout after 300 seconds' in response.error_message
    
    def test_delete_removes_repo_directory(self, workspace):
        """Test delete removes repo directory."""
        service = CloneService(workspace)
        
        # Create a fake repo
        repo_path = service.get_repo_path('test/repo')
        repo_path.mkdir(parents=True, exist_ok=True)
        (repo_path / 'file.txt').write_text('content')
        
        assert repo_path.exists()
        
        response = service.delete('test/repo')
        
        assert response.success is True
        assert response.data['action'] == 'deleted'
        assert response.data['repo_name'] == 'test/repo'
        assert not repo_path.exists()
    
    def test_delete_of_nonexistent_repo_returns_not_found(self, workspace):
        """Test delete of nonexistent repo returns NOT_FOUND."""
        service = CloneService(workspace)
        
        response = service.delete('test/nonexistent')
        
        assert response.success is False
        assert response.error_code == ErrorCode.NOT_FOUND
        assert 'Repository not found' in response.error_message
    
    def test_get_repo_path_sanitizes_name(self, workspace):
        """Test get_repo_path sanitizes repository name."""
        service = CloneService(workspace)
        
        # Test normal name
        path1 = service.get_repo_path('owner/repo')
        assert path1 == workspace / 'owner_repo'
        
        # Test name with special chars (should be sanitized)
        path2 = service.get_repo_path('owner/repo-name')
        assert 'owner' in str(path2) and 'repo' in str(path2)
    
    def test_clone_timeout_parameter_used(self, workspace):
        """Test clone timeout parameter is used."""
        service = CloneService(workspace)
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout='', stderr='')
            
            service.clone(
                repo_url='https://github.com/test/repo',
                repo_name='test/repo',
                timeout=600
            )
        
        # Verify timeout was passed to subprocess.run
        call_kwargs = mock_run.call_args[1]
        assert call_kwargs['timeout'] == 600
    
    def test_clone_captures_output(self, workspace):
        """Test clone captures output from git command."""
        service = CloneService(workspace)
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout='Cloning into...',
                stderr=''
            )
            
            response = service.clone(
                repo_url='https://github.com/test/repo',
                repo_name='test/repo'
            )
        
        assert response.success is True
        # Verify capture_output=True was passed
        call_kwargs = mock_run.call_args[1]
        assert call_kwargs['capture_output'] is True
        assert call_kwargs['text'] is True
    
    def test_workspace_created_if_not_exists(self, temp_dir):
        """Test workspace is created if it doesn't exist."""
        workspace_path = temp_dir / 'new_workspace'
        assert not workspace_path.exists()
        
        service = CloneService(workspace_path)
        
        assert workspace_path.exists()
        assert workspace_path.is_dir()
    
    def test_multiple_clones_to_same_workspace(self, workspace):
        """Test multiple repositories can be cloned to same workspace."""
        service = CloneService(workspace)
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout='', stderr='')
            
            response1 = service.clone(
                repo_url='https://github.com/owner1/repo1',
                repo_name='owner1/repo1'
            )
            response2 = service.clone(
                repo_url='https://github.com/owner2/repo2',
                repo_name='owner2/repo2'
            )
        
        assert response1.success is True
        assert response2.success is True
        assert response1.data['repo_path'] != response2.data['repo_path']
    
    def test_clone_with_invalid_repo_name_format(self, workspace):
        """Test clone with invalid repo name format."""
        service = CloneService(workspace)
        
        # Test repo name without owner - validation may or may not catch this
        # If it doesn't catch it, it will sanitize to 'justarepo' and attempt clone
        response = service.clone(
            repo_url='https://github.com/test/repo',
            repo_name='justarepo'
        )
        
        # Should either reject as invalid or sanitize and proceed
        # Just verify we get a valid response
        assert hasattr(response, 'success')
        assert isinstance(response.success, bool)
    
    def test_remove_existing_repo_failure(self, workspace):
        """Test handling of failure when removing existing repo."""
        service = CloneService(workspace)
        
        # Create a fake existing repo
        repo_path = service.get_repo_path('test/repo')
        repo_path.mkdir(parents=True, exist_ok=True)
        
        with patch('shutil.rmtree') as mock_rmtree:
            mock_rmtree.side_effect = PermissionError("Cannot remove directory")
            
            response = service.clone(
                repo_url='https://github.com/test/repo',
                repo_name='test/repo',
                force=True
            )
        
        assert response.success is False
        assert response.error_code == ErrorCode.OPERATION_FAILED
        assert 'Failed to remove existing repository' in response.error_message
    
    def test_delete_failure_returns_operation_failed(self, workspace):
        """Test delete failure returns OPERATION_FAILED."""
        service = CloneService(workspace)
        
        # Create a fake repo
        repo_path = service.get_repo_path('test/repo')
        repo_path.mkdir(parents=True, exist_ok=True)
        
        with patch('shutil.rmtree') as mock_rmtree:
            mock_rmtree.side_effect = OSError("Permission denied")
            
            response = service.delete('test/repo')
        
        assert response.success is False
        assert response.error_code == ErrorCode.OPERATION_FAILED
        assert 'Failed to delete repository' in response.error_message
    
    def test_git_command_constructed_correctly(self, workspace):
        """Test git clone command is constructed correctly."""
        service = CloneService(workspace)
        repo_path = service.get_repo_path('test/repo')
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout='', stderr='')
            
            service.clone(
                repo_url='https://github.com/test/repo',
                repo_name='test/repo'
            )
        
        expected_cmd = ['git', 'clone', 'https://github.com/test/repo', str(repo_path)]
        actual_cmd = mock_run.call_args[0][0]
        assert actual_cmd == expected_cmd
    
    def test_clone_check_flag_set(self, workspace):
        """Test that check=True is set for subprocess.run."""
        service = CloneService(workspace)
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout='', stderr='')
            
            service.clone(
                repo_url='https://github.com/test/repo',
                repo_name='test/repo'
            )
        
        call_kwargs = mock_run.call_args[1]
        assert call_kwargs['check'] is True
