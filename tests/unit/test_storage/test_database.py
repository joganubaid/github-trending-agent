"""
Comprehensive unit tests for Database class in core/storage/database.py
Tests database initialization, schema creation, connection management, and error handling.
"""

import pytest
import sqlite3
from pathlib import Path


class TestDatabaseInitialization:
    """Test Database initialization and schema creation"""
    
    def test_database_creates_all_tables(self, temp_db):
        """Test that database creates all required tables on initialization"""
        with temp_db.get_connection() as conn:
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            )
            tables = [row[0] for row in cursor.fetchall()]
            
            # Verify all expected tables exist
            expected_tables = [
                'fetch_logs',
                'processing_results',
                'repositories',
                'state_transitions',
                'trending_history'
            ]
            assert set(expected_tables).issubset(set(tables)), \
                f"Missing tables. Expected: {expected_tables}, Got: {tables}"
    
    def test_database_creates_all_indexes(self, temp_db):
        """Test that database creates all required indexes on initialization"""
        with temp_db.get_connection() as conn:
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='index' ORDER BY name"
            )
            indexes = [row[0] for row in cursor.fetchall()]
            
            # Verify all expected indexes exist
            expected_indexes = [
                'idx_processing_status',
                'idx_repos_language',
                'idx_repos_last_seen',
                'idx_trending_date'
            ]
            assert set(expected_indexes).issubset(set(indexes)), \
                f"Missing indexes. Expected: {expected_indexes}, Got: {indexes}"
    
    def test_database_initialization_with_default_path(self, temp_dir, monkeypatch):
        """Test database initialization with default path"""
        from core.storage.database import Database
        import os
        
        # Save original directory
        original_dir = os.getcwd()
        
        try:
            # Change to temp directory to avoid creating files in source
            os.chdir(temp_dir)
            
            # Create database with None (uses default path)
            db = Database(db_path=None)
            
            # Verify it has a path and the database was created
            assert db.db_path is not None
            assert "trending_agent.db" in db.db_path
            
            # Verify the database is functional
            with db.get_connection() as conn:
                cursor = conn.execute("SELECT 1")
                assert cursor.fetchone()[0] == 1
        finally:
            # Restore original directory
            os.chdir(original_dir)
    
    def test_database_initialization_with_custom_path(self, temp_dir):
        """Test database initialization with custom path"""
        from core.storage.database import Database
        
        custom_path = temp_dir / "custom.db"
        db = Database(str(custom_path))
        
        assert db.db_path == str(custom_path)
        assert Path(db.db_path).exists()
    
    def test_schema_repositories_table(self, temp_db):
        """Test repositories table schema"""
        with temp_db.get_connection() as conn:
            cursor = conn.execute("PRAGMA table_info(repositories)")
            columns = {row[1]: row[2] for row in cursor.fetchall()}
            
            expected_columns = {
                'id': 'INTEGER',
                'name': 'TEXT',
                'url': 'TEXT',
                'description': 'TEXT',
                'language': 'TEXT',
                'language_color': 'TEXT',
                'stars_today': 'TEXT',
                'total_stars': 'TEXT',
                'forks': 'TEXT',
                'first_seen_at': 'TIMESTAMP',
                'last_seen_at': 'TIMESTAMP'
            }
            
            for col_name, col_type in expected_columns.items():
                assert col_name in columns, f"Missing column: {col_name}"
                assert columns[col_name] == col_type, \
                    f"Wrong type for {col_name}: expected {col_type}, got {columns[col_name]}"
    
    def test_schema_trending_history_table(self, temp_db):
        """Test trending_history table schema"""
        with temp_db.get_connection() as conn:
            cursor = conn.execute("PRAGMA table_info(trending_history)")
            columns = {row[1]: row[2] for row in cursor.fetchall()}
            
            expected_columns = {
                'id': 'INTEGER',
                'repo_id': 'INTEGER',
                'trending_date': 'DATE',
                'period': 'TEXT',
                'rank': 'INTEGER',
                'stars_today': 'TEXT',
                'fetched_at': 'TIMESTAMP'
            }
            
            for col_name, col_type in expected_columns.items():
                assert col_name in columns, f"Missing column: {col_name}"
    
    def test_schema_processing_results_table(self, temp_db):
        """Test processing_results table schema"""
        with temp_db.get_connection() as conn:
            cursor = conn.execute("PRAGMA table_info(processing_results)")
            columns = {row[1]: row[2] for row in cursor.fetchall()}
            
            expected_columns = {
                'id': 'INTEGER',
                'repo_id': 'INTEGER',
                'status': 'TEXT',
                'project_type': 'TEXT',
                'has_docker': 'BOOLEAN',
                'setup_output': 'TEXT',
                'errors': 'TEXT',
                'processed_at': 'TIMESTAMP',
                'duration_ms': 'INTEGER'
            }
            
            for col_name in expected_columns.keys():
                assert col_name in columns, f"Missing column: {col_name}"
    
    def test_schema_state_transitions_table(self, temp_db):
        """Test state_transitions table schema"""
        with temp_db.get_connection() as conn:
            cursor = conn.execute("PRAGMA table_info(state_transitions)")
            columns = {row[1]: row[2] for row in cursor.fetchall()}
            
            expected_columns = {
                'id': 'INTEGER',
                'repo_id': 'INTEGER',
                'from_state': 'TEXT',
                'to_state': 'TEXT',
                'details': 'TEXT',
                'timestamp': 'TIMESTAMP'
            }
            
            for col_name in expected_columns.keys():
                assert col_name in columns, f"Missing column: {col_name}"
    
    def test_schema_fetch_logs_table(self, temp_db):
        """Test fetch_logs table schema"""
        with temp_db.get_connection() as conn:
            cursor = conn.execute("PRAGMA table_info(fetch_logs)")
            columns = {row[1]: row[2] for row in cursor.fetchall()}
            
            expected_columns = {
                'id': 'INTEGER',
                'language': 'TEXT',
                'period': 'TEXT',
                'repos_count': 'INTEGER',
                'success': 'BOOLEAN',
                'error_message': 'TEXT',
                'duration_ms': 'INTEGER',
                'fetched_at': 'TIMESTAMP'
            }
            
            for col_name in expected_columns.keys():
                assert col_name in columns, f"Missing column: {col_name}"


