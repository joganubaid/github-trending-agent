"""
Unit tests for AppConfig and settings models.
"""

import pytest
import json
import tempfile
from pathlib import Path

from core.models.config import AppConfig, AgentSettings, TrendingSettings, ProjectTypeSettings, NotificationSettings
from pydantic import ValidationError


class TestAgentSettings:
    """Test AgentSettings model."""
    
    def test_default_values(self):
        """Test default agent settings values are sensible."""
        settings = AgentSettings()
        
        assert settings.workspace_directory is None  # None by default, get_workspace_path() provides the actual path
        assert settings.max_repos_per_run == 2  # Changed from 10 in actual implementation
        assert settings.timeout_seconds == 300
        assert settings.cleanup_after_test is False
    
    def test_custom_values(self):
        """Test creating settings with custom values."""
        settings = AgentSettings(
            workspace_directory="/tmp/test",
            max_repos_per_run=5,
            timeout_seconds=600,
            cleanup_after_test=True
        )
        
        assert settings.workspace_directory == "/tmp/test"
        assert settings.max_repos_per_run == 5
        assert settings.timeout_seconds == 600
        assert settings.cleanup_after_test is True
    
    def test_max_repos_validation_valid(self):
        """Test that valid max_repos_per_run values are accepted."""
        # Valid range: 1-50
        valid_values = [1, 10, 25, 50]
        
        for value in valid_values:
            settings = AgentSettings(max_repos_per_run=value)
            assert settings.max_repos_per_run == value
    
    def test_max_repos_validation_invalid_too_high(self):
        """Test that max_repos_per_run > 50 is rejected."""
        with pytest.raises(ValidationError):
            AgentSettings(max_repos_per_run=51)
        
        with pytest.raises(ValidationError):
            AgentSettings(max_repos_per_run=100)
    
    def test_max_repos_validation_invalid_zero(self):
        """Test that max_repos_per_run = 0 is rejected."""
        with pytest.raises(ValidationError):
            AgentSettings(max_repos_per_run=0)
    
    def test_timeout_validation_valid(self):
        """Test that valid timeout values are accepted."""
        # Valid range: 30-3600
        valid_values = [30, 300, 1800, 3600]
        
        for value in valid_values:
            settings = AgentSettings(timeout_seconds=value)
            assert settings.timeout_seconds == value
    
    def test_timeout_validation_invalid_too_low(self):
        """Test that timeout < 30 is rejected."""
        with pytest.raises(ValidationError):
            AgentSettings(timeout_seconds=29)
        
        with pytest.raises(ValidationError):
            AgentSettings(timeout_seconds=10)
    
    def test_timeout_validation_invalid_too_high(self):
        """Test that timeout > 3600 is rejected."""
        with pytest.raises(ValidationError):
            AgentSettings(timeout_seconds=3601)
        
        with pytest.raises(ValidationError):
            AgentSettings(timeout_seconds=5000)


class TestTrendingSettings:
    """Test TrendingSettings model."""
    
    def test_default_values(self):
        """Test default trending settings."""
        settings = TrendingSettings()
        
        assert settings.language is None
        assert settings.since == 'daily'
        assert settings.keywords == []
    
    def test_custom_values(self):
        """Test custom trending settings."""
        settings = TrendingSettings(
            language='python',
            since='weekly',
            keywords=['machine-learning', 'ai']
        )
        
        assert settings.language == 'python'
        assert settings.since == 'weekly'
        assert settings.keywords == ['machine-learning', 'ai']
    
    def test_since_validation_valid(self):
        """Test that valid 'since' values are accepted."""
        valid_values = ['daily', 'weekly', 'monthly']
        
        for value in valid_values:
            settings = TrendingSettings(since=value)
            assert settings.since == value
    
    def test_since_validation_invalid(self):
        """Test that invalid 'since' values are rejected."""
        with pytest.raises(ValidationError):
            TrendingSettings(since='invalid')
        
        with pytest.raises(ValidationError):
            TrendingSettings(since='yearly')


class TestProjectTypeSettings:
    """Test ProjectTypeSettings model."""
    
    def test_default_values(self):
        """Test default project type settings."""
        settings = ProjectTypeSettings()
        
        # All should default to True
        assert settings.python is True
        assert settings.nodejs is True
        assert settings.go is True
        assert settings.rust is True
        assert settings.docker is True
    
    def test_selective_enabling(self):
        """Test selectively enabling project types."""
        settings = ProjectTypeSettings(
            python=True,
            nodejs=True,
            go=False,
            rust=False,
            docker=True
        )
        
        assert settings.python is True
        assert settings.nodejs is True
        assert settings.go is False
        assert settings.rust is False
        assert settings.docker is True


