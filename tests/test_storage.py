"""
Unit tests for storage layer
"""

import unittest
import tempfile
import json
from pathlib import Path
from datetime import datetime

from core.storage.database import Database
from core.storage.repository import RepositoryStore
from core.services.storage_service import StorageService


class TestDatabase(unittest.TestCase):
    """Test Database class"""
    
    def setUp(self):
        """Create a temporary database for testing"""
        self.temp_db = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
        self.temp_db.close()
        self.db = Database(db_path=self.temp_db.name)
    
    def tearDown(self):
        """Clean up temporary database"""
        Path(self.temp_db.name).unlink(missing_ok=True)
    
    def test_database_initialization(self):
        """Test database initialization"""
        # Test that tables were created
        with self.db.get_connection() as conn:
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
            tables = [row[0] for row in cursor.fetchall()]
            
            self.assertIn('repositories', tables)
            self.assertIn('trending_history', tables)
            self.assertIn('processing_results', tables)
            self.assertIn('state_transitions', tables)
            self.assertIn('fetch_logs', tables)
    
    def test_connection_context_manager(self):
        """Test connection context manager"""
        with self.db.get_connection() as conn:
            self.assertIsNotNone(conn)
            cursor = conn.execute("SELECT 1")
            result = cursor.fetchone()
            self.assertEqual(result[0], 1)


class TestRepositoryStore(unittest.TestCase):
    """Test RepositoryStore class"""
    
    def setUp(self):
        """Create a temporary database for testing"""
        self.temp_db = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
        self.temp_db.close()
        self.db = Database(db_path=self.temp_db.name)
        self.store = RepositoryStore(self.db)
    
    def tearDown(self):
        """Clean up temporary database"""
        Path(self.temp_db.name).unlink(missing_ok=True)
    
    def test_upsert_repo(self):
        """Test upserting a repository"""
        repo_data = {
            'name': 'test/repo',
            'url': 'https://github.com/test/repo',
            'description': 'Test repository',
            'language': 'Python',
            'stars_today': '10',
            'total_stars': '100',
            'forks': '5'
        }
        
        repo_id = self.store.upsert_repo(repo_data)
        self.assertIsNotNone(repo_id)
        self.assertGreater(repo_id, 0)
        
        # Test update
        repo_data['description'] = 'Updated description'
        repo_id2 = self.store.upsert_repo(repo_data)
        self.assertEqual(repo_id, repo_id2)
    
    def test_add_trending_entry(self):
        """Test adding trending history entry"""
        repo_data = {
            'name': 'test/trending',
            'url': 'https://github.com/test/trending',
            'description': 'Trending repo'
        }
        
        repo_id = self.store.upsert_repo(repo_data)
        self.store.add_trending_entry(repo_id, 'daily', rank=1, stars_today='50')
        
        # Verify entry was added
        repos = self.store.get_trending_repos('daily')
        self.assertEqual(len(repos), 1)
        self.assertEqual(repos[0]['name'], 'test/trending')
    
    def test_save_processing_result(self):
        """Test saving processing result"""
        repo_data = {
            'name': 'test/processed',
            'url': 'https://github.com/test/processed',
            'description': 'Processed repo'
        }
        
        repo_id = self.store.upsert_repo(repo_data)
        self.store.save_processing_result(
            repo_id=repo_id,
            status='success',
            project_type='python',
            has_docker=True,
            setup_output='Setup successful',
            errors=[],
            duration_ms=1000
        )
        
        # Verify result was saved
        history = self.store.get_processing_history('test/processed')
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]['status'], 'success')
        self.assertEqual(history[0]['project_type'], 'python')
    
    def test_get_repo_by_name(self):
        """Test getting repository by name"""
        repo_data = {
            'name': 'test/findme',
            'url': 'https://github.com/test/findme',
            'description': 'Find me'
        }
        
        self.store.upsert_repo(repo_data)
        
        repo = self.store.get_repo_by_name('test/findme')
        self.assertIsNotNone(repo)
        self.assertEqual(repo['name'], 'test/findme')
        
        # Test not found
        not_found = self.store.get_repo_by_name('nonexistent/repo')
        self.assertIsNone(not_found)
    
    def test_search_repos(self):
        """Test searching repositories"""
        # Add test repos
        repos = [
            {'name': 'user/python-ml', 'url': 'https://github.com/user/python-ml', 
             'description': 'Machine learning in Python'},
            {'name': 'user/rust-cli', 'url': 'https://github.com/user/rust-cli', 
             'description': 'CLI tool in Rust'},
            {'name': 'user/ml-tools', 'url': 'https://github.com/user/ml-tools', 
             'description': 'Tools for ML'}
        ]
        
        for repo in repos:
            self.store.upsert_repo(repo)
        
        # Search by name
        results = self.store.search_repos('python')
        self.assertEqual(len(results), 1)
        
        # Search by description
        results = self.store.search_repos('ml')
        self.assertGreaterEqual(len(results), 2)
    
    def test_get_statistics(self):
        """Test getting statistics"""
        # Add test data
        for i in range(3):
            repo_data = {
                'name': f'test/repo{i}',
                'url': f'https://github.com/test/repo{i}',
                'language': 'Python' if i < 2 else 'JavaScript'
            }
            repo_id = self.store.upsert_repo(repo_data)
            self.store.save_processing_result(
                repo_id=repo_id,
                status='success' if i < 2 else 'failed'
            )
        
        stats = self.store.get_statistics()
        self.assertEqual(stats['total_repos'], 3)
        self.assertEqual(stats['total_processed'], 3)
        self.assertEqual(stats['success_count'], 2)
        self.assertEqual(stats['failed_count'], 1)
        self.assertIn('Python', stats['languages'])


class TestStorageService(unittest.TestCase):
    """Test StorageService class"""
    
    def setUp(self):
        """Create a temporary database for testing"""
        self.temp_db = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
        self.temp_db.close()
        self.service = StorageService(db_path=self.temp_db.name)
    
    def tearDown(self):
        """Clean up temporary database"""
        Path(self.temp_db.name).unlink(missing_ok=True)
    
    def test_save_trending_repos(self):
        """Test saving trending repos"""
        repos = [
            {
                'name': 'test/repo1',
                'url': 'https://github.com/test/repo1',
                'description': 'Test repo 1',
                'stars_today': '10'
            },
            {
                'name': 'test/repo2',
                'url': 'https://github.com/test/repo2',
                'description': 'Test repo 2',
                'stars_today': '20'
            }
        ]
        
        response = self.service.save_trending_repos(repos, 'daily')
        self.assertTrue(response.success)
        self.assertEqual(response.data['saved_count'], 2)
    
    def test_get_statistics(self):
        """Test getting statistics"""
        response = self.service.get_statistics()
        self.assertTrue(response.success)
        self.assertIn('total_repos', response.data)
        self.assertIn('languages', response.data)
    
    def test_search(self):
        """Test searching repos"""
        # Add a repo first
        repos = [{
            'name': 'test/searchme',
            'url': 'https://github.com/test/searchme',
            'description': 'Search test'
        }]
        self.service.save_trending_repos(repos, 'daily')
        
        response = self.service.search('searchme')
        self.assertTrue(response.success)
        self.assertGreater(response.data['count'], 0)


if __name__ == '__main__':
    unittest.main()
