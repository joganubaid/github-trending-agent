"""
Unit tests for StorageService.
"""

import pytest
from unittest.mock import Mock, patch

from core.services.storage_service import StorageService
from core.models.response import AgentResponse, ErrorCode


class TestStorageService:
    """Test StorageService functionality."""
    
    def test_save_trending_repos_success(self, storage_service):
        """Test saving trending repos to database."""
        repos = [
            {
                'name': 'owner1/repo1',
                'url': 'https://github.com/owner1/repo1',
                'description': 'Test repo 1',
                'language': 'Python',
                'stars_today': '100'
            },
            {
                'name': 'owner2/repo2',
                'url': 'https://github.com/owner2/repo2',
                'description': 'Test repo 2',
                'language': 'JavaScript',
                'stars_today': '50'
            }
        ]
        
        response = storage_service.save_trending_repos(repos, period='daily')
        
        assert response.success is True
        assert response.data['saved_count'] == 2
        assert response.data['period'] == 'daily'
        assert response.metadata.duration_ms is not None
    
    def test_save_trending_repos_weekly_period(self, storage_service):
        """Test saving trending repos with weekly period."""
        repos = [
            {
                'name': 'owner/repo',
                'url': 'https://github.com/owner/repo',
                'description': 'Test repo',
                'language': 'Go',
                'stars_today': '200'
            }
        ]
        
        response = storage_service.save_trending_repos(repos, period='weekly')
        
        assert response.success is True
        assert response.data['period'] == 'weekly'
    
    def test_get_trending_repos(self, storage_service):
        """Test getting trending repos from database."""
        # First save some repos
        repos = [
            {
                'name': 'owner/repo',
                'url': 'https://github.com/owner/repo',
                'description': 'Test repo',
                'language': 'Python',
                'stars_today': '100'
            }
        ]
        storage_service.save_trending_repos(repos, period='daily')
        
        # Now retrieve them
        response = storage_service.get_trending(period='daily', limit=25)
        
        assert response.success is True
        assert 'repos' in response.data
        assert response.data['period'] == 'daily'
        assert response.metadata.cache_hit is True
    
    def test_get_trending_with_limit(self, storage_service):
        """Test getting trending repos with limit."""
        # Save multiple repos
        repos = [
            {
                'name': f'owner/repo{i}',
                'url': f'https://github.com/owner/repo{i}',
                'description': f'Test repo {i}',
                'language': 'Python',
                'stars_today': f'{i*10}'
            }
            for i in range(1, 11)
        ]
        storage_service.save_trending_repos(repos, period='daily')
        
        # Get with limit
        response = storage_service.get_trending(period='daily', limit=5)
        
        assert response.success is True
        assert response.data['count'] <= 5
    
    def test_save_processing_result_success(self, storage_service):
        """Test saving processing result."""
        # First save a repo
        repos = [
            {
                'name': 'owner/repo',
                'url': 'https://github.com/owner/repo',
                'description': 'Test repo',
                'language': 'Python',
                'stars_today': '100'
            }
        ]
        storage_service.save_trending_repos(repos)
        
        # Save processing result
        response = storage_service.save_processing_result(
            repo_name='owner/repo',
            status='success',
            project_type='python',
            has_docker=False
        )
        
        assert response.success is True
        assert response.data['repo'] == 'owner/repo'
        assert response.data['status'] == 'success'
    
    def test_save_processing_result_repo_not_found(self, storage_service):
        """Test saving processing result for non-existent repo."""
        response = storage_service.save_processing_result(
            repo_name='nonexistent/repo',
            status='success',
            project_type='python'
        )
        
        assert response.success is False
        assert response.error_code == ErrorCode.NOT_FOUND
        assert 'not found' in response.error_message
    
    def test_get_statistics(self, storage_service):
        """Test getting database statistics."""
        # Save some repos first
        repos = [
            {
                'name': 'owner/repo1',
                'url': 'https://github.com/owner/repo1',
                'description': 'Test repo 1',
                'language': 'Python',
                'stars_today': '100'
            },
            {
                'name': 'owner/repo2',
                'url': 'https://github.com/owner/repo2',
                'description': 'Test repo 2',
                'language': 'JavaScript',
                'stars_today': '50'
            }
        ]
        storage_service.save_trending_repos(repos)
        
        response = storage_service.get_statistics()
        
        assert response.success is True
        assert isinstance(response.data, dict)
        assert response.metadata.duration_ms is not None
    
    def test_search_repos(self, storage_service):
        """Test searching repositories."""
        # Save some repos
        repos = [
            {
                'name': 'owner/python-lib',
                'url': 'https://github.com/owner/python-lib',
                'description': 'Python library for testing',
                'language': 'Python',
                'stars_today': '100'
            },
            {
                'name': 'owner/js-framework',
                'url': 'https://github.com/owner/js-framework',
                'description': 'JavaScript framework',
                'language': 'JavaScript',
                'stars_today': '50'
            }
        ]
        storage_service.save_trending_repos(repos)
        
        response = storage_service.search('python', limit=10)
        
        assert response.success is True
        assert 'repos' in response.data
        assert response.data['query'] == 'python'
        assert response.data['count'] >= 0
    
    def test_search_with_limit(self, storage_service):
        """Test search with limit parameter."""
        # Save multiple repos
        repos = [
            {
                'name': f'owner/repo{i}',
                'url': f'https://github.com/owner/repo{i}',
                'description': 'Python test repository',
                'language': 'Python',
                'stars_today': '10'
            }
            for i in range(1, 6)
        ]
        storage_service.save_trending_repos(repos)
        
        response = storage_service.search('python', limit=3)
        
        assert response.success is True
        assert response.data['count'] <= 3
    
    def test_save_trending_repos_handles_exception(self, storage_service):
        """Test save_trending_repos handles exceptions."""
        
        with patch.object(storage_service.store, 'upsert_repo', side_effect=Exception("Database error")):
            response = storage_service.save_trending_repos([{'name': 'test/repo'}])
        
        assert response.success is False
        assert response.error_code == ErrorCode.OPERATION_FAILED
    
    def test_get_trending_handles_exception(self, storage_service):
        """Test get_trending handles exceptions."""
        
        with patch.object(storage_service.store, 'get_trending_repos', side_effect=Exception("Database error")):
            response = storage_service.get_trending()
        
        assert response.success is False
        assert response.error_code == ErrorCode.OPERATION_FAILED
    
    def test_save_processing_result_handles_exception(self, storage_service):
        """Test save_processing_result handles exceptions."""
        
        with patch.object(storage_service.store, 'get_repo_by_name', side_effect=Exception("Database error")):
            response = storage_service.save_processing_result('test/repo', 'success', 'python')
        
        assert response.success is False
        assert response.error_code == ErrorCode.OPERATION_FAILED
    
    def test_get_statistics_handles_exception(self, storage_service):
        """Test get_statistics handles exceptions."""
        
        with patch.object(storage_service.store, 'get_statistics', side_effect=Exception("Database error")):
            response = storage_service.get_statistics()
        
        assert response.success is False
        assert response.error_code == ErrorCode.OPERATION_FAILED
    
    def test_search_handles_exception(self, storage_service):
        """Test search handles exceptions."""
        
        with patch.object(storage_service.store, 'search_repos', side_effect=Exception("Database error")):
            response = storage_service.search('test')
        
        assert response.success is False
        assert response.error_code == ErrorCode.OPERATION_FAILED
    
    def test_save_processing_result_with_kwargs(self, storage_service):
        """Test saving processing result with additional kwargs."""
        # First save a repo
        repos = [
            {
                'name': 'owner/repo',
                'url': 'https://github.com/owner/repo',
                'description': 'Test repo',
                'language': 'Python',
                'stars_today': '100'
            }
        ]
        storage_service.save_trending_repos(repos)
        
        # Save processing result with extra kwargs
        response = storage_service.save_processing_result(
            repo_name='owner/repo',
            status='success',
            project_type='python',
            has_docker=True,
            setup_output='Build successful',
            errors=[]
        )
        
        assert response.success is True
    
    def test_multiple_repos_saved_and_retrieved(self, storage_service):
        """Test multiple repos can be saved and retrieved."""
        repos = [
            {
                'name': f'owner/repo{i}',
                'url': f'https://github.com/owner/repo{i}',
                'description': f'Test repo {i}',
                'language': 'Python',
                'stars_today': f'{i*10}'
            }
            for i in range(1, 4)
        ]
        
        save_response = storage_service.save_trending_repos(repos, period='daily')
        assert save_response.success is True
        assert save_response.data['saved_count'] == 3
        
        get_response = storage_service.get_trending(period='daily')
        assert get_response.success is True
        assert get_response.data['count'] >= 3
    
    def test_duration_ms_included_in_all_operations(self, storage_service):
        """Test that all operations include duration_ms."""
        repos = [
            {
                'name': 'owner/repo',
                'url': 'https://github.com/owner/repo',
                'description': 'Test',
                'language': 'Python',
                'stars_today': '10'
            }
        ]
        
        # Test all operations
        save_response = storage_service.save_trending_repos(repos)
        assert save_response.metadata.duration_ms is not None
        
        get_response = storage_service.get_trending()
        assert get_response.metadata.duration_ms is not None
        
        stats_response = storage_service.get_statistics()
        assert stats_response.metadata.duration_ms is not None
        
        search_response = storage_service.search('test')
        assert search_response.metadata.duration_ms is not None
    
    def test_cache_hit_flag_on_get_trending(self, storage_service):
        """Test that cache_hit flag is set on get_trending."""
        response = storage_service.get_trending()
        
        assert response.success is True
        assert response.metadata.cache_hit is True
    
    def test_empty_repos_list_saved(self, storage_service):
        """Test saving empty repos list."""
        response = storage_service.save_trending_repos([], period='daily')
        
        assert response.success is True
        assert response.data['saved_count'] == 0
    
    def test_service_uses_database(self, storage_service):
        """Test that service correctly uses database."""
        
        assert storage_service.db is not None
        assert storage_service.store is not None
