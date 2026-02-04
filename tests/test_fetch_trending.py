"""
Unit tests for TrendingFetcher
"""

import unittest
from unittest.mock import patch, Mock
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from fetch_trending import TrendingFetcher


class TestTrendingFetcher(unittest.TestCase):
    """Test TrendingFetcher class"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.fetcher = TrendingFetcher()
    
    def test_init(self):
        """Test fetcher initialization"""
        self.assertEqual(self.fetcher.base_url, "https://github.com/trending")
        self.assertEqual(self.fetcher.since, "daily")
    
    def test_get_headers(self):
        """Test header generation"""
        headers = self.fetcher._get_headers()
        self.assertIn('User-Agent', headers)
    
    def test_get_api_headers_with_token(self):
        """Test API header generation with token"""
        self.fetcher.github_token = 'test_token'
        headers = self.fetcher._get_headers(api=True)
        self.assertIn('Authorization', headers)
        self.assertEqual(headers['Authorization'], 'token test_token')
    
    @patch('fetch_trending.requests.get')
    def test_retry_request_success(self, mock_get):
        """Test successful request with retry logic"""
        mock_response = Mock()
        mock_response.raise_for_status = Mock()
        mock_response.headers = {}
        mock_get.return_value = mock_response
        
        response = self.fetcher._retry_request('https://example.com', {})
        self.assertIsNotNone(response)
        mock_get.assert_called_once()
    
    @patch('fetch_trending.requests.get')
    @patch('fetch_trending.time.sleep')
    def test_retry_request_with_retries(self, mock_sleep, mock_get):
        """Test request retry logic"""
        # First two calls fail, third succeeds
        mock_response = Mock()
        mock_response.raise_for_status = Mock()
        mock_response.headers = {}
        
        import requests
        mock_get.side_effect = [
            requests.RequestException("Network error"),
            requests.RequestException("Network error"),
            mock_response
        ]
        
        response = self.fetcher._retry_request('https://example.com', {}, timeout=1)
        self.assertIsNotNone(response)
        self.assertEqual(mock_get.call_count, 3)
    
    def test_validate_urls(self):
        """Test URL validation in fetch"""
        # Test that invalid URLs are handled
        with patch.object(self.fetcher, 'fetch_trending_api', return_value=[]):
            repos = self.fetcher.fetch_trending()
            # Should not raise an exception


if __name__ == '__main__':
    unittest.main()
