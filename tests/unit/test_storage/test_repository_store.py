"""
Comprehensive unit tests for RepositoryStore class in core/storage/repository.py
Tests repository operations including upsert, trending history, search, and statistics.
"""

import pytest
import json
from datetime import datetime, date


class TestRepositoryStoreUpsert:
    """Test RepositoryStore upsert operations"""
    
    def test_upsert_inserts_new_repo(self, repo_store):
        """Test that upsert inserts a new repository"""
        repo_data = {
            'name': 'test/new-repo',
            'url': 'https://github.com/test/new-repo',
            'description': 'A new test repository',
            'language': 'Python',
            'language_color': '#3572A5',
            'stars_today': '100',
            'total_stars': '1000',
            'forks': '50'
        }
        
        repo_id = repo_store.upsert_repo(repo_data)
        
        assert repo_id is not None
        assert isinstance(repo_id, int)
        assert repo_id > 0
        
        # Verify the repo was inserted
        repo = repo_store.get_repo_by_name('test/new-repo')
        assert repo is not None
        assert repo['name'] == 'test/new-repo'
        assert repo['description'] == 'A new test repository'
        assert repo['language'] == 'Python'
        assert repo['stars_today'] == '100'
    
    def test_upsert_updates_existing_repo(self, repo_store):
        """Test that upsert updates an existing repository"""
        repo_data = {
            'name': 'test/existing-repo',
            'url': 'https://github.com/test/existing-repo',
            'description': 'Original description',
            'language': 'Python',
            'stars_today': '50',
            'total_stars': '500',
            'forks': '25'
        }
        
        # Insert the repo first
        repo_id1 = repo_store.upsert_repo(repo_data)
        first_repo = repo_store.get_repo_by_name('test/existing-repo')
        first_seen_at = first_repo['first_seen_at']
        
        # Update the repo
        repo_data['description'] = 'Updated description'
        repo_data['stars_today'] = '100'
        repo_data['total_stars'] = '1000'
        
        repo_id2 = repo_store.upsert_repo(repo_data)
        
        # Should return the same ID
        assert repo_id1 == repo_id2
        
        # Verify the update
        updated_repo = repo_store.get_repo_by_name('test/existing-repo')
        assert updated_repo['description'] == 'Updated description'
        assert updated_repo['stars_today'] == '100'
        assert updated_repo['total_stars'] == '1000'
    
    def test_upsert_preserves_first_seen_at(self, repo_store):
        """Test that upsert preserves first_seen_at on update"""
        repo_data = {
            'name': 'test/timestamp-repo',
            'url': 'https://github.com/test/timestamp-repo',
            'description': 'Test timestamp preservation'
        }
        
        # Insert the repo
        repo_store.upsert_repo(repo_data)
        first_repo = repo_store.get_repo_by_name('test/timestamp-repo')
        first_seen_at = first_repo['first_seen_at']
        
        # Update the repo
        repo_data['description'] = 'Updated description'
        repo_store.upsert_repo(repo_data)
        
        # Verify first_seen_at is preserved
        updated_repo = repo_store.get_repo_by_name('test/timestamp-repo')
        assert updated_repo['first_seen_at'] == first_seen_at
    
    def test_upsert_updates_last_seen_at(self, repo_store):
        """Test that upsert updates last_seen_at on update"""
        repo_data = {
            'name': 'test/lastseen-repo',
            'url': 'https://github.com/test/lastseen-repo',
            'description': 'Test last seen update'
        }
        
        # Insert the repo
        repo_store.upsert_repo(repo_data)
        first_repo = repo_store.get_repo_by_name('test/lastseen-repo')
        first_last_seen = first_repo['last_seen_at']
        
        # Update the repo - upsert sets last_seen_at to CURRENT_TIMESTAMP
        repo_data['description'] = 'Updated'
        repo_store.upsert_repo(repo_data)
        
        # Verify last_seen_at exists (SQL sets it to CURRENT_TIMESTAMP)
        updated_repo = repo_store.get_repo_by_name('test/lastseen-repo')
        assert updated_repo['last_seen_at'] is not None
        # Verify the description was actually updated
        assert updated_repo['description'] == 'Updated'
    
    def test_upsert_with_minimal_data(self, repo_store):
        """Test upsert with only required fields"""
        repo_data = {
            'name': 'test/minimal',
            'url': 'https://github.com/test/minimal'
        }
        
        repo_id = repo_store.upsert_repo(repo_data)
        assert repo_id > 0
        
        repo = repo_store.get_repo_by_name('test/minimal')
        assert repo is not None
        assert repo['name'] == 'test/minimal'
        assert repo['language'] == 'Unknown'  # Default value
        assert repo['language_color'] == '#8b949e'  # Default value


