"""
Clone Manager Service
Handles on-demand repository cloning
"""

import subprocess
import shutil
import json
from pathlib import Path
from datetime import datetime
from typing import Optional

DATA_DIR = Path(__file__).parent.parent.parent / "data"
WORKSPACE_DIR = Path("C:/github-trending-workspace")

class CloneService:
    def __init__(self, workspace: Optional[Path] = None):
        self.workspace = workspace or WORKSPACE_DIR
        self.workspace.mkdir(exist_ok=True)
    
    def clone(self, repo_name: str, repo_url: str) -> dict:
        """Clone a repository on-demand"""
        safe_name = repo_name.replace('/', '_')
        repo_path = self.workspace / safe_name
        
        result = {
            'repo_name': repo_name,
            'path': str(repo_path),
            'status': 'pending',
            'cloned_at': datetime.now().isoformat(),
            'error': None
        }
        
        try:
            # Remove if exists
            if repo_path.exists():
                shutil.rmtree(repo_path)
            
            # Clone the repo
            proc = subprocess.run(
                ['git', 'clone', '--depth', '1', repo_url, str(repo_path)],
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if proc.returncode == 0:
                result['status'] = 'success'
                # Detect project type
                result['project_type'] = self._detect_project_type(repo_path)
                result['size_mb'] = self._get_folder_size(repo_path)
            else:
                result['status'] = 'failed'
                result['error'] = proc.stderr[:500]
        
        except subprocess.TimeoutExpired:
            result['status'] = 'failed'
            result['error'] = 'Clone timed out after 5 minutes'
        except Exception as e:
            result['status'] = 'failed'
            result['error'] = str(e)
        
        # Save to history
        self._add_to_history(result)
        
        return result
    
    def _detect_project_type(self, repo_path: Path) -> str:
        """Detect the project type"""
        files = {f.name for f in repo_path.iterdir() if f.is_file()}
        
        if 'docker-compose.yml' in files or 'Dockerfile' in files:
            return 'docker'
        elif 'package.json' in files:
            return 'nodejs'
        elif 'requirements.txt' in files or 'pyproject.toml' in files:
            return 'python'
        elif 'Cargo.toml' in files:
            return 'rust'
        elif 'go.mod' in files:
            return 'go'
        else:
            return 'unknown'
    
    def _get_folder_size(self, path: Path) -> float:
        """Get folder size in MB"""
        total = sum(f.stat().st_size for f in path.rglob('*') if f.is_file())
        return round(total / (1024 * 1024), 2)
    
    def _add_to_history(self, clone_result: dict) -> None:
        """Add clone result to history"""
        history = self.get_history()
        history.append(clone_result)
        
        DATA_DIR.mkdir(exist_ok=True)
        with open(DATA_DIR / "history.json", 'w', encoding='utf-8') as f:
            json.dump(history, f, indent=2, ensure_ascii=False)
    
    def get_history(self) -> list:
        """Get clone history"""
        try:
            with open(DATA_DIR / "history.json", 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return []
    
    def is_cloned(self, repo_name: str) -> bool:
        """Check if a repo is already cloned"""
        safe_name = repo_name.replace('/', '_')
        return (self.workspace / safe_name).exists()
    
    def delete_clone(self, repo_name: str) -> bool:
        """Delete a cloned repository"""
        safe_name = repo_name.replace('/', '_')
        repo_path = self.workspace / safe_name
        
        if repo_path.exists():
            shutil.rmtree(repo_path)
            return True
        return False