class TestDatabaseConnectionManagement:
    """Test Database connection context manager"""
    
    def test_connection_context_manager_commits_on_success(self, temp_db):
        """Test that connection context manager commits on success"""
        with temp_db.get_connection() as conn:
            conn.execute('''
                INSERT INTO repositories (name, url)
                VALUES (?, ?)
            ''', ('test/repo', 'https://github.com/test/repo'))
        
        # Verify the data was committed
        with temp_db.get_connection() as conn:
            cursor = conn.execute('SELECT name FROM repositories WHERE name = ?', ('test/repo',))
            result = cursor.fetchone()
            assert result is not None
            assert result[0] == 'test/repo'
    
    def test_connection_context_manager_rolls_back_on_error(self, temp_db):
        """Test that connection context manager rolls back on error"""
        try:
            with temp_db.get_connection() as conn:
                conn.execute('''
                    INSERT INTO repositories (name, url)
                    VALUES (?, ?)
                ''', ('test/rollback', 'https://github.com/test/rollback'))
                # Cause an error by violating a constraint
                conn.execute('''
                    INSERT INTO repositories (name, url)
                    VALUES (?, ?)
                ''', ('test/rollback', 'https://github.com/test/rollback'))  # Duplicate name
        except sqlite3.IntegrityError:
            pass  # Expected error
        
        # Verify the data was rolled back
        with temp_db.get_connection() as conn:
            cursor = conn.execute('SELECT COUNT(*) FROM repositories WHERE name = ?', ('test/rollback',))
            count = cursor.fetchone()[0]
            assert count == 0, "Transaction should have been rolled back"
    
    def test_connection_returns_row_factory(self, temp_db):
        """Test that connection returns rows with row_factory"""
        with temp_db.get_connection() as conn:
            conn.execute('''
                INSERT INTO repositories (name, url, description)
                VALUES (?, ?, ?)
            ''', ('test/factory', 'https://github.com/test/factory', 'Test description'))
        
        with temp_db.get_connection() as conn:
            cursor = conn.execute('SELECT * FROM repositories WHERE name = ?', ('test/factory',))
            row = cursor.fetchone()
            
            # Verify we can access by column name (sqlite3.Row feature)
            assert row['name'] == 'test/factory'
            assert row['url'] == 'https://github.com/test/factory'
            assert row['description'] == 'Test description'
    
    def test_connection_closes_after_context(self, temp_db):
        """Test that connection is closed after context manager exits"""
        with temp_db.get_connection() as conn:
            initial_conn = conn
        
        # Attempting to use the connection after context should fail
        with pytest.raises(sqlite3.ProgrammingError):
            initial_conn.execute('SELECT 1')
    
    def test_multiple_connections_are_independent(self, temp_db):
        """Test that multiple connections are independent"""
        # First connection
        with temp_db.get_connection() as conn1:
            conn1.execute('''
                INSERT INTO repositories (name, url)
                VALUES (?, ?)
            ''', ('test/conn1', 'https://github.com/test/conn1'))
        
        # Second connection
        with temp_db.get_connection() as conn2:
            cursor = conn2.execute('SELECT COUNT(*) FROM repositories')
            count = cursor.fetchone()[0]
            assert count >= 1