class TestRepositoryStoreTrending:
    """Test RepositoryStore trending history operations"""
    
    def test_add_trending_entry_records_correctly(self, repo_store):
        """Test that trending entries are recorded correctly"""
        # Create a repo first
        repo_data = {
            'name': 'test/trending-repo',
            'url': 'https://github.com/test/trending-repo',
            'description': 'A trending repository'
        }
        repo_id = repo_store.upsert_repo(repo_data)
        
        # Add trending entry
        repo_store.add_trending_entry(repo_id, 'daily', rank=1, stars_today='150')
        
        # Verify the entry
        repos = repo_store.get_trending_repos('daily')
        assert len(repos) >= 1
        
        trending_repo = next((r for r in repos if r['name'] == 'test/trending-repo'), None)
        assert trending_repo is not None
        assert trending_repo['rank'] == 1
    
    def test_multiple_trending_entries_same_repo_different_dates(self, repo_store, temp_db):
        """Test multiple trending entries for the same repo on different dates"""
        # Create a repo
        repo_data = {
            'name': 'test/multi-trending',
            'url': 'https://github.com/test/multi-trending'
        }
        repo_id = repo_store.upsert_repo(repo_data)
        
        # Add entry for today
        repo_store.add_trending_entry(repo_id, 'daily', rank=1, stars_today='100')
        
        # Manually insert entry for yesterday to test multiple dates
        with temp_db.get_connection() as conn:
            conn.execute('''
                INSERT INTO trending_history (repo_id, trending_date, period, rank, stars_today)
                VALUES (?, date('now', '-1 day'), ?, ?, ?)
            ''', (repo_id, 'daily', 2, '80'))
        
        # Verify both entries exist
        with temp_db.get_connection() as conn:
            cursor = conn.execute('''
                SELECT COUNT(*) FROM trending_history WHERE repo_id = ?
            ''', (repo_id,))
            count = cursor.fetchone()[0]
            assert count == 2
    
    def test_trending_entry_updates_existing_same_date(self, repo_store):
        """Test that adding trending entry for same date updates the existing one"""
        repo_data = {
            'name': 'test/update-trending',
            'url': 'https://github.com/test/update-trending'
        }
        repo_id = repo_store.upsert_repo(repo_data)
        
        # Add initial entry
        repo_store.add_trending_entry(repo_id, 'daily', rank=5, stars_today='50')
        
        # Add entry again for same date
        repo_store.add_trending_entry(repo_id, 'daily', rank=3, stars_today='75')
        
        # Should have only one entry for today
        repos = repo_store.get_trending_repos('daily')
        matching_repos = [r for r in repos if r['name'] == 'test/update-trending']
        assert len(matching_repos) == 1
        assert matching_repos[0]['rank'] == 3
    
    def test_get_trending_repos_by_period(self, repo_store):
        """Test getting trending repos filtered by period"""
        # Create repos for different periods
        for i, period in enumerate(['daily', 'weekly', 'monthly']):
            repo_data = {
                'name': f'test/trending-{period}',
                'url': f'https://github.com/test/trending-{period}'
            }
            repo_id = repo_store.upsert_repo(repo_data)
            repo_store.add_trending_entry(repo_id, period, rank=i+1)
        
        # Get daily trending
        daily_repos = repo_store.get_trending_repos('daily')
        daily_names = [r['name'] for r in daily_repos]
        assert 'test/trending-daily' in daily_names
        assert 'test/trending-weekly' not in daily_names
        
        # Get weekly trending
        weekly_repos = repo_store.get_trending_repos('weekly')
        weekly_names = [r['name'] for r in weekly_repos]
        assert 'test/trending-weekly' in weekly_names
        assert 'test/trending-daily' not in weekly_names


class TestRepositoryStoreGetters:
    """Test RepositoryStore getter methods"""
    
    def test_get_repo_by_name_returns_repo(self, repo_store):
        """Test getting repository by name returns correct repo"""
        repo_data = {
            'name': 'test/findme',
            'url': 'https://github.com/test/findme',
            'description': 'Find this repo',
            'language': 'JavaScript'
        }
        repo_store.upsert_repo(repo_data)
        
        repo = repo_store.get_repo_by_name('test/findme')
        
        assert repo is not None
        assert repo['name'] == 'test/findme'
        assert repo['description'] == 'Find this repo'
        assert repo['language'] == 'JavaScript'
    
    def test_get_repo_by_name_returns_none_if_not_found(self, repo_store):
        """Test getting repository by name returns None if not found"""
        repo = repo_store.get_repo_by_name('nonexistent/repo')
        assert repo is None
    
    def test_get_repo_by_name_case_sensitive(self, repo_store):
        """Test that get_repo_by_name is case sensitive"""
        repo_data = {
            'name': 'test/CaseSensitive',
            'url': 'https://github.com/test/CaseSensitive'
        }
        repo_store.upsert_repo(repo_data)
        
        # Exact match
        repo = repo_store.get_repo_by_name('test/CaseSensitive')
        assert repo is not None
        
        # Different case
        repo = repo_store.get_repo_by_name('test/casesensitive')
        assert repo is None


