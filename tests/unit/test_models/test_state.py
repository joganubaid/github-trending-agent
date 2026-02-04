"""
Unit tests for state machine and state tracking.
"""

import pytest
from datetime import datetime

from core.models.state import RepoState, StateTransition, RepoStateTracker


class TestRepoState:
    """Test RepoState enum."""
    
    def test_all_states_exist(self):
        """Test that all 11 required states exist."""
        required_states = [
            'PENDING',
            'FETCHING',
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
        
        for state_name in required_states:
            assert hasattr(RepoState, state_name), f"Missing state: {state_name}"
            assert RepoState[state_name].value == state_name
    
    def test_terminal_states(self):
        """Test that terminal states are correctly identified."""
        terminal_states = {
            RepoState.BUILD_SUCCESS,
            RepoState.BUILD_FAILED,
            RepoState.CLONE_FAILED,
            RepoState.SKIPPED,
            RepoState.ERROR
        }
        
        # All states should be present
        for state in terminal_states:
            assert state in RepoState


class TestStateTransition:
    """Test StateTransition model."""
    
    def test_create_transition(self):
        """Test creating a state transition."""
        transition = StateTransition(
            from_state=RepoState.PENDING,
            to_state=RepoState.CLONING,
            details='Starting clone'
        )
        
        assert transition.from_state == RepoState.PENDING
        assert transition.to_state == RepoState.CLONING
        assert transition.details == 'Starting clone'
        assert transition.timestamp is not None
    
    def test_create_initial_transition(self):
        """Test creating initial transition with no from_state."""
        transition = StateTransition(
            from_state=None,
            to_state=RepoState.PENDING
        )
        
        assert transition.from_state is None
        assert transition.to_state == RepoState.PENDING
    
    def test_to_dict(self):
        """Test StateTransition.to_dict()."""
        transition = StateTransition(
            from_state=RepoState.CLONING,
            to_state=RepoState.CLONED,
            details='Clone successful'
        )
        
        result = transition.to_dict()
        
        assert isinstance(result, dict)
        assert result['from_state'] == 'CLONING'
        assert result['to_state'] == 'CLONED'
        assert result['details'] == 'Clone successful'
        assert 'timestamp' in result
    
    def test_to_dict_no_from_state(self):
        """Test to_dict() with no from_state."""
        transition = StateTransition(
            from_state=None,
            to_state=RepoState.PENDING
        )
        
        result = transition.to_dict()
        
        assert result['from_state'] is None
        assert result['to_state'] == 'PENDING'


class TestRepoStateTracker:
    """Test RepoStateTracker."""
    
    def test_create_tracker(self):
        """Test creating a state tracker."""
        tracker = RepoStateTracker()
        
        assert tracker is not None
        assert tracker._states == {}
        assert tracker._history == {}
    
    def test_single_transition(self):
        """Test recording a single state transition."""
        tracker = RepoStateTracker()
        
        tracker.transition('test/repo', RepoState.PENDING)
        
        state = tracker.get_state('test/repo')
        assert state == RepoState.PENDING
    
    def test_multiple_transitions(self):
        """Test recording multiple state transitions."""
        tracker = RepoStateTracker()
        
        tracker.transition('test/repo', RepoState.PENDING)
        tracker.transition('test/repo', RepoState.CLONING)
        tracker.transition('test/repo', RepoState.CLONED)
        
        state = tracker.get_state('test/repo')
        assert state == RepoState.CLONED
    
    def test_transition_history(self):
        """Test that state transitions are tracked with history."""
        tracker = RepoStateTracker()
        
        tracker.transition('test/repo', RepoState.PENDING)
        tracker.transition('test/repo', RepoState.CLONING, details='Starting clone')
        tracker.transition('test/repo', RepoState.CLONED, details='Clone complete')
        
        history = tracker.get_history('test/repo')
        
        assert len(history) == 3
        assert history[0].to_state == RepoState.PENDING
        assert history[1].to_state == RepoState.CLONING
        assert history[1].details == 'Starting clone'
        assert history[2].to_state == RepoState.CLONED
        assert history[2].details == 'Clone complete'
    
    def test_get_state_not_found(self):
        """Test getting state for untracked repo."""
        tracker = RepoStateTracker()
        
        state = tracker.get_state('unknown/repo')
        
        assert state is None
    
    def test_get_history_empty(self):
        """Test getting history for untracked repo."""
        tracker = RepoStateTracker()
        
        history = tracker.get_history('unknown/repo')
        
        assert history == []
    
    def test_list_by_state(self):
        """Test listing repos by state."""
        tracker = RepoStateTracker()
        
        tracker.transition('repo1', RepoState.PENDING)
        tracker.transition('repo2', RepoState.PENDING)
        tracker.transition('repo3', RepoState.CLONING)
        tracker.transition('repo4', RepoState.BUILD_SUCCESS)
        
        pending = tracker.list_by_state(RepoState.PENDING)
        cloning = tracker.list_by_state(RepoState.CLONING)
        success = tracker.list_by_state(RepoState.BUILD_SUCCESS)
        
        assert len(pending) == 2
        assert 'repo1' in pending
        assert 'repo2' in pending
        assert len(cloning) == 1
        assert 'repo3' in cloning
        assert len(success) == 1
        assert 'repo4' in success
    
    def test_list_by_state_empty(self):
        """Test listing repos by state when none exist."""
        tracker = RepoStateTracker()
        
        tracker.transition('repo1', RepoState.PENDING)
        
        result = tracker.list_by_state(RepoState.BUILD_SUCCESS)
        
        assert result == []
    
    def test_get_all_states(self):
        """Test getting all tracked repository states."""
        tracker = RepoStateTracker()
        
        tracker.transition('repo1', RepoState.PENDING)
        tracker.transition('repo2', RepoState.CLONING)
        tracker.transition('repo3', RepoState.BUILD_SUCCESS)
        
        all_states = tracker.get_all_states()
        
        assert len(all_states) == 3
        assert all_states['repo1'] == 'PENDING'
        assert all_states['repo2'] == 'CLONING'
        assert all_states['repo3'] == 'BUILD_SUCCESS'
    
    def test_to_dict(self):
        """Test state tracker serializes to dict."""
        tracker = RepoStateTracker()
        
        tracker.transition('repo1', RepoState.PENDING, details='Queued')
        tracker.transition('repo1', RepoState.CLONING, details='Cloning')
        tracker.transition('repo2', RepoState.PENDING)
        
        result = tracker.to_dict()
        
        assert isinstance(result, dict)
        assert 'states' in result
        assert 'history' in result
        assert result['states']['repo1'] == 'CLONING'
        assert result['states']['repo2'] == 'PENDING'
        assert len(result['history']['repo1']) == 2
        assert len(result['history']['repo2']) == 1
    
    def test_multiple_repos_independent(self):
        """Test that multiple repos are tracked independently."""
        tracker = RepoStateTracker()
        
        tracker.transition('repo1', RepoState.PENDING)
        tracker.transition('repo1', RepoState.CLONING)
        tracker.transition('repo2', RepoState.PENDING)
        tracker.transition('repo2', RepoState.BUILD_SUCCESS)
        
        state1 = tracker.get_state('repo1')
        state2 = tracker.get_state('repo2')
        
        assert state1 == RepoState.CLONING
        assert state2 == RepoState.BUILD_SUCCESS
        
        history1 = tracker.get_history('repo1')
        history2 = tracker.get_history('repo2')
        
        assert len(history1) == 2
        assert len(history2) == 2
        assert history1 != history2
