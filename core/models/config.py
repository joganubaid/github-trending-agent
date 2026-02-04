"""
Pydantic configuration models for validation.
"""

import sys
import os
import json
from pathlib import Path
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator


class AgentSettings(BaseModel):
    """Agent runtime settings."""
    
    workspace_directory: Optional[str] = Field(
        default=None,
        description="Directory where repositories are cloned"
    )
    max_repos_per_run: int = Field(
        default=2,
        ge=1,
        le=50,
        description="Maximum number of repositories to process per run"
    )
    timeout_seconds: int = Field(
        default=300,
        ge=30,
        le=3600,
        description="Timeout for operations in seconds"
    )
    cleanup_after_test: bool = Field(
        default=False,
        description="Whether to clean up repositories after testing"
    )
    
    def get_workspace_path(self) -> Path:
        """
        Get the workspace path, using platform-specific defaults if not set.
        
        Returns:
            Path to workspace directory
        """
        if self.workspace_directory:
            return Path(self.workspace_directory)
        
        # Platform-specific default
        if sys.platform == 'win32':
            base = os.environ.get('LOCALAPPDATA', 'C:\\')
            return Path(base) / 'github-trending-workspace'
        else:
            return Path.home() / '.github-trending-workspace'


class TrendingSettings(BaseModel):
    """Settings for fetching trending repositories."""
    
    language: Optional[str] = Field(
        default=None,
        description="Programming language filter"
    )
    since: str = Field(
        default="daily",
        description="Time period for trending repos"
    )
    keywords: List[str] = Field(
        default_factory=list,
        description="Keywords to filter repositories"
    )
    min_stars: int = Field(
        default=0,
        ge=0,
        description="Minimum stars filter"
    )
    
    @field_validator('since')
    @classmethod
    def validate_since(cls, v: str) -> str:
        """Validate since parameter."""
        if v not in ['daily', 'weekly', 'monthly']:
            raise ValueError('since must be one of: daily, weekly, monthly')
        return v


class ProjectTypeSettings(BaseModel):
    """Settings for which project types to process."""
    
    nodejs: bool = Field(default=True, description="Process Node.js projects")
    python: bool = Field(default=True, description="Process Python projects")
    docker: bool = Field(default=True, description="Process Docker projects")
    go: bool = Field(default=True, description="Process Go projects")
    rust: bool = Field(default=True, description="Process Rust projects")


class NotificationSettings(BaseModel):
    """Notification settings."""
    
    enabled: bool = Field(default=False, description="Enable notifications")
    notify_on_success: bool = Field(
        default=True,
        description="Send notification on successful completion"
    )
    notify_on_failure: bool = Field(
        default=True,
        description="Send notification on failure"
    )


class AppConfig(BaseModel):
    """Main application configuration."""
    
    agent_settings: AgentSettings = Field(default_factory=AgentSettings)
    trending_settings: TrendingSettings = Field(default_factory=TrendingSettings)
    project_types_to_process: ProjectTypeSettings = Field(
        default_factory=ProjectTypeSettings
    )
    notifications: NotificationSettings = Field(default_factory=NotificationSettings)
    
    @classmethod
    def load_from_file(cls, config_path: Path) -> 'AppConfig':
        """
        Load configuration from a JSON file.
        
        Args:
            config_path: Path to configuration file
            
        Returns:
            AppConfig instance
            
        Raises:
            FileNotFoundError: If config file doesn't exist
            ValueError: If config is invalid
        """
        if not config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")
        
        with open(config_path, 'r') as f:
            data = json.load(f)
        
        return cls(**data)
    
    def save_to_file(self, config_path: Path):
        """
        Save configuration to a JSON file.
        
        Args:
            config_path: Path to save configuration
        """
        config_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(config_path, 'w') as f:
            json.dump(
                self.model_dump(),
                f,
                indent=2
            )
    
    @classmethod
    def from_dict(cls, data: dict) -> 'AppConfig':
        """
        Create configuration from dictionary.
        
        Args:
            data: Configuration dictionary
            
        Returns:
            AppConfig instance
        """
        return cls(**data)
