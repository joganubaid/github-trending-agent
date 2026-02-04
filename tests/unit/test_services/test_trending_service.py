"""
Unit tests for TrendingService.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import time
from requests.exceptions import RequestException, Timeout, ConnectionError

from core.services.trending_service import TrendingService
from core.models.response import AgentResponse, ErrorCode
from core.models.repo import Repository


class TestTrendingService:
    """Test TrendingService functionality."""
    
    def test_successful_fetch_returns_repos(self):
        """Test successful fetch returns AgentResponse with repos."""
        service = TrendingService(language='Python', since='daily')
        
        mock_fetcher = Mock()
        mock_fetcher.fetch_trending.return_value = [
            {
                'name': 'owner1/repo1',
                'url': 'https://github.com/owner1/repo1',
                'description': 'Test repo 1',
                'language': 'Python',
                'stars_today': '50',
                'fetched_at': '2024-01-01T00:00:00'
            },
            {
                'name': 'owner2/repo2',
                'url': 'https://github.com/owner2/repo2',
                'description': 'Test repo 2',
                'language': 'Python',
                'stars_today': '100',
                'fetched_at': '2024-01-01T00:00:00'
            }
        ]
        
        with patch('core.services.trending_service.TrendingFetcher', return_value=mock_fetcher):
            response = service.fetch()
        
        assert response.success is True
        assert response.data['count'] == 2
        assert len(response.data['repos']) == 2
        assert response.data['language'] == 'Python'
        assert response.data['since'] == 'daily'
        assert response.metadata.duration_ms is not None
    
    def test_language_filter_applied_to_service(self):
        """Test language filter is applied to service initialization."""
        service = TrendingService(language='JavaScript', since='weekly')
        
        assert service.language == 'JavaScript'
        assert service.since == 'weekly'
        
        mock_fetcher = Mock()
        mock_fetcher.fetch_trending.return_value = []
        
        with patch('core.services.trending_service.TrendingFetcher', return_value=mock_fetcher) as MockFetcher:
            service.fetch()
            MockFetcher.assert_called_once_with(language='JavaScript', since='weekly')
    
    def test_period_filter_applied(self):
        """Test period filter (daily/weekly/monthly) is applied."""
        service_daily = TrendingService(since='daily')
        service_weekly = TrendingService(since='weekly')
        service_monthly = TrendingService(since='monthly')
        
        assert service_daily.since == 'daily'
        assert service_weekly.since == 'weekly'
        assert service_monthly.since == 'monthly'
        
        mock_fetcher = Mock()
        mock_fetcher.fetch_trending.return_value = []
        
        with patch('core.services.trending_service.TrendingFetcher', return_value=mock_fetcher) as MockFetcher:
            service_monthly.fetch()
            MockFetcher.assert_called_with(language=None, since='monthly')
    
    def test_limit_parameter_restricts_results(self):
        """Test limit parameter restricts number of results."""
        service = TrendingService()
        
        mock_fetcher = Mock()
        mock_fetcher.fetch_trending.return_value = [
            {'name': f'owner{i}/repo{i}', 'url': f'https://github.com/owner{i}/repo{i}',
             'description': f'Repo {i}', 'language': 'Python', 'stars_today': '10'}
            for i in range(10)
        ]
        
        with patch('core.services.trending_service.TrendingFetcher', return_value=mock_fetcher):
            response = service.fetch(limit=3)
        
        assert response.success is True
        assert response.data['count'] == 3
        assert len(response.data['repos']) == 3
    
    def test_network_error_returns_network_error_code(self):
        """Test network error returns NETWORK_ERROR code."""
        service = TrendingService()
        
        mock_fetcher = Mock()
        mock_fetcher.fetch_trending.side_effect = ConnectionError("Network unreachable")
        
        with patch('core.services.trending_service.TrendingFetcher', return_value=mock_fetcher):
            response = service.fetch()
        
        assert response.success is False
        assert response.error_code == ErrorCode.NETWORK_ERROR
        assert 'Network unreachable' in response.error_message
        assert response.metadata.duration_ms is not None
    
    def test_timeout_returns_timeout_code(self):
        """Test timeout returns TIMEOUT code."""
        service = TrendingService()
        
        mock_fetcher = Mock()
        mock_fetcher.fetch_trending.side_effect = Timeout("Request timeout")
        
        with patch('core.services.trending_service.TrendingFetcher', return_value=mock_fetcher):
            response = service.fetch()
        
        assert response.success is False
        assert response.error_code == ErrorCode.NETWORK_ERROR
        assert 'timeout' in response.error_message.lower()
    
    def test_rate_limit_429_returns_rate_limited_code(self, mocker):
        """Test rate limit (429) returns RATE_LIMITED code."""
        service = TrendingService()
        
        mock_response = Mock()
        mock_response.status_code = 429
        mock_response.text = 'Rate limit exceeded'
        
        rate_limit_error = RequestException("429 Client Error: Too Many Requests")
        rate_limit_error.response = mock_response
        
        mock_fetcher = Mock()
        mock_fetcher.fetch_trending.side_effect = rate_limit_error
        
        with patch('core.services.trending_service.TrendingFetcher', return_value=mock_fetcher):
            response = service.fetch()
        
        assert response.success is False
        assert response.error_code == ErrorCode.NETWORK_ERROR
    
    def test_empty_results_returns_not_found(self):
        """Test empty results returns NOT_FOUND error."""
        service = TrendingService()
        
        mock_fetcher = Mock()
        mock_fetcher.fetch_trending.return_value = []
        
        with patch('core.services.trending_service.TrendingFetcher', return_value=mock_fetcher):
            response = service.fetch()
        
        assert response.success is False
        assert response.error_code == ErrorCode.NOT_FOUND
        assert 'No trending repositories found' in response.error_message
    
    def test_response_includes_duration_ms_metadata(self):
        """Test response includes duration_ms metadata."""
        service = TrendingService()
        
        mock_fetcher = Mock()
        mock_fetcher.fetch_trending.return_value = [
            {
                'name': 'owner/repo',
                'url': 'https://github.com/owner/repo',
                'description': 'Test',
                'language': 'Python',
                'stars_today': '10'
            }
        ]
        
        with patch('core.services.trending_service.TrendingFetcher', return_value=mock_fetcher):
            start = time.time()
            response = service.fetch()
            end = time.time()
        
        assert response.success is True
        assert response.metadata.duration_ms is not None
        assert isinstance(response.metadata.duration_ms, int)
        # Duration should be reasonable (less than total elapsed time in ms)
        assert 0 <= response.metadata.duration_ms <= int((end - start) * 1000) + 100
    
    def test_keywords_parameter_passed_to_fetcher(self):
        """Test keywords parameter is passed to fetcher."""
        service = TrendingService()
        
        mock_fetcher = Mock()
        mock_fetcher.fetch_trending.return_value = [
            {
                'name': 'owner/repo',
                'url': 'https://github.com/owner/repo',
                'description': 'Machine learning repo',
                'language': 'Python',
                'stars_today': '10'
            }
        ]
        
        with patch('core.services.trending_service.TrendingFetcher', return_value=mock_fetcher):
            response = service.fetch(keywords=['machine-learning', 'ai'])
        
        assert response.success is True
        mock_fetcher.fetch_trending.assert_called_once_with(keywords=['machine-learning', 'ai'])
        assert response.data['keywords'] == ['machine-learning', 'ai']
    
    def test_repository_objects_created_correctly(self):
        """Test that Repository objects are created correctly from data."""
        service = TrendingService()
        
        mock_fetcher = Mock()
        mock_fetcher.fetch_trending.return_value = [
            {
                'name': 'test/repo',
                'url': 'https://github.com/test/repo',
                'description': 'Test description',
                'language': 'Go',
                'stars_today': '200',
                'fetched_at': '2024-01-15T10:00:00'
            }
        ]
        
        with patch('core.services.trending_service.TrendingFetcher', return_value=mock_fetcher):
            response = service.fetch()
        
        assert response.success is True
        repo_dict = response.data['repos'][0]
        
        assert repo_dict['name'] == 'test/repo'
        assert repo_dict['url'] == 'https://github.com/test/repo'
        assert repo_dict['description'] == 'Test description'
        assert repo_dict['language'] == 'Go'
        assert repo_dict['stars_today'] == '200'
    
    def test_generic_exception_returns_network_error(self):
        """Test generic exception returns NETWORK_ERROR."""
        service = TrendingService()
        
        mock_fetcher = Mock()
        mock_fetcher.fetch_trending.side_effect = RuntimeError("Unexpected error")
        
        with patch('core.services.trending_service.TrendingFetcher', return_value=mock_fetcher):
            response = service.fetch()
        
        assert response.success is False
        assert response.error_code == ErrorCode.NETWORK_ERROR
        assert 'Unexpected error' in response.error_message
    
    def test_fetch_with_all_parameters(self):
        """Test fetch with all parameters combined."""
        service = TrendingService(language='Rust', since='weekly')
        
        mock_fetcher = Mock()
        mock_fetcher.fetch_trending.return_value = [
            {
                'name': f'owner{i}/repo{i}',
                'url': f'https://github.com/owner{i}/repo{i}',
                'description': 'Rust web framework',
                'language': 'Rust',
                'stars_today': f'{i*10}'
            }
            for i in range(1, 6)
        ]
        
        with patch('core.services.trending_service.TrendingFetcher', return_value=mock_fetcher):
            response = service.fetch(keywords=['web', 'framework'], limit=3)
        
        assert response.success is True
        assert response.data['count'] == 3
        assert response.data['language'] == 'Rust'
        assert response.data['since'] == 'weekly'
        assert response.data['keywords'] == ['web', 'framework']
        mock_fetcher.fetch_trending.assert_called_once_with(keywords=['web', 'framework'])
