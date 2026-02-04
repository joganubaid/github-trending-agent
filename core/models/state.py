"""
Repository state machine for tracking processing status.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any


class RepoState(Enum):
    """Repository processing states."""
    
    PENDING = "PENDING"
    FETCHING = "FETCHING"
    CLONING = "CLONING"
    CLONED = "CLONED"
    DETECTING = "DETECTING"
    BUILDING = "BUILDING"
    BUILD_SUCCESS = "BUILD_SUCCESS"
    BUILD_FAILED = "BUILD_FAILED"
    CLONE_FAILED = "CLONE_FAILED"
    SKIPPED = "SKIPPED"
    ERROR = "ERROR"


@dataclass
class StateTransition:
    """Represents a state transition."""
    
    from_state: Optional[RepoState]
    to_state: RepoState
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    details: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'from_state': self.from_state.value if self.from_state else None,
            'to_state': self.to_state.value,
            'timestamp': self.timestamp,
            'details': self.details
        }


class RepoStateTracker:
    """Tracks state transitions for repositories."""
    
    def __init__(self):
        """Initialize the state tracker."""
        self._states: Dict[str, RepoState] = {}
        self._history: Dict[str, List[StateTransition]] = {}
    
    def transition(self, repo_name: str, to_state: RepoState, details: Optional[str] = None):
        """
        Record a state transition.
        
        Args:
            repo_name: Repository name
            to_state: Target state
            details: Optional details about the transition
        """
        from_state = self._states.get(repo_name)
        
        transition = StateTransition(
            from_state=from_state,
            to_state=to_state,
            details=details
        )
        
        # Update current state
        self._states[repo_name] = to_state
        
        # Add to history
        if repo_name not in self._history:
            self._history[repo_name] = []
        self._history[repo_name].append(transition)
    
    def get_state(self, repo_name: str) -> Optional[RepoState]:
        """
        Get current state of a repository.
        
        Args:
            repo_name: Repository name
            
        Returns:
            Current state or None if not tracked
        """
        return self._states.get(repo_name)
    
    def get_history(self, repo_name: str) -> List[StateTransition]:
        """
        Get state transition history for a repository.
        
        Args:
            repo_name: Repository name
            
        Returns:
            List of state transitions
        """
        return self._history.get(repo_name, [])
    
    def list_by_state(self, state: RepoState) -> List[str]:
        """
        List all repositories in a given state.
        
        Args:
            state: The state to filter by
            
        Returns:
            List of repository names
        """
        return [
            repo_name for repo_name, repo_state in self._states.items()
            if repo_state == state
        ]
    
    def get_all_states(self) -> Dict[str, str]:
        """
        Get all tracked repository states.
        
        Returns:
            Dictionary mapping repo names to states
        """
        return {
            repo_name: state.value
            for repo_name, state in self._states.items()
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert tracker to dictionary.
        
        Returns:
            Dictionary representation
        """
        return {
            'states': self.get_all_states(),
            'history': {
                repo_name: [t.to_dict() for t in transitions]
                for repo_name, transitions in self._history.items()
            }
        }
