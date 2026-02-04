"""
Unit tests for Repository models.
"""

import pytest
from datetime import datetime

from core.models.repo import Repository, ProcessedRepository, Contributor


class TestContributor:
    """Test Contributor model."""
    
    def test_create_contributor(self):
        """Test creating a contributor."""
        contributor = Contributor(
            username='testuser',
            avatar='https://avatars.githubusercontent.com/u/123'
        )
        
        assert contributor.username == 'testuser'
        assert contributor.avatar == 'https://avatars.githubusercontent.com/u/123'
    
    def test_contributor_to_dict(self):
        """Test converting contributor to dict."""
        contributor = Contributor(
            username='testuser',
            avatar='https://avatars.githubusercontent.com/u/123'
        )
        
        result = contributor.to_dict()
        
        assert isinstance(result, dict)
        assert result['username'] == 'testuser'
        assert result['avatar'] == 'https://avatars.githubusercontent.com/u/123'


class TestRepository:
    """Test Repository model."""
    
    def test_create_repository_minimal(self):
        """Test creating a repository with minimal fields."""
        repo = Repository(
            name='owner/repo',
            url='https://github.com/owner/repo'
        )
        
        assert repo.name == 'owner/repo'
        assert repo.url == 'https://github.com/owner/repo'
        assert repo.description == ''  # Default is empty string, not None
        assert repo.language is None
    
    def test_create_repository_full(self):
        """Test creating a repository with all fields."""
        repo = Repository(
            name='owner/repo',
            url='https://github.com/owner/repo',
            description='Test repository',
            language='Python',
            language_color='#3572A5',
            stars_today='100',
            total_stars='1000',
            forks='50',
            fetched_at='2024-01-01T12:00:00'
        )
        
        assert repo.name == 'owner/repo'
        assert repo.url == 'https://github.com/owner/repo'
        assert repo.description == 'Test repository'
        assert repo.language == 'Python'
        assert repo.language_color == '#3572A5'
        assert repo.stars_today == '100'
        assert repo.total_stars == '1000'
        assert repo.forks == '50'
        assert repo.fetched_at == '2024-01-01T12:00:00'
    
    def test_repository_to_dict(self):
        """Test converting repository to dict."""
        repo = Repository(
            name='owner/repo',
            url='https://github.com/owner/repo',
            description='Test repository',
            language='JavaScript',
            stars_today='50'
        )
        
        result = repo.to_dict()
        
        assert isinstance(result, dict)
        assert result['name'] == 'owner/repo'
        assert result['url'] == 'https://github.com/owner/repo'
        assert result['description'] == 'Test repository'
        assert result['language'] == 'JavaScript'
        assert result['stars_today'] == '50'
    
    def test_repository_with_built_by(self):
        """Test repository with built_by list."""
        built_by = [
            Contributor(username='user1', avatar='https://github.com/user1.png'),
            Contributor(username='user2', avatar='https://github.com/user2.png')
        ]
        
        repo = Repository(
            name='owner/repo',
            url='https://github.com/owner/repo',
            built_by=built_by
        )
        
        assert len(repo.built_by) == 2
        assert repo.built_by[0].username == 'user1'
        assert repo.built_by[1].username == 'user2'


class TestProcessedRepository:
    """Test ProcessedRepository model."""
    
    def test_create_processed_repository(self):
        """Test creating a processed repository."""
        repo = ProcessedRepository(
            name='owner/repo',
            url='https://github.com/owner/repo',
            description='Test repo',
            state='BUILD_SUCCESS',
            project_type='python'
        )
        
        assert repo.name == 'owner/repo'
        assert repo.state == 'BUILD_SUCCESS'
        assert repo.project_type == 'python'
    
    def test_processed_repository_all_states(self):
        """Test processed repository with different states."""
        states = [
            'PENDING',
            'CLONING',
            'CLONED',
            'DETECTING',
            'BUILDING',
            'BUILD_SUCCESS',
            'BUILD_FAILED',
            'CLONE_FAILED',
            'SKIPPED',
            'ERROR'
        ]
        
        for state in states:
            repo = ProcessedRepository(
                name='owner/repo',
                url='https://github.com/owner/repo',
                state=state
            )
            assert repo.state == state
    
    def test_processed_repository_project_types(self):
        """Test processed repository with different project types."""
        project_types = ['python', 'nodejs', 'go', 'rust', 'docker', 'unknown']
        
        for project_type in project_types:
            repo = ProcessedRepository(
                name='owner/repo',
                url='https://github.com/owner/repo',
                project_type=project_type
            )
            assert repo.project_type == project_type
    
    def test_processed_repository_with_docker(self):
        """Test processed repository with Docker support."""
        repo = ProcessedRepository(
            name='owner/repo',
            url='https://github.com/owner/repo',
            project_type='nodejs',
            has_docker=True
        )
        
        assert repo.has_docker is True
        assert repo.project_type == 'nodejs'
    
    def test_processed_repository_to_dict(self):
        """Test converting processed repository to dict."""
        repo = ProcessedRepository(
            name='owner/repo',
            url='https://github.com/owner/repo',
            description='Test repo',
            language='Python',
            state='BUILD_SUCCESS',
            project_type='python',
            has_docker=True,
            setup_output='Build successful'
        )
        
        result = repo.to_dict()
        
        assert isinstance(result, dict)
        assert result['name'] == 'owner/repo'
        assert result['state'] == 'BUILD_SUCCESS'
        assert result['project_type'] == 'python'
        assert result['has_docker'] is True
        assert result['setup_output'] == 'Build successful'
    
    def test_processed_repository_with_errors(self):
        """Test processed repository with error information."""
        errors = ['Error 1', 'Error 2']
        
        repo = ProcessedRepository(
            name='owner/repo',
            url='https://github.com/owner/repo',
            state='BUILD_FAILED',
            errors=errors
        )
        
        assert repo.state == 'BUILD_FAILED'
        assert repo.errors == errors
        
        result = repo.to_dict()
        assert result['errors'] == errors
    
    def test_processed_repository_inherits_from_repository(self):
        """Test that ProcessedRepository inherits Repository fields."""
        repo = ProcessedRepository(
            name='owner/repo',
            url='https://github.com/owner/repo',
            description='Test repository',
            language='Go',
            stars_today='200',
            total_stars='5000',
            state='CLONED',
            project_type='go'
        )
        
        # Should have both base and extended fields
        assert repo.name == 'owner/repo'
        assert repo.description == 'Test repository'
        assert repo.language == 'Go'
        assert repo.stars_today == '200'
        assert repo.state == 'CLONED'
        assert repo.project_type == 'go'
    
    def test_multiple_project_types_detected(self):
        """Test repository with multiple project types."""
        repo = ProcessedRepository(
            name='owner/repo',
            url='https://github.com/owner/repo',
            project_type='nodejs',
            has_docker=True,
            setup_output='Detected: package.json, Dockerfile'
        )
        
        # Primary type is nodejs, but has Docker too
        assert repo.project_type == 'nodejs'
        assert repo.has_docker is True