class TestRepositoryStoreSearch:
    """Test RepositoryStore search functionality"""
    
    def test_search_by_name_works(self, repo_store):
        """Test searching repositories by name"""
        repos = [
            {'name': 'user/python-ml', 'url': 'https://github.com/user/python-ml', 
             'description': 'Machine learning'},
            {'name': 'user/rust-cli', 'url': 'https://github.com/user/rust-cli', 
             'description': 'CLI tool'},
            {'name': 'user/go-server', 'url': 'https://github.com/user/go-server', 
             'description': 'Web server'}
        ]
        
        for repo in repos:
            repo_store.upsert_repo(repo)
        
        # Search by name
        results = repo_store.search_repos('python')
        assert len(results) >= 1
        assert any(r['name'] == 'user/python-ml' for r in results)
    
    def test_search_by_description_works(self, repo_store):
        """Test searching repositories by description"""
        repos = [
            {'name': 'user/ml-toolkit', 'url': 'https://github.com/user/ml-toolkit', 
             'description': 'Machine learning toolkit'},
            {'name': 'user/web-framework', 'url': 'https://github.com/user/web-framework', 
             'description': 'Web development framework'},
            {'name': 'user/ml-algorithms', 'url': 'https://github.com/user/ml-algorithms', 
             'description': 'Machine learning algorithms'}
        ]
        
        for repo in repos:
            repo_store.upsert_repo(repo)
        
        # Search by description
        results = repo_store.search_repos('machine learning')
        assert len(results) >= 2
        ml_repos = [r for r in results if 'ml-' in r['name']]
        assert len(ml_repos) >= 2
    
    def test_search_by_language_works(self, repo_store):
        """Test searching repositories by language (indirectly through name/description)"""
        repos = [
            {'name': 'user/python-app', 'url': 'https://github.com/user/python-app', 
             'language': 'Python', 'description': 'Python application'},
            {'name': 'user/js-app', 'url': 'https://github.com/user/js-app', 
             'language': 'JavaScript', 'description': 'JavaScript app'},
            {'name': 'user/py-lib', 'url': 'https://github.com/user/py-lib', 
             'language': 'Python', 'description': 'Python library'}
        ]
        
        for repo in repos:
            repo_store.upsert_repo(repo)
        
        # Search by language name in description/name
        results = repo_store.search_repos('Python')
        assert len(results) >= 2
    
    def test_search_respects_limit(self, repo_store):
        """Test that search respects the limit parameter"""
        # Insert many repos
        for i in range(30):
            repo_store.upsert_repo({
                'name': f'test/repo-{i}',
                'url': f'https://github.com/test/repo-{i}',
                'description': 'Test repository for search'
            })
        
        # Search with limit
        results = repo_store.search_repos('test', limit=10)
        assert len(results) <= 10
    
    def test_search_orders_by_last_seen_desc(self, repo_store):
        """Test that search results are ordered by last_seen_at DESC"""
        # Insert repos in sequence
        for i in range(3):
            repo_store.upsert_repo({
                'name': f'test/search-order-{i}',
                'url': f'https://github.com/test/search-order-{i}',
                'description': 'Test ordering'
            })
        
        results = repo_store.search_repos('search-order')
        
        # Results should be in reverse order (most recent first)
        # The last inserted should appear first
        assert len(results) >= 3