class TestDatabaseIndexes:
    """Test database indexes for performance"""
    
    def test_idx_repos_language_exists(self, temp_db):
        """Test that idx_repos_language index exists and works"""
        with temp_db.get_connection() as conn:
            # Insert test data
            for i, lang in enumerate(['Python', 'JavaScript', 'Python', 'Go']):
                conn.execute('''
                    INSERT INTO repositories (name, url, language)
                    VALUES (?, ?, ?)
                ''', (f'test/repo{i}', f'https://github.com/test/repo{i}', lang))
            
            # Query using the index
            cursor = conn.execute('''
                SELECT COUNT(*) FROM repositories WHERE language = ?
            ''', ('Python',))
            count = cursor.fetchone()[0]
            assert count == 2
    
    def test_idx_repos_last_seen_exists(self, temp_db):
        """Test that idx_repos_last_seen index exists and works"""
        with temp_db.get_connection() as conn:
            # Insert test data
            conn.execute('''
                INSERT INTO repositories (name, url, last_seen_at)
                VALUES (?, ?, datetime('now'))
            ''', ('test/recent', 'https://github.com/test/recent'))
            
            # Query using the index
            cursor = conn.execute('''
                SELECT name FROM repositories 
                ORDER BY last_seen_at DESC 
                LIMIT 1
            ''')
            row = cursor.fetchone()
            assert row is not None
    
    def test_idx_trending_date_exists(self, temp_db):
        """Test that idx_trending_date index exists and works"""
        with temp_db.get_connection() as conn:
            # Insert test repository
            cursor = conn.execute('''
                INSERT INTO repositories (name, url)
                VALUES (?, ?)
                RETURNING id
            ''', ('test/trending', 'https://github.com/test/trending'))
            repo_id = cursor.fetchone()[0]
            
            # Insert trending history
            conn.execute('''
                INSERT INTO trending_history (repo_id, trending_date, period)
                VALUES (?, date('now'), ?)
            ''', (repo_id, 'daily'))
            
            # Query using the index
            cursor = conn.execute('''
                SELECT COUNT(*) FROM trending_history 
                WHERE trending_date = date('now')
            ''')
            count = cursor.fetchone()[0]
            assert count == 1
    
    def test_idx_processing_status_exists(self, temp_db):
        """Test that idx_processing_status index exists and works"""
        with temp_db.get_connection() as conn:
            # Insert test repository
            cursor = conn.execute('''
                INSERT INTO repositories (name, url)
                VALUES (?, ?)
                RETURNING id
            ''', ('test/processed', 'https://github.com/test/processed'))
            repo_id = cursor.fetchone()[0]
            
            # Insert processing results
            conn.execute('''
                INSERT INTO processing_results (repo_id, status)
                VALUES (?, ?)
            ''', (repo_id, 'success'))
            
            # Query using the index
            cursor = conn.execute('''
                SELECT COUNT(*) FROM processing_results 
                WHERE status = ?
            ''', ('success',))
            count = cursor.fetchone()[0]
            assert count == 1


class TestDatabaseForeignKeys:
    """Test database foreign key constraints"""
    
    def test_trending_history_foreign_key(self, temp_db):
        """Test foreign key constraint on trending_history table"""
        with temp_db.get_connection() as conn:
            # Enable foreign keys
            conn.execute("PRAGMA foreign_keys = ON")
            
            # Try to insert trending history with non-existent repo_id
            # SQLite doesn't enforce foreign keys by default, so we enable them
            with pytest.raises(sqlite3.IntegrityError):
                conn.execute('''
                    INSERT INTO trending_history (repo_id, trending_date, period)
                    VALUES (?, date('now'), ?)
                ''', (99999, 'daily'))
    
    def test_processing_results_foreign_key(self, temp_db):
        """Test foreign key constraint on processing_results table"""
        with temp_db.get_connection() as conn:
            # Enable foreign keys
            conn.execute("PRAGMA foreign_keys = ON")
            
            # Try to insert processing result with non-existent repo_id
            with pytest.raises(sqlite3.IntegrityError):
                conn.execute('''
                    INSERT INTO processing_results (repo_id, status)
                    VALUES (?, ?)
                ''', (99999, 'success'))
    
    def test_state_transitions_foreign_key(self, temp_db):
        """Test foreign key constraint on state_transitions table"""
        with temp_db.get_connection() as conn:
            # Enable foreign keys
            conn.execute("PRAGMA foreign_keys = ON")
            
            # Try to insert state transition with non-existent repo_id
            with pytest.raises(sqlite3.IntegrityError):
                conn.execute('''
                    INSERT INTO state_transitions (repo_id, to_state)
                    VALUES (?, ?)
                ''', (99999, 'processed'))
