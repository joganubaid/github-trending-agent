"""
Unit tests for core models
"""

import unittest
import tempfile
import json
from pathlib import Path
from datetime import datetime

from core.models.response import AgentResponse, ErrorCode, ResponseMetadata
from core.models.state import RepoState, StateTransition, RepoStateTracker
from core.models.config import AppConfig, AgentSettings, TrendingSettings
from core.models.repo import Repository, ProcessedRepository, Contributor


class TestAgentResponse(unittest.TestCase):
    """Test AgentResponse model"""
    
    def test_ok_response(self):
        """Test creating a successful response"""
        data = {'test': 'data', 'count': 5}
        response = AgentResponse.ok(data=data, duration_ms=100)
        
        self.assertTrue(response.success)
        self.assertIsNone(response.error_code)
        self.assertIsNone(response.error_message)
        self.assertEqual(response.data, data)
        self.assertEqual(response.metadata.duration_ms, 100)
    
    def test_error_response(self):
        """Test creating an error response"""
        response = AgentResponse.error(
            code=ErrorCode.NOT_FOUND,
            message='Resource not found',
            duration_ms=50
        )
        
        self.assertFalse(response.success)
        self.assertEqual(response.error_code, ErrorCode.NOT_FOUND)
        self.assertEqual(response.error_message, 'Resource not found')
        self.assertIsNone(response.data)
        self.assertEqual(response.metadata.duration_ms, 50)
    
    def test_to_dict_success(self):
        """Test converting successful response to dict"""
        response = AgentResponse.ok(data={'key': 'value'})
        result = response.to_dict()
        
        self.assertTrue(result['success'])
        self.assertIsNone(result['error'])
        self.assertEqual(result['data'], {'key': 'value'})
        self.assertIn('metadata', result)
    
    def test_to_dict_error(self):
        """Test converting error response to dict"""
        response = AgentResponse.error(
            code=ErrorCode.TIMEOUT,
            message='Operation timed out'
        )
        result = response.to_dict()
        
        self.assertFalse(result['success'])
        self.assertIsNotNone(result['error'])
        self.assertEqual(result['error']['code'], 'TIMEOUT')
        self.assertEqual(result['error']['message'], 'Operation timed out')


class TestRepoState(unittest.TestCase):
    """Test repository state tracking"""
    
    def test_state_tracker_transition(self):
        """Test state transitions"""
        tracker = RepoStateTracker()
        
        # Initial transition
        tracker.transition('test/repo', RepoState.PENDING)
        self.assertEqual(tracker.get_state('test/repo'), RepoState.PENDING)
        
        # Second transition
        tracker.transition('test/repo', RepoState.CLONING)
        self.assertEqual(tracker.get_state('test/repo'), RepoState.CLONING)
        
        # Check history
        history = tracker.get_history('test/repo')
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0].to_state, RepoState.PENDING)
        self.assertEqual(history[1].to_state, RepoState.CLONING)
    
    def test_list_by_state(self):
        """Test listing repos by state"""
        tracker = RepoStateTracker()
        
        tracker.transition('repo1', RepoState.PENDING)
        tracker.transition('repo2', RepoState.PENDING)
        tracker.transition('repo3', RepoState.CLONING)
        
        pending = tracker.list_by_state(RepoState.PENDING)
        self.assertEqual(len(pending), 2)
        self.assertIn('repo1', pending)
        self.assertIn('repo2', pending)


class TestAppConfig(unittest.TestCase):
    """Test application configuration"""
    
    def test_load_from_file(self):
        """Test loading config from file"""
        # Create temp config file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            config_data = {
                'agent_settings': {
                    'max_repos_per_run': 5,
                    'timeout_seconds': 300
                },
                'trending_settings': {
                    'since': 'daily',
                    'keywords': ['test']
                }
            }
            json.dump(config_data, f)
            temp_path = Path(f.name)
        
        try:
            config = AppConfig.load_from_file(temp_path)
            self.assertEqual(config.agent_settings.max_repos_per_run, 5)
            self.assertEqual(config.trending_settings.since, 'daily')
        finally:
            temp_path.unlink()
    
    def test_agent_settings_validation(self):
        """Test agent settings validation"""
        # Valid settings
        settings = AgentSettings(max_repos_per_run=10, timeout_seconds=300)
        self.assertEqual(settings.max_repos_per_run, 10)
        
        # Invalid settings should raise validation error
        with self.assertRaises(Exception):
            AgentSettings(max_repos_per_run=100)  # > 50
    
    def test_trending_settings_validation(self):
        """Test trending settings validation"""
        # Valid settings
        settings = TrendingSettings(since='daily')
        self.assertEqual(settings.since, 'daily')
        
        # Invalid settings should raise validation error
        with self.assertRaises(Exception):
            TrendingSettings(since='invalid')


class TestRepository(unittest.TestCase):
    """Test repository models"""
    
    def test_repository_creation(self):
        """Test creating a repository"""
        repo = Repository(
            name='owner/repo',
            url='https://github.com/owner/repo',
            description='Test repo',
            language='Python'
        )
        
        self.assertEqual(repo.name, 'owner/repo')
        self.assertEqual(repo.language, 'Python')
    
    def test_repository_to_dict(self):
        """Test converting repository to dict"""
        repo = Repository(
            name='owner/repo',
            url='https://github.com/owner/repo',
            description='Test repo'
        )
        
        result = repo.to_dict()
        self.assertEqual(result['name'], 'owner/repo')
        self.assertEqual(result['url'], 'https://github.com/owner/repo')
    
    def test_processed_repository(self):
        """Test processed repository"""
        repo = ProcessedRepository(
            name='owner/repo',
            url='https://github.com/owner/repo',
            description='Test repo',
            state='BUILD_SUCCESS',
            project_type='python'
        )
        
        self.assertEqual(repo.state, 'BUILD_SUCCESS')
        self.assertEqual(repo.project_type, 'python')
        
        result = repo.to_dict()
        self.assertEqual(result['state'], 'BUILD_SUCCESS')
        self.assertEqual(result['project_type'], 'python')


if __name__ == '__main__':
    unittest.main()
