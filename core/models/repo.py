"""
Repository data models.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any


@dataclass
class Contributor:
    """Repository contributor information."""
    
    username: str
    avatar: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'username': self.username,
            'avatar': self.avatar
        }


@dataclass
class Repository:
    """Basic repository information."""
    
    name: str
    url: str
    description: str = ""
    language: Optional[str] = None
    language_color: Optional[str] = None
    stars_today: Optional[str] = None
    total_stars: Optional[int] = None
    forks: Optional[int] = None
    built_by: List[Contributor] = field(default_factory=list)
    fetched_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'name': self.name,
            'url': self.url,
            'description': self.description,
            'language': self.language,
            'language_color': self.language_color,
            'stars_today': self.stars_today,
            'total_stars': self.total_stars,
            'forks': self.forks,
            'built_by': [c.to_dict() for c in self.built_by],
            'fetched_at': self.fetched_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Repository':
        """Create from dictionary."""
        built_by = [
            Contributor(**c) if isinstance(c, dict) else c
            for c in data.get('built_by', [])
        ]
        
        return cls(
            name=data['name'],
            url=data['url'],
            description=data.get('description', ''),
            language=data.get('language'),
            language_color=data.get('language_color'),
            stars_today=data.get('stars_today'),
            total_stars=data.get('total_stars'),
            forks=data.get('forks'),
            built_by=built_by,
            fetched_at=data.get('fetched_at', datetime.now().isoformat())
        )


@dataclass
class ProcessedRepository(Repository):
    """Repository with processing information."""
    
    state: Optional[str] = None
    project_type: Optional[str] = None
    has_docker: bool = False
    setup_output: str = ""
    errors: List[str] = field(default_factory=list)
    processed_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        base = super().to_dict()
        base.update({
            'state': self.state,
            'project_type': self.project_type,
            'has_docker': self.has_docker,
            'setup_output': self.setup_output,
            'errors': self.errors,
            'processed_at': self.processed_at
        })
        return base
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ProcessedRepository':
        """Create from dictionary."""
        built_by = [
            Contributor(**c) if isinstance(c, dict) else c
            for c in data.get('built_by', [])
        ]
        
        return cls(
            name=data['name'],
            url=data['url'],
            description=data.get('description', ''),
            language=data.get('language'),
            language_color=data.get('language_color'),
            stars_today=data.get('stars_today'),
            total_stars=data.get('total_stars'),
            forks=data.get('forks'),
            built_by=built_by,
            fetched_at=data.get('fetched_at', datetime.now().isoformat()),
            state=data.get('state'),
            project_type=data.get('project_type'),
            has_docker=data.get('has_docker', False),
            setup_output=data.get('setup_output', ''),
            errors=data.get('errors', []),
            processed_at=data.get('processed_at', datetime.now().isoformat())
        )
