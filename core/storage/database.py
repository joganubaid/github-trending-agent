import sqlite3
from pathlib import Path
from datetime import datetime
from typing import List, Optional, Dict, Any
from contextlib import contextmanager
import logging

logger = logging.getLogger(__name__)

class Database:
    """SQLite database for persistent storage"""
    
    def __init__(self, db_path: str = None):
        if db_path is None:
            # Default to data directory
            data_dir = Path(__file__).parent.parent.parent / "data"
            data_dir.mkdir(exist_ok=True)
            db_path = str(data_dir / "trending_agent.db")
        
        self.db_path = db_path
        self._init_db()
    
    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            logger.error(f"Database error: {e}", exc_info=True)
            conn.rollback()
            raise
        finally:
            conn.close()
    
    def _init_db(self):
        """Initialize database schema"""
        with self.get_connection() as conn:
            conn.executescript('''
                -- Trending repositories table
                CREATE TABLE IF NOT EXISTS repositories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    url TEXT NOT NULL,
                    description TEXT,
                    language TEXT,
                    language_color TEXT,
                    stars_today TEXT,
                    total_stars TEXT,
                    forks TEXT,
                    first_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                
                -- Trending history (track when repos were trending)
                CREATE TABLE IF NOT EXISTS trending_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    repo_id INTEGER NOT NULL,
                    trending_date DATE NOT NULL,
                    period TEXT NOT NULL,  -- daily, weekly, monthly
                    rank INTEGER,
                    stars_today TEXT,
                    fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (repo_id) REFERENCES repositories(id),
                    UNIQUE(repo_id, trending_date, period)
                );
                
                -- Processing results table
                CREATE TABLE IF NOT EXISTS processing_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    repo_id INTEGER NOT NULL,
                    status TEXT NOT NULL,  -- success, failed, skipped
                    project_type TEXT,
                    has_docker BOOLEAN DEFAULT FALSE,
                    setup_output TEXT,
                    errors TEXT,  -- JSON array
                    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    duration_ms INTEGER,
                    FOREIGN KEY (repo_id) REFERENCES repositories(id)
                );
                
                -- State transitions table
                CREATE TABLE IF NOT EXISTS state_transitions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    repo_id INTEGER NOT NULL,
                    from_state TEXT,
                    to_state TEXT NOT NULL,
                    details TEXT,  -- JSON
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (repo_id) REFERENCES repositories(id)
                );
                
                -- Fetch logs table
                CREATE TABLE IF NOT EXISTS fetch_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    language TEXT,
                    period TEXT NOT NULL,
                    repos_count INTEGER,
                    success BOOLEAN,
                    error_message TEXT,
                    duration_ms INTEGER,
                    fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                
                -- Create indexes for common queries
                CREATE INDEX IF NOT EXISTS idx_repos_language ON repositories(language);
                CREATE INDEX IF NOT EXISTS idx_repos_last_seen ON repositories(last_seen_at);
                CREATE INDEX IF NOT EXISTS idx_trending_date ON trending_history(trending_date);
                CREATE INDEX IF NOT EXISTS idx_processing_status ON processing_results(status);
            ''')
