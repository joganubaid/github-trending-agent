"""
Shared pytest fixtures for all tests.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
import json
from unittest.mock import Mock, MagicMock

from core.models.config import AppConfig, AgentSettings, TrendingSettings
from core.services.clone_service import CloneService
from core.services.build_service import BuildService
from core.services.trending_service import TrendingService
from core.services.storage_service import StorageService
from core.storage.database import Database
from core.storage.repository import RepositoryStore


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    temp_path = tempfile.mkdtemp()
    yield Path(temp_path)
    # Cleanup
    if Path(temp_path).exists():
        shutil.rmtree(temp_path)


@pytest.fixture
def workspace(temp_dir):
    """Create a temporary workspace directory."""
    workspace_path = temp_dir / "workspace"
    workspace_path.mkdir(parents=True, exist_ok=True)
    return workspace_path


@pytest.fixture
def temp_db(temp_dir):
    """Create a temporary test database."""
    db_path = temp_dir / "test.db"
    db = Database(str(db_path))
    yield db
    # Cleanup is handled by temp_dir fixture


@pytest.fixture
def repo_store(temp_db):
    """Create a repository store with test database."""
    return RepositoryStore(temp_db)


@pytest.fixture
def storage_service(temp_dir):
    """Create a storage service with test database."""
    db_path = temp_dir / "test_storage.db"
    return StorageService(str(db_path))


@pytest.fixture
def clone_service(workspace):
    """Create a clone service with test workspace."""
    return CloneService(workspace)


@pytest.fixture
def build_service():
    """Create a build service."""
    return BuildService()


@pytest.fixture
def trending_service():
    """Create a trending service."""
    return TrendingService()


@pytest.fixture
def app_config(temp_dir):
    """Create a test app configuration."""
    config = AppConfig(
        agent_settings=AgentSettings(
            workspace_directory=str(temp_dir / "workspace"),
            max_repos_per_run=5,
            timeout_seconds=60
        ),
        trending_settings=TrendingSettings(
            since='daily'
        )
    )
    return config


@pytest.fixture
def config_file(temp_dir, app_config):
    """Create a temporary config file."""
    config_path = temp_dir / "test_config.json"
    with open(config_path, 'w') as f:
        json.dump({
            'agent_settings': {
                'workspace_directory': str(temp_dir / "workspace"),
                'max_repos_per_run': 5,
                'timeout_seconds': 60
            },
            'trending_settings': {
                'since': 'daily'
            }
        }, f)
    return config_path


@pytest.fixture
def sample_repo_data():
    """Sample repository data for testing."""
    return {
        'name': 'test/repo',
        'url': 'https://github.com/test/repo',
        'description': 'Test repository',
        'language': 'Python',
        'stars_today': '100',
        'total_stars': '1000',
        'forks': '50'
    }


@pytest.fixture
def sample_repos_list():
    """Sample list of repositories for testing."""
    return [
        {
            'name': 'owner1/repo1',
            'url': 'https://github.com/owner1/repo1',
            'description': 'Python repository',
            'language': 'Python',
            'stars_today': '50'
        },
        {
            'name': 'owner2/repo2',
            'url': 'https://github.com/owner2/repo2',
            'description': 'JavaScript repository',
            'language': 'JavaScript',
            'stars_today': '75'
        },
        {
            'name': 'owner3/repo3',
            'url': 'https://github.com/owner3/repo3',
            'description': 'Go repository',
            'language': 'Go',
            'stars_today': '100'
        }
    ]


@pytest.fixture
def mock_requests_get(monkeypatch):
    """Mock requests.get for network tests."""
    mock = Mock()
    mock.return_value.status_code = 200
    mock.return_value.text = '<html></html>'
    mock.return_value.json.return_value = {}
    monkeypatch.setattr('requests.get', mock)
    return mock


@pytest.fixture
def mock_subprocess_run(monkeypatch):
    """Mock subprocess.run for command execution tests."""
    mock = Mock()
    mock.return_value.returncode = 0
    mock.return_value.stdout = 'Success'
    mock.return_value.stderr = ''
    monkeypatch.setattr('subprocess.run', mock)
    return mock
