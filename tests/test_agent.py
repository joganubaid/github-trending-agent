"""
Unit tests for GitHubTrendingAgent
"""

import unittest
import tempfile
import shutil
from pathlib import Path
import json
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from agent import GitHubTrendingAgent


class TestGitHubTrendingAgent(unittest.TestCase):
    """Test GitHubTrendingAgent class"""
    
    def setUp(self):
        """Set up test fixtures"""
        # Create temporary directory for tests
        self.temp_dir = tempfile.mkdtemp()
        
        # Create a test config file
        self.config_file = Path(self.temp_dir) / 'test_config.json'
        config = {
            "agent_settings": {
                "workspace_directory": str(Path(self.temp_dir) / "workspace"),
                "max_repos_per_run": 1,
                "timeout_seconds": 60,
                "cleanup_after_test": False
            },
            "trending_settings": {
                "language": None,
                "since": "daily",
                "keywords": []
            },
            "project_types_to_process": {
                "python": True
            }
        }
        with open(self.config_file, 'w') as f:
            json.dump(config, f)
    
    def tearDown(self):
        """Clean up test fixtures"""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_init(self):
        """Test agent initialization"""
        agent = GitHubTrendingAgent(str(self.config_file))
        self.assertIsNotNone(agent)
        self.assertTrue(agent.workspace.exists())
    
    def test_detect_available_tools(self):
        """Test tool detection"""
        agent = GitHubTrendingAgent(str(self.config_file))
        tools = agent.detect_available_tools()
        self.assertIsInstance(tools, list)
    
    def test_load_config(self):
        """Test config loading"""
        agent = GitHubTrendingAgent(str(self.config_file))
        config = agent.load_config(str(self.config_file))
        self.assertIsInstance(config, dict)
        self.assertIn('agent_settings', config)
    
    def test_invalid_repo_url(self):
        """Test that invalid URLs are rejected"""
        agent = GitHubTrendingAgent(str(self.config_file))
        
        # Test with invalid URL
        result = agent.clone_repo('http://malicious.com/../../etc/passwd', 'test/repo')
        self.assertIsNone(result)
    
    def test_invalid_repo_name(self):
        """Test that invalid repo names are rejected"""
        agent = GitHubTrendingAgent(str(self.config_file))
        
        # Test with invalid repo name
        result = agent.clone_repo('https://github.com/owner/repo', '../../../etc/passwd')
        self.assertIsNone(result)


if __name__ == '__main__':
    unittest.main()
