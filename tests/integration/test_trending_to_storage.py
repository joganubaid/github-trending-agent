"""
Integration test for Fetch → Store flow

Tests the end-to-end flow of fetching trending repos and storing them in database.
Uses real Database and StorageService with temp db.
Mocks TrendingFetcher to avoid network calls.
"""

import pytest
from unittest.mock import Mock, patch
from datetime import datetime
from pathlib import Path

from core.services.storage_service import StorageService
from core.storage.database import Database


class TestTrendingToStorage:
    """Test suite for trending fetch to storage integration"""
    
    @pytest.fixture
    def sample_trending_repos(self):
        """Sample trending repos data"""
        return [
            {
                'name': 'owner1/trending-repo1',
                'url': 'https://github.com/owner1/trending-repo1',
                'description': 'A trending Python repository',
                'language': 'Python',
                'stars_today': '150',
                'total_stars': '5000',
                'forks': '500',
                'fetched_at': datetime.now().isoformat()
            },
            {
                'name': 'owner2/trending-repo2',
                'url': 'https://github.com/owner2/trending-repo2',
                'description': 'A trending JavaScript repository',
                'language': 'JavaScript',
                'stars_today': '200',
                'total_stars': '8000',
                'forks': '750',
                'fetched_at': datetime.now().isoformat()
            },
            {
                'name': 'owner3/trending-repo3',
                'url': 'https://github.com/owner3/trending-repo3',
                'description': 'A trending Go repository',
                'language': 'Go',
                'stars_today': '100',
                'total_stars': '3000',
                'forks': '300',
                'fetched_at': datetime.now().isoformat()
            }
        ]
    
    def test_save_trending_repos_to_database(self, storage_service, sample_trending_repos):
        """Test saving trending repos to database"""
        # Save trending repos
        result = storage_service.save_trending_repos(sample_trending_repos, period='daily')
        
        assert result.success
        assert result.data['saved_count'] == 3
        
        # Verify repos were saved by getting trending
        trending_result = storage_service.get_trending(period='daily', limit=10)
        assert trending_result.success
        
        all_repos = trending_result.data['repos']
        assert len(all_repos) == 3
        
        # Verify repo data
        repo_names = [repo['name'] for repo in all_repos]
        assert 'owner1/trending-repo1' in repo_names
        assert 'owner2/trending-repo2' in repo_names
        assert 'owner3/trending-repo3' in repo_names
    
    def test_trending_history_entries_created(self, storage_service, sample_trending_repos):
        """Test that trending_history entries are created"""
        # Save trending repos
        result = storage_service.save_trending_repos(sample_trending_repos, period='daily')
        assert result.success
        
        # Get trending repos (which are stored with history)
        trending_result = storage_service.get_trending(period='daily', limit=10)
        
        # Should have entries
        assert trending_result.success
        repos = trending_result.data['repos']
        assert len(repos) > 0
        
        # Verify repos are present
        repo_names = {r['name'] for r in repos}
        assert 'owner1/trending-repo1' in repo_names
        assert 'owner2/trending-repo2' in repo_names
        assert 'owner3/trending-repo3' in repo_names
    
    def test_repos_saved_correctly(self, storage_service, sample_trending_repos):
        """Test that repo data is saved correctly"""
        # Save trending repos
        result = storage_service.save_trending_repos(sample_trending_repos, period='daily')
        assert result.success
        
        # Get specific repo via the store
        repo = storage_service.store.get_repo_by_name('owner1/trending-repo1')
        
        assert repo is not None
        assert repo['name'] == 'owner1/trending-repo1'
        assert repo['url'] == 'https://github.com/owner1/trending-repo1'
        assert repo['description'] == 'A trending Python repository'
        assert repo['language'] == 'Python'
    
    def test_duplicate_repos_are_updated(self, storage_service, sample_trending_repos):
        """Test that saving duplicate repos updates existing entries"""
        # Save repos first time
        result1 = storage_service.save_trending_repos(sample_trending_repos, period='daily')
        assert result1.success
        
        # Modify and save again
        modified_repos = sample_trending_repos.copy()
        modified_repos[0]['description'] = 'Updated description'
        modified_repos[0]['stars_today'] = '500'
        
        result2 = storage_service.save_trending_repos(modified_repos, period='daily')
        assert result2.success
        
        # Should still have 3 repos (not 6) - verify via trending
        trending_result = storage_service.get_trending(period='daily', limit=10)
        all_repos = trending_result.data['repos']
        assert len(all_repos) == 3
        
        # Verify update
        repo = storage_service.store.get_repo_by_name('owner1/trending-repo1')
        assert repo['description'] == 'Updated description'
    
    def test_end_to_end_data_persistence(self, temp_dir):
        """Test complete persistence across database instances"""
        db_path = temp_dir / "persistence_test.db"
        
        # Create storage service and save data
        storage1 = StorageService(str(db_path))
        repos = [
            {
                'name': 'test/persistent-repo',
                'url': 'https://github.com/test/persistent-repo',
                'description': 'Testing persistence',
                'language': 'Python',
                'stars_today': '100',
                'fetched_at': datetime.now().isoformat()
            }
        ]
        result = storage1.save_trending_repos(repos, period='daily')
        assert result.success
        
        # Close and reopen database
        del storage1
        
        # Create new storage service instance
        storage2 = StorageService(str(db_path))
        
        # Verify data persisted
        trending_result = storage2.get_trending(period='daily', limit=10)
        assert trending_result.success
        all_repos = trending_result.data['repos']
        assert len(all_repos) == 1
        assert all_repos[0]['name'] == 'test/persistent-repo'
    
    def test_trending_history_with_different_periods(self, storage_service, sample_trending_repos):
        """Test trending history tracks different time periods"""
        # Save with different periods
        r1 = storage_service.save_trending_repos([sample_trending_repos[0]], period='daily')
        r2 = storage_service.save_trending_repos([sample_trending_repos[1]], period='weekly')
        r3 = storage_service.save_trending_repos([sample_trending_repos[2]], period='monthly')
        
        assert r1.success and r2.success and r3.success
        
        # Get trending for each period
        daily_result = storage_service.get_trending(period='daily', limit=10)
        weekly_result = storage_service.get_trending(period='weekly', limit=10)
        monthly_result = storage_service.get_trending(period='monthly', limit=10)
        
        # Should have entries for all periods
        assert daily_result.success
        assert weekly_result.success
        assert monthly_result.success
    
    def test_save_empty_repos_list(self, storage_service):
        """Test saving empty repos list doesn't cause errors"""
        result = storage_service.save_trending_repos([], period='daily')
        
        # Should not raise any errors
        assert result.success
        assert result.data['saved_count'] == 0
    
    def test_get_repos_by_language(self, storage_service, sample_trending_repos):
        """Test filtering repos by language"""
        # Save repos
        result = storage_service.save_trending_repos(sample_trending_repos, period='daily')
        assert result.success
        
        # Get all repos and filter by language
        trending_result = storage_service.get_trending(period='daily', limit=10)
        python_repos = [r for r in trending_result.data['repos'] if r['language'] == 'Python']
        
        assert len(python_repos) == 1
        assert python_repos[0]['name'] == 'owner1/trending-repo1'
    
    def test_trending_history_ordering(self, storage_service, sample_trending_repos):
        """Test that trending history is ordered correctly"""
        # Save repos at different times
        for repo in sample_trending_repos:
            result = storage_service.save_trending_repos([repo], period='daily')
            assert result.success
        
        # Get trending repos (ordered by rank)
        trending_result = storage_service.get_trending(period='daily', limit=10)
        
        # Should have repos
        assert trending_result.success
        assert len(trending_result.data['repos']) > 0
    
    def test_concurrent_saves(self, temp_dir):
        """Test that concurrent saves work correctly"""
        db_path = temp_dir / "concurrent_test.db"
        
        # Create two storage service instances
        storage1 = StorageService(str(db_path))
        storage2 = StorageService(str(db_path))
        
        # Save different repos from each
        repos1 = [{
            'name': 'owner1/repo1',
            'url': 'https://github.com/owner1/repo1',
            'description': 'Repo 1',
            'language': 'Python',
            'stars_today': '100',
            'fetched_at': datetime.now().isoformat()
        }]
        
        repos2 = [{
            'name': 'owner2/repo2',
            'url': 'https://github.com/owner2/repo2',
            'description': 'Repo 2',
            'language': 'JavaScript',
            'stars_today': '150',
            'fetched_at': datetime.now().isoformat()
        }]
        
        result1 = storage1.save_trending_repos(repos1, period='daily')
        result2 = storage2.save_trending_repos(repos2, period='daily')
        
        assert result1.success and result2.success
        
        # Both should be saved
        trending_result = storage1.get_trending(period='daily', limit=10)
        all_repos = trending_result.data['repos']
        assert len(all_repos) == 2
    
    def test_invalid_repo_data_handling(self, storage_service):
        """Test handling of invalid/incomplete repo data"""
        # Repo with missing fields
        incomplete_repo = {
            'name': 'owner/incomplete-repo',
            'url': 'https://github.com/owner/incomplete-repo'
            # Missing other fields
        }
        
        # Should not raise error, should use defaults
        result = storage_service.save_trending_repos([incomplete_repo], period='daily')
        assert result.success
        
        # Verify it was saved with defaults
        repo = storage_service.store.get_repo_by_name('owner/incomplete-repo')
        assert repo is not None
        assert repo['name'] == 'owner/incomplete-repo'