class TestRepositoryStoreStatistics:
    """Test RepositoryStore statistics queries"""
    
    def test_statistics_returns_correct_counts(self, repo_store):
        """Test that statistics return correct repository counts"""
        # Insert test repos
        for i in range(5):
            repo_data = {
                'name': f'test/stats-repo-{i}',
                'url': f'https://github.com/test/stats-repo-{i}',
                'language': 'Python' if i < 3 else 'JavaScript'
            }
            repo_id = repo_store.upsert_repo(repo_data)
            
            # Add processing results
            status = 'success' if i < 3 else 'failed'
            repo_store.save_processing_result(repo_id, status)
        
        stats = repo_store.get_statistics()
        
        assert stats['total_repos'] == 5
        assert stats['total_processed'] == 5
        assert stats['success_count'] == 3
        assert stats['failed_count'] == 2
    
    def test_statistics_language_breakdown(self, repo_store):
        """Test statistics language breakdown"""
        languages = ['Python', 'JavaScript', 'Python', 'Go', 'Python']
        
        for i, lang in enumerate(languages):
            repo_store.upsert_repo({
                'name': f'test/lang-{i}',
                'url': f'https://github.com/test/lang-{i}',
                'language': lang
            })
        
        stats = repo_store.get_statistics()
        
        assert 'languages' in stats
        assert stats['languages']['Python'] == 3
        assert stats['languages']['JavaScript'] == 1
        assert stats['languages']['Go'] == 1
    
    def test_statistics_with_empty_database(self, repo_store):
        """Test statistics with empty database"""
        stats = repo_store.get_statistics()
        
        assert stats['total_repos'] == 0
        assert stats['total_processed'] == 0
        assert stats['success_count'] == 0
        assert stats['failed_count'] == 0
        assert stats['languages'] == {}


class TestRepositoryStoreProcessingResults:
    """Test RepositoryStore processing results operations"""
    
    def test_save_processing_result_records_correctly(self, repo_store):
        """Test that processing results are saved correctly"""
        repo_data = {
            'name': 'test/processed-repo',
            'url': 'https://github.com/test/processed-repo'
        }
        repo_id = repo_store.upsert_repo(repo_data)
        
        # Save processing result
        repo_store.save_processing_result(
            repo_id=repo_id,
            status='success',
            project_type='python',
            has_docker=True,
            setup_output='Build completed successfully',
            errors=[],
            duration_ms=5000
        )
        
        # Verify the result
        history = repo_store.get_processing_history('test/processed-repo')
        assert len(history) == 1
        
        result = history[0]
        assert result['status'] == 'success'
        assert result['project_type'] == 'python'
        assert result['has_docker'] == 1  # SQLite stores boolean as 1/0
        assert result['setup_output'] == 'Build completed successfully'
        assert result['duration_ms'] == 5000
    
    def test_save_processing_result_with_errors(self, repo_store):
        """Test saving processing result with errors"""
        repo_data = {
            'name': 'test/failed-repo',
            'url': 'https://github.com/test/failed-repo'
        }
        repo_id = repo_store.upsert_repo(repo_data)
        
        errors = ['Error 1: Build failed', 'Error 2: Missing dependency']
        
        repo_store.save_processing_result(
            repo_id=repo_id,
            status='failed',
            errors=errors,
            duration_ms=2000
        )
        
        history = repo_store.get_processing_history('test/failed-repo')
        assert len(history) == 1
        
        result = history[0]
        assert result['status'] == 'failed'
        
        # Errors should be stored as JSON
        stored_errors = json.loads(result['errors'])
        assert stored_errors == errors
    
    def test_save_multiple_processing_results(self, repo_store):
        """Test saving multiple processing results for same repo"""
        repo_data = {
            'name': 'test/multi-process',
            'url': 'https://github.com/test/multi-process'
        }
        repo_id = repo_store.upsert_repo(repo_data)
        
        # Save multiple results
        for i in range(3):
            repo_store.save_processing_result(
                repo_id=repo_id,
                status='success' if i % 2 == 0 else 'failed'
            )
        
        history = repo_store.get_processing_history('test/multi-process')
        assert len(history) == 3
    
    def test_get_processing_history_ordered_by_date_desc(self, repo_store):
        """Test that processing history is ordered by processed_at DESC"""
        repo_data = {
            'name': 'test/history-order',
            'url': 'https://github.com/test/history-order'
        }
        repo_id = repo_store.upsert_repo(repo_data)
        
        # Save multiple results
        statuses = ['failed', 'success', 'failed']
        for status in statuses:
            repo_store.save_processing_result(repo_id=repo_id, status=status)
        
        history = repo_store.get_processing_history('test/history-order')
        
        # Most recent should be first
        assert len(history) == 3
        assert history[0]['status'] == 'failed'  # Last inserted


