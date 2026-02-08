"""
Cleanup Service - Delete/Remove Repos and Cache
Safely delete cloned repositories and clean up workspace
"""

import shutil
import os
from pathlib import Path
from typing import Dict, List, Optional
import json
from datetime import datetime

class CleanupService:
    """Service for deleting repos and cleaning workspace"""
    
    def __init__(self, workspace_dir: str = "C:\\github-trending-workspace"):
        self.workspace = Path(workspace_dir)
        self.data_dir = Path("C:\\github-trending-agent\\data")
        self.history_file = self.data_dir / "history.json"
    
    def delete_repo(self, repo_name: str, remove_from_history: bool = True) -> Dict:
        """
        Delete a cloned repository
        
        Args:
            repo_name: Repository name in owner/repo format
            remove_from_history: Whether to remove from history.json
        
        Returns:
            Dict with status, size freed, and message
        """
        result = {
            "repo": repo_name,
            "deleted": False,
            "size_freed_mb": 0,
            "message": "",
            "removed_from_history": False
        }
        
        # Sanitize repo name for filesystem
        safe_name = repo_name.replace('/', '_')
        repo_path = self.workspace / safe_name
        
        # Check if repo exists
        if not repo_path.exists():
            result["message"] = f"Repository not found: {repo_name}"
            return result
        
        try:
            # Calculate size before deletion
            size_bytes = sum(
                f.stat().st_size 
                for f in repo_path.rglob('*') 
                if f.is_file()
            )
            size_mb = size_bytes / (1024 * 1024)
            
            # Delete the directory
            shutil.rmtree(repo_path)
            
            result["deleted"] = True
            result["size_freed_mb"] = round(size_mb, 2)
            result["message"] = f"✅ Deleted {repo_name} ({size_mb:.2f} MB freed)"
            
            # Remove from history if requested
            if remove_from_history:
                removed = self._remove_from_history(repo_name)
                result["removed_from_history"] = removed
                if removed:
                    result["message"] += " and removed from history"
            
        except PermissionError:
            result["message"] = f"❌ Permission denied. Close any programs using files from {repo_name}"
        except Exception as e:
            result["message"] = f"❌ Error deleting {repo_name}: {str(e)}"
        
        return result
    
    def delete_multiple(self, repo_names: List[str]) -> Dict:
        """Delete multiple repositories at once"""
        results = {
            "total": len(repo_names),
            "deleted": 0,
            "failed": 0,
            "total_size_freed_mb": 0,
            "details": []
        }
        
        for repo_name in repo_names:
            result = self.delete_repo(repo_name)
            results["details"].append(result)
            
            if result["deleted"]:
                results["deleted"] += 1
                results["total_size_freed_mb"] += result["size_freed_mb"]
            else:
                results["failed"] += 1
        
        results["total_size_freed_mb"] = round(results["total_size_freed_mb"], 2)
        return results
    
    def delete_all_repos(self, confirm: bool = False) -> Dict:
        """
        Delete ALL cloned repositories
        
        Args:
            confirm: Safety check - must be True to proceed
        
        Returns:
            Summary of deletion
        """
        if not confirm:
            return {
                "error": "Safety check failed",
                "message": "⚠️  Must pass confirm=True to delete all repos"
            }
        
        # Get all repo directories
        if not self.workspace.exists():
            return {
                "deleted": 0,
                "message": "Workspace directory doesn't exist"
            }
        
        repos = [
            d.name for d in self.workspace.iterdir() 
            if d.is_dir() and not d.name.startswith('.')
        ]
        
        # Convert directory names back to repo format
        repo_names = [name.replace('_', '/', 1) for name in repos]
        
        return self.delete_multiple(repo_names)
    
    def clean_old_repos(self, days: int = 7) -> Dict:
        """
        Delete repositories older than specified days
        
        Args:
            days: Delete repos not accessed in this many days
        """
        if not self.workspace.exists():
            return {"deleted": 0, "message": "No workspace found"}
        
        import time
        cutoff_time = time.time() - (days * 24 * 60 * 60)
        old_repos = []
        
        for repo_dir in self.workspace.iterdir():
            if not repo_dir.is_dir() or repo_dir.name.startswith('.'):
                continue
            
            # Check last access time
            last_access = repo_dir.stat().st_atime
            if last_access < cutoff_time:
                # Convert dir name to repo name
                repo_name = repo_dir.name.replace('_', '/', 1)
                old_repos.append(repo_name)
        
        if not old_repos:
            return {
                "deleted": 0,
                "message": f"No repositories older than {days} days found"
            }
        
        result = self.delete_multiple(old_repos)
        result["message"] = f"Cleaned {result['deleted']} repos older than {days} days"
        return result
    
    def get_workspace_stats(self) -> Dict:
        """Get statistics about workspace"""
        if not self.workspace.exists():
            return {
                "total_repos": 0,
                "total_size_mb": 0,
                "repos": []
            }
        
        repos = []
        total_size = 0
        
        for repo_dir in self.workspace.iterdir():
            if not repo_dir.is_dir() or repo_dir.name.startswith('.'):
                continue
            
            # Calculate size
            size_bytes = sum(
                f.stat().st_size 
                for f in repo_dir.rglob('*') 
                if f.is_file()
            )
            size_mb = size_bytes / (1024 * 1024)
            total_size += size_mb
            
            # Get last modified time
            last_modified = datetime.fromtimestamp(
                repo_dir.stat().st_mtime
            ).isoformat()
            
            repo_name = repo_dir.name.replace('_', '/', 1)
            repos.append({
                "name": repo_name,
                "size_mb": round(size_mb, 2),
                "last_modified": last_modified,
                "path": str(repo_dir)
            })
        
        # Sort by size (largest first)
        repos.sort(key=lambda x: x['size_mb'], reverse=True)
        
        return {
            "total_repos": len(repos),
            "total_size_mb": round(total_size, 2),
            "repos": repos
        }
    
    def clean_cache(self) -> Dict:
        """Clean cached data files"""
        result = {
            "cleaned": [],
            "size_freed_mb": 0,
            "message": ""
        }
        
        cache_files = [
            self.data_dir / "trending.json",
            self.data_dir / "summaries.json"
        ]
        
        for cache_file in cache_files:
            if cache_file.exists():
                try:
                    size_mb = cache_file.stat().st_size / (1024 * 1024)
                    cache_file.unlink()
                    result["cleaned"].append(cache_file.name)
                    result["size_freed_mb"] += size_mb
                except Exception as e:
                    result["message"] += f"Failed to delete {cache_file.name}: {e}\n"
        
        result["size_freed_mb"] = round(result["size_freed_mb"], 2)
        
        if result["cleaned"]:
            result["message"] = f"✅ Cleaned cache: {', '.join(result['cleaned'])}"
        else:
            result["message"] = "No cache files to clean"
        
        return result
    
    def _remove_from_history(self, repo_name: str) -> bool:
        """Remove repo from history.json"""
        if not self.history_file.exists():
            return False
        
        try:
            with open(self.history_file, 'r') as f:
                history = json.load(f)
            
            # Filter out the repo
            original_count = len(history)
            history = [
                entry for entry in history 
                if entry.get('repo_name') != repo_name
            ]
            
            # Save if changed
            if len(history) < original_count:
                with open(self.history_file, 'w') as f:
                    json.dump(history, f, indent=2)
                return True
        
        except Exception as e:
            print(f"Error removing from history: {e}")
        
        return False
    
    def get_deletable_repos(self) -> List[Dict]:
        """Get list of all repos that can be deleted"""
        stats = self.get_workspace_stats()
        return stats["repos"]