class TestNotificationSettings:
    """Test NotificationSettings model."""
    
    def test_default_values(self):
        """Test default notification settings."""
        settings = NotificationSettings()
        
        assert settings.enabled is False
        assert settings.notify_on_success is True  # Changed in actual implementation
        assert settings.notify_on_failure is True


class TestAppConfig:
    """Test AppConfig model."""
    
    def test_default_config(self):
        """Test creating config with defaults."""
        config = AppConfig()
        
        assert isinstance(config.agent_settings, AgentSettings)
        assert isinstance(config.trending_settings, TrendingSettings)
        assert isinstance(config.project_types_to_process, ProjectTypeSettings)
        assert isinstance(config.notifications, NotificationSettings)  # Changed from notification_settings
    
    def test_custom_config(self):
        """Test creating config with custom settings."""
        config = AppConfig(
            agent_settings=AgentSettings(max_repos_per_run=5),
            trending_settings=TrendingSettings(language='python', since='weekly')
        )
        
        assert config.agent_settings.max_repos_per_run == 5
        assert config.trending_settings.language == 'python'
        assert config.trending_settings.since == 'weekly'
    
    def test_load_from_file_valid(self):
        """Test loading config from a valid JSON file."""
        # Create temporary config file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            config_data = {
                'agent_settings': {
                    'max_repos_per_run': 5,
                    'timeout_seconds': 600
                },
                'trending_settings': {
                    'language': 'python',
                    'since': 'daily',
                    'keywords': ['test']
                }
            }
            json.dump(config_data, f)
            temp_path = Path(f.name)
        
        try:
            config = AppConfig.load_from_file(temp_path)
            
            assert config.agent_settings.max_repos_per_run == 5
            assert config.agent_settings.timeout_seconds == 600
            assert config.trending_settings.language == 'python'
            assert config.trending_settings.since == 'daily'
            assert config.trending_settings.keywords == ['test']
        finally:
            temp_path.unlink()
    
    def test_load_from_file_partial(self):
        """Test loading config from file with partial settings."""
        # Create temporary config file with only some settings
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            config_data = {
                'agent_settings': {
                    'max_repos_per_run': 15
                }
            }
            json.dump(config_data, f)
            temp_path = Path(f.name)
        
        try:
            config = AppConfig.load_from_file(temp_path)
            
            # Should have custom max_repos_per_run
            assert config.agent_settings.max_repos_per_run == 15
            # Should have default timeout
            assert config.agent_settings.timeout_seconds == 300
            # Should have default trending settings
            assert config.trending_settings.since == 'daily'
        finally:
            temp_path.unlink()
    
    def test_load_from_file_missing(self):
        """Test that missing config file raises FileNotFoundError."""
        non_existent_path = Path('/tmp/does_not_exist_12345.json')
        
        # Should raise FileNotFoundError instead of returning defaults
        with pytest.raises(FileNotFoundError):
            AppConfig.load_from_file(non_existent_path)
    
    def test_save_to_file(self):
        """Test saving config to JSON file."""
        config = AppConfig(
            agent_settings=AgentSettings(
                max_repos_per_run=7,
                timeout_seconds=450
            ),
            trending_settings=TrendingSettings(
                language='rust',
                since='weekly'
            )
        )
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            temp_path = Path(f.name)
        
        try:
            config.save_to_file(temp_path)
            
            # Load and verify
            with open(temp_path, 'r') as f:
                data = json.load(f)
            
            assert data['agent_settings']['max_repos_per_run'] == 7
            assert data['agent_settings']['timeout_seconds'] == 450
            assert data['trending_settings']['language'] == 'rust'
            assert data['trending_settings']['since'] == 'weekly'
        finally:
            if temp_path.exists():
                temp_path.unlink()
    
    def test_config_validation_cascades(self):
        """Test that validation errors cascade from nested models."""
        with pytest.raises(ValidationError):
            AppConfig(
                agent_settings=AgentSettings(max_repos_per_run=100)  # Too high
            )
        
        with pytest.raises(ValidationError):
            AppConfig(
                trending_settings=TrendingSettings(since='invalid')
            )