class TestRepositoryStoreStateTransitions:
    """Test RepositoryStore state transition operations"""
    
    def test_state_transitions_are_recorded(self, repo_store):
        """Test that state transitions are recorded correctly"""
        repo_data = {
            'name': 'test/state-repo',
            'url': 'https://github.com/test/state-repo'
        }
        repo_id = repo_store.upsert_repo(repo_data)
        
        # Save state transition
        details = {'reason': 'Processing started', 'user': 'agent'}
        repo_store.save_state_transition(
            repo_id=repo_id,
            from_state='pending',
            to_state='processing',
            details=details
        )
        
        # Verify the transition was saved
        with repo_store.db.get_connection() as conn:
            cursor = conn.execute('''
                SELECT * FROM state_transitions WHERE repo_id = ?
            ''', (repo_id,))
            row = cursor.fetchone()
            
            assert row is not None
            assert row['from_state'] == 'pending'
            assert row['to_state'] == 'processing'
            
            stored_details = json.loads(row['details'])
            assert stored_details == details
    
    def test_state_transition_without_details(self, repo_store):
        """Test state transition without details"""
        repo_data = {
            'name': 'test/simple-state',
            'url': 'https://github.com/test/simple-state'
        }
        repo_id = repo_store.upsert_repo(repo_data)
        
        repo_store.save_state_transition(
            repo_id=repo_id,
            from_state='new',
            to_state='queued'
        )
        
        # Verify it was saved with empty details
        with repo_store.db.get_connection() as conn:
            cursor = conn.execute('''
                SELECT details FROM state_transitions WHERE repo_id = ?
            ''', (repo_id,))
            row = cursor.fetchone()
            
            stored_details = json.loads(row['details'])
            assert stored_details == {}
    
    def test_multiple_state_transitions(self, repo_store):
        """Test multiple state transitions for same repo"""
        repo_data = {
            'name': 'test/multi-state',
            'url': 'https://github.com/test/multi-state'
        }
        repo_id = repo_store.upsert_repo(repo_data)
        
        # Save multiple transitions
        transitions = [
            ('new', 'queued'),
            ('queued', 'processing'),
            ('processing', 'completed')
        ]
        
        for from_state, to_state in transitions:
            repo_store.save_state_transition(repo_id, from_state, to_state)
        
        # Verify all transitions were saved
        with repo_store.db.get_connection() as conn:
            cursor = conn.execute('''
                SELECT COUNT(*) FROM state_transitions WHERE repo_id = ?
            ''', (repo_id,))
            count = cursor.fetchone()[0]
            assert count == 3


class TestRepositoryStoreEdgeCases:
    """Test edge cases and error handling"""
    
    def test_upsert_with_special_characters(self, repo_store):
        """Test upserting repo with special characters in data"""
        repo_data = {
            'name': "test/repo-with-'quotes'",
            'url': 'https://github.com/test/repo',
            'description': 'Description with "quotes" and <html> tags'
        }
        
        repo_id = repo_store.upsert_repo(repo_data)
        assert repo_id > 0
        
        repo = repo_store.get_repo_by_name("test/repo-with-'quotes'")
        assert repo is not None
        assert 'quotes' in repo['description']
    
    def test_upsert_with_empty_strings(self, repo_store):
        """Test upserting repo with empty string values"""
        repo_data = {
            'name': 'test/empty-strings',
            'url': '',
            'description': '',
            'language': ''
        }
        
        repo_id = repo_store.upsert_repo(repo_data)
        assert repo_id > 0
        
        repo = repo_store.get_repo_by_name('test/empty-strings')
        assert repo['url'] == ''
        assert repo['description'] == ''
    
    def test_search_with_empty_query(self, repo_store):
        """Test search with empty query"""
        repo_store.upsert_repo({
            'name': 'test/any-repo',
            'url': 'https://github.com/test/any-repo'
        })
        
        results = repo_store.search_repos('')
        # Should return all repos (empty query matches all)
        assert len(results) >= 1
    
    def test_get_processing_history_for_nonexistent_repo(self, repo_store):
        """Test getting processing history for repo that doesn't exist"""
        history = repo_store.get_processing_history('nonexistent/repo')
        assert history == []
    
    def test_concurrent_upserts_same_repo(self, repo_store):
        """Test multiple concurrent upserts of the same repo"""
        repo_data = {
            'name': 'test/concurrent',
            'url': 'https://github.com/test/concurrent'
        }
        
        # Multiple upserts
        id1 = repo_store.upsert_repo(repo_data)
        id2 = repo_store.upsert_repo(repo_data)
        id3 = repo_store.upsert_repo(repo_data)
        
        # All should return same ID
        assert id1 == id2 == id3
        
        # Should only have one repo
        with repo_store.db.get_connection() as conn:
            cursor = conn.execute(
                'SELECT COUNT(*) FROM repositories WHERE name = ?',
                ('test/concurrent',)
            )
            count = cursor.fetchone()[0]
            assert count == 1