# CLI Usage Example
if __name__ == "__main__":
    import sys
    
    cleanup = CleanupService()
    
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python cleanup.py stats              - Show workspace statistics")
        print("  python cleanup.py delete <repo>      - Delete specific repo")
        print("  python cleanup.py delete-old 7       - Delete repos older than 7 days")
        print("  python cleanup.py clean-cache        - Clean cache files")
        print("  python cleanup.py delete-all         - Delete ALL repos (dangerous!)")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "stats":
        stats = cleanup.get_workspace_stats()
        print(f"\nWorkspace Statistics:")
        print(f"Total Repos: {stats['total_repos']}")
        print(f"Total Size: {stats['total_size_mb']} MB\n")
        
        if stats['repos']:
            print("Repositories:")
            for repo in stats['repos']:
                print(f"  * {repo['name']} - {repo['size_mb']} MB")
    
    elif command == "delete" and len(sys.argv) >= 3:
        repo_name = sys.argv[2]
        result = cleanup.delete_repo(repo_name)
        print(result['message'])
    
    elif command == "delete-old" and len(sys.argv) >= 3:
        days = int(sys.argv[2])
        result = cleanup.clean_old_repos(days)
        print(result['message'])
        if result['deleted'] > 0:
            print(f"Freed: {result['total_size_freed_mb']} MB")
    
    elif command == "clean-cache":
        result = cleanup.clean_cache()
        print(result['message'])
    
    elif command == "delete-all":
        print("⚠️  WARNING: This will delete ALL cloned repositories!")
        confirm = input("Type 'yes' to confirm: ")
        if confirm.lower() == 'yes':
            result = cleanup.delete_all_repos(confirm=True)
            print(f"Deleted {result['deleted']} repos")
            print(f"Freed: {result['total_size_freed_mb']} MB")
        else:
            print("Cancelled")
    
    else:
        print("Unknown command")
