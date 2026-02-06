"""
GitHub API Service
Official GitHub API client for richer data and private repo support
"""

import os
import httpx
import asyncio
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
import json
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent.parent / "data"


class GitHubAPIService:
    """
    GitHub API client with rate limiting and caching.
    
    Features:
    - Official GitHub REST API v3
    - Rate limit handling
    - Private repo support via PAT
    - Richer repo data (README, contributors, releases)
    """
    
    def __init__(self):
        self.token = os.getenv("GITHUB_TOKEN")
        self.base_url = "https://api.github.com"
        self.rate_limit_remaining = 60  # Unauthenticated default
        self.rate_limit_reset = None
        
        # Cache settings
        self.cache_dir = DATA_DIR / "github_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.cache_ttl = timedelta(hours=1)
    
    @property
    def headers(self) -> Dict[str, str]:
        """Get request headers with optional auth"""
        headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "GitHub-Trending-Agent"
        }
        if self.token:
            headers["Authorization"] = f"token {self.token}"
        return headers
    
    @property
    def is_authenticated(self) -> bool:
        """Check if we have a valid token"""
        return bool(self.token)
    
    async def _request(self, endpoint: str, params: Dict = None) -> Dict[str, Any]:
        """Make an API request with rate limit handling"""
        
        # Check rate limit
        if self.rate_limit_remaining <= 1 and self.rate_limit_reset:
            wait_time = (self.rate_limit_reset - datetime.utcnow()).total_seconds()
            if wait_time > 0:
                return {
                    "error": "rate_limited",
                    "message": f"Rate limited. Reset in {int(wait_time)} seconds",
                    "reset_at": self.rate_limit_reset.isoformat()
                }
        
        url = f"{self.base_url}{endpoint}"
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    url,
                    headers=self.headers,
                    params=params,
                    timeout=30.0
                )
                
                # Update rate limit info
                self.rate_limit_remaining = int(
                    response.headers.get("X-RateLimit-Remaining", 60)
                )
                reset_timestamp = response.headers.get("X-RateLimit-Reset")
                if reset_timestamp:
                    self.rate_limit_reset = datetime.utcfromtimestamp(int(reset_timestamp))
                
                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 404:
                    return {"error": "not_found", "message": "Repository not found"}
                elif response.status_code == 403:
                    return {"error": "forbidden", "message": "Rate limit or access denied"}
                elif response.status_code == 401:
                    return {"error": "unauthorized", "message": "Invalid token"}
                else:
                    return {"error": "api_error", "status": response.status_code}
                    
        except Exception as e:
            return {"error": "request_failed", "message": str(e)}
    
    def _get_cache(self, key: str) -> Optional[Dict]:
        """Get cached data if valid"""
        cache_file = self.cache_dir / f"{key}.json"
        if cache_file.exists():
            try:
                data = json.loads(cache_file.read_text())
                cached_at = datetime.fromisoformat(data.get("_cached_at", ""))
                if datetime.utcnow() - cached_at < self.cache_ttl:
                    return data
            except:
                pass
        return None
    
    def _set_cache(self, key: str, data: Dict):
        """Cache data"""
        cache_data = {**data, "_cached_at": datetime.utcnow().isoformat()}
        cache_file = self.cache_dir / f"{key}.json"
        cache_file.write_text(json.dumps(cache_data, indent=2))
    
    async def get_repo(self, owner: str, repo: str, use_cache: bool = True) -> Dict[str, Any]:
        """
        Get detailed repository information
        
        Returns:
            - name, description, url
            - stars, forks, watchers
            - language, topics
            - created_at, updated_at
            - license, is_private
        """
        cache_key = f"repo_{owner}_{repo}"
        
        if use_cache:
            cached = self._get_cache(cache_key)
            if cached:
                return cached
        
        data = await self._request(f"/repos/{owner}/{repo}")
        
        if "error" not in data:
            result = {
                "name": data.get("full_name"),
                "description": data.get("description"),
                "url": data.get("html_url"),
                "stars": data.get("stargazers_count", 0),
                "forks": data.get("forks_count", 0),
                "watchers": data.get("watchers_count", 0),
                "language": data.get("language"),
                "topics": data.get("topics", []),
                "created_at": data.get("created_at"),
                "updated_at": data.get("updated_at"),
                "pushed_at": data.get("pushed_at"),
                "license": data.get("license", {}).get("name") if data.get("license") else None,
                "is_private": data.get("private", False),
                "is_fork": data.get("fork", False),
                "is_archived": data.get("archived", False),
                "default_branch": data.get("default_branch", "main"),
                "open_issues": data.get("open_issues_count", 0),
                "size_kb": data.get("size", 0)
            }
            self._set_cache(cache_key, result)
            return result
        
        return data
    
    async def get_readme(self, owner: str, repo: str) -> Dict[str, Any]:
        """Get repository README content"""
        data = await self._request(f"/repos/{owner}/{repo}/readme")
        
        if "error" not in data:
            import base64
            content = base64.b64decode(data.get("content", "")).decode("utf-8", errors="ignore")
            return {
                "name": data.get("name"),
                "content": content[:5000],  # Limit content size
                "size": data.get("size", 0)
            }
        return data
    
    async def get_contributors(self, owner: str, repo: str, limit: int = 10) -> List[Dict]:
        """Get top contributors"""
        data = await self._request(
            f"/repos/{owner}/{repo}/contributors",
            params={"per_page": limit}
        )
        
        if isinstance(data, list):
            return [
                {
                    "login": c.get("login"),
                    "avatar": c.get("avatar_url"),
                    "contributions": c.get("contributions")
                }
                for c in data[:limit]
            ]
        return []
    
    async def get_releases(self, owner: str, repo: str, limit: int = 5) -> List[Dict]:
        """Get recent releases"""
        data = await self._request(
            f"/repos/{owner}/{repo}/releases",
            params={"per_page": limit}
        )
        
        if isinstance(data, list):
            return [
                {
                    "tag": r.get("tag_name"),
                    "name": r.get("name"),
                    "published_at": r.get("published_at"),
                    "prerelease": r.get("prerelease", False)
                }
                for r in data[:limit]
            ]
        return []
    
    async def get_languages(self, owner: str, repo: str) -> Dict[str, int]:
        """Get repository languages breakdown"""
        data = await self._request(f"/repos/{owner}/{repo}/languages")
        
        if "error" not in data:
            return data
        return {}
    
    async def get_full_repo_info(self, owner: str, repo: str) -> Dict[str, Any]:
        """Get comprehensive repository information"""
        # Fetch all data concurrently
        repo_info, readme, contributors, releases, languages = await asyncio.gather(
            self.get_repo(owner, repo),
            self.get_readme(owner, repo),
            self.get_contributors(owner, repo),
            self.get_releases(owner, repo),
            self.get_languages(owner, repo)
        )
        
        if "error" in repo_info:
            return repo_info
        
        return {
            **repo_info,
            "readme_preview": readme.get("content", "")[:500] if "error" not in readme else None,
            "top_contributors": contributors,
            "recent_releases": releases,
            "languages": languages
        }
    
    async def search_repos(
        self,
        query: str,
        language: str = None,
        sort: str = "stars",
        order: str = "desc",
        limit: int = 30
    ) -> List[Dict]:
        """
        Search repositories using GitHub Search API
        
        Args:
            query: Search query
            language: Filter by language
            sort: Sort by (stars, forks, help-wanted-issues, updated)
            order: Order (asc, desc)
            limit: Max results
        """
        q = query
        if language:
            q += f" language:{language}"
        
        data = await self._request(
            "/search/repositories",
            params={
                "q": q,
                "sort": sort,
                "order": order,
                "per_page": min(limit, 100)
            }
        )
        
        if "error" not in data:
            return [
                {
                    "name": item.get("full_name"),
                    "description": item.get("description"),
                    "url": item.get("html_url"),
                    "stars": item.get("stargazers_count"),
                    "language": item.get("language"),
                    "topics": item.get("topics", [])
                }
                for item in data.get("items", [])
            ]
        return []
    
    def get_rate_limit_status(self) -> Dict[str, Any]:
        """Get current rate limit status"""
        return {
            "remaining": self.rate_limit_remaining,
            "reset_at": self.rate_limit_reset.isoformat() if self.rate_limit_reset else None,
            "authenticated": self.is_authenticated
        }
