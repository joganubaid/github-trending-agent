"""Repository for database operations"""
import json
from datetime import datetime, date
from typing import List, Optional, Dict, Any
from .database import Database

class RepositoryStore:
    """Store and retrieve repository data"""
    
    def __init__(self, db: Database = None):
        self.db = db or Database()
    
    def upsert_repo(self, repo_data: Dict[str, Any]) -> int:
        """Insert or update a repository, return repo_id"""
        with self.db.get_connection() as conn:
            cursor = conn.execute('''
                INSERT INTO repositories (name, url, description, language, language_color, 
                                         stars_today, total_stars, forks, last_seen_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(name) DO UPDATE SET
                    description = excluded.description,
                    language = excluded.language,
                    stars_today = excluded.stars_today,
                    total_stars = excluded.total_stars,
                    forks = excluded.forks,
                    last_seen_at = CURRENT_TIMESTAMP
                RETURNING id
            ''', (
                repo_data['name'],
                repo_data['url'],
                repo_data.get('description', ''),
                repo_data.get('language', 'Unknown'),
                repo_data.get('language_color', '#8b949e'),
                repo_data.get('stars_today', '0'),
                repo_data.get('total_stars', '0'),
                repo_data.get('forks', '0')
            ))
            return cursor.fetchone()[0]
    
    def add_trending_entry(self, repo_id: int, period: str, rank: int = None, stars_today: str = None):
        """Add trending history entry"""
        with self.db.get_connection() as conn:
            conn.execute('''
                INSERT INTO trending_history (repo_id, trending_date, period, rank, stars_today)
                VALUES (?, date('now'), ?, ?, ?)
                ON CONFLICT(repo_id, trending_date, period) DO UPDATE SET
                    rank = excluded.rank,
                    stars_today = excluded.stars_today
            ''', (repo_id, period, rank, stars_today))
    
    def save_processing_result(self, repo_id: int, status: str, project_type: str = None,
                               has_docker: bool = False, setup_output: str = None,
                               errors: List[str] = None, duration_ms: int = None):
        """Save processing result"""
        with self.db.get_connection() as conn:
            conn.execute('''
                INSERT INTO processing_results 
                (repo_id, status, project_type, has_docker, setup_output, errors, duration_ms)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (repo_id, status, project_type, has_docker, setup_output,
                  json.dumps(errors or []), duration_ms))
    
    def save_state_transition(self, repo_id: int, from_state: str, to_state: str, details: Dict = None):
        """Save state transition"""
        with self.db.get_connection() as conn:
            conn.execute('''
                INSERT INTO state_transitions (repo_id, from_state, to_state, details)
                VALUES (?, ?, ?, ?)
            ''', (repo_id, from_state, to_state, json.dumps(details or {})))
    
    def get_repo_by_name(self, name: str) -> Optional[Dict]:
        """Get repository by name"""
        with self.db.get_connection() as conn:
            row = conn.execute(
                'SELECT * FROM repositories WHERE name = ?', (name,)
            ).fetchone()
            return dict(row) if row else None
    
    def get_trending_repos(self, period: str = 'daily', limit: int = 25) -> List[Dict]:
        """Get trending repos for a period"""
        with self.db.get_connection() as conn:
            rows = conn.execute('''
                SELECT r.*, th.rank, th.trending_date
                FROM repositories r
                JOIN trending_history th ON r.id = th.repo_id
                WHERE th.trending_date = date('now') AND th.period = ?
                ORDER BY th.rank ASC
                LIMIT ?
            ''', (period, limit)).fetchall()
            return [dict(row) for row in rows]
    
    def get_processing_history(self, repo_name: str) -> List[Dict]:
        """Get processing history for a repo"""
        with self.db.get_connection() as conn:
            rows = conn.execute('''
                SELECT pr.* FROM processing_results pr
                JOIN repositories r ON pr.repo_id = r.id
                WHERE r.name = ?
                ORDER BY pr.processed_at DESC
            ''', (repo_name,)).fetchall()
            return [dict(row) for row in rows]
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get overall statistics"""
        with self.db.get_connection() as conn:
            stats = {}
            stats['total_repos'] = conn.execute('SELECT COUNT(*) FROM repositories').fetchone()[0]
            stats['total_processed'] = conn.execute('SELECT COUNT(*) FROM processing_results').fetchone()[0]
            stats['success_count'] = conn.execute(
                "SELECT COUNT(*) FROM processing_results WHERE status = 'success'"
            ).fetchone()[0]
            stats['failed_count'] = conn.execute(
                "SELECT COUNT(*) FROM processing_results WHERE status = 'failed'"
            ).fetchone()[0]
            
            # Language breakdown
            rows = conn.execute('''
                SELECT language, COUNT(*) as count 
                FROM repositories 
                GROUP BY language 
                ORDER BY count DESC 
                LIMIT 10
            ''').fetchall()
            stats['languages'] = {row['language']: row['count'] for row in rows}
            
            return stats
    
    def search_repos(self, query: str, limit: int = 20) -> List[Dict]:
        """Search repos by name or description"""
        with self.db.get_connection() as conn:
            rows = conn.execute('''
                SELECT * FROM repositories
                WHERE name LIKE ? OR description LIKE ?
                ORDER BY last_seen_at DESC
                LIMIT ?
            ''', (f'%{query}%', f'%{query}%', limit)).fetchall()
            return [dict(row) for row in rows]
