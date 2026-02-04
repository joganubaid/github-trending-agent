"""
GitHub Trending Agent - FastAPI Server
Main entry point for the API and both UIs
"""

import os
from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import asyncio
from pathlib import Path
from datetime import datetime

# Import services
from services.trending import TrendingService
from services.analyzer import AnalyzerService
from services.interests import InterestService
from services.cloner import CloneService
from services.runner import RunnerService
from services.cleanup import CleanupService

# Import middleware
from middleware.logging import setup_logging, LoggingMiddleware
from middleware.metrics import (
    MetricsMiddleware, get_metrics, get_metrics_content_type,
    set_running_projects, set_ollama_status
)

# Setup logging based on environment
setup_logging()

# Initialize app
app = FastAPI(
    title="GitHub Trending Agent",
    description="Smart agent for discovering and analyzing trending GitHub repositories",
    version="3.0.0"
)

# Add middleware
app.add_middleware(MetricsMiddleware)
app.add_middleware(LoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
trending_service = TrendingService()
analyzer_service = AnalyzerService()
interest_service = InterestService()
clone_service = CloneService()
runner_service = RunnerService()
cleanup_service = CleanupService()

# Paths
WEB_DIR = Path(__file__).parent.parent / "web"
AGENT_UI_DIR = Path(__file__).parent.parent / "agent-ui"
DATA_DIR = Path(os.getenv("DATA_DIR", Path(__file__).parent.parent / "data"))

# ============ Pydantic Models ============

class CloneRequest(BaseModel):
    repo_name: str
    repo_url: str

class RunRequest(BaseModel):
    repo_name: str
    auto_install: bool = True

class InterestUpdate(BaseModel):
    include_keywords: Optional[List[str]] = None
    exclude_keywords: Optional[List[str]] = None
    preferred_languages: Optional[List[str]] = None
    min_stars: Optional[int] = None
    hide_enterprise: Optional[bool] = None

class NotInterestedRequest(BaseModel):
    repo_name: str

class AnalyzeRequest(BaseModel):
    repo_name: str
    repo_url: Optional[str] = None
    description: Optional[str] = None

# ============ Filter Endpoints ============

@app.get("/api/filters")
async def get_available_filters():
    """Get all available filter options for trending repos"""
    return trending_service.get_available_filters()

# ============ Trending Endpoints ============

@app.get("/api/trending")
async def get_trending(
    language: Optional[str] = Query(None, description="Programming language filter"),
    since: str = Query("daily", enum=["daily", "weekly", "monthly"]),
    spoken_lang: Optional[str] = Query(None, description="Spoken language code (en, zh, ja, etc.)"),
    min_stars: int = Query(0, description="Minimum star count"),
    sort: str = Query("stars", enum=["stars", "forks", "updated"]),
    topic: Optional[str] = Query(None, description="Topic filter (machine-learning, docker, etc.)"),
    refresh: bool = Query(False, description="Force refresh from GitHub"),
    min_score: float = Query(0.0, description="Minimum interest score (0.0 to 1.0)")
):
    """
    Get trending repositories with filters.
    
    All filters match GitHub's trending page options:
    - language: Filter by programming language
    - since: Time period (daily/weekly/monthly)
    - spoken_lang: Spoken language code
    - min_stars: Minimum star count
    - sort: Sort order
    - topic: Topic/category filter
    """
    filters_used = {
        'language': language,
        'since': since,
        'spoken_lang': spoken_lang,
        'min_stars': min_stars,
        'sort': sort,
        'topic': topic
    }
    
    # Check if we need to refresh
    existing = trending_service.load_trending()
    
    if refresh or not existing.get('repos'):
        # Fetch fresh data with filters
        repos = trending_service.fetch(
            language=language,
            since=since,
            spoken_language=spoken_lang,
            min_stars=min_stars,
            sort_by=sort,
            topic=topic
        )
        trending_service.save_trending(repos, filters_used)
    else:
        repos = existing.get('repos', [])
        # Apply filters to cached data
        repos = trending_service._apply_filters(repos, min_stars, sort, topic)
    
    # Generate summaries for each repo
    summaries = {}
    for repo in repos:
        try:
            summary = await analyzer_service.generate_summary(repo)
            summaries[repo['name'].replace('/', '_')] = summary
        except Exception as e:
            print(f"Error summarizing {repo['name']}: {e}")
    
    # Filter and score repos by interest
    filtered_repos = interest_service.filter_repos(repos, summaries, min_score)
    
    # Combine repos with their summaries
    result = []
    for repo in filtered_repos:
        summary_key = repo['name'].replace('/', '_')
        repo_data = repo.copy()
        repo_data['summary'] = summaries.get(summary_key, {})
        repo_data['is_cloned'] = clone_service.is_cloned(repo['name'])
        result.append(repo_data)
    
    return {
        'updated_at': existing.get('updated_at'),
        'filters': filters_used,
        'total_count': len(repos),
        'filtered_count': len(result),
        'repos': result
    }

@app.get("/api/trending/{owner}/{repo}")
async def get_repo_details(owner: str, repo: str):
    """Get detailed information about a specific repository"""
    repo_name = f"{owner}/{repo}"
    
    # Load from cache
    existing = trending_service.load_trending()
    repo_data = None
    
    for r in existing.get('repos', []):
        if r['name'] == repo_name:
            repo_data = r
            break
    
    if not repo_data:
        raise HTTPException(status_code=404, detail="Repository not found in trending")
    
    # Get/generate summary
    summary = await analyzer_service.generate_summary(repo_data)
    
    return {
        **repo_data,
        'summary': summary,
        'interest_score': interest_service.calculate_interest_score(repo_data, summary),
        'is_cloned': clone_service.is_cloned(repo_name)
    }

@app.post("/api/refresh")
async def refresh_trending(
    language: Optional[str] = None,
    since: str = "daily",
    spoken_lang: Optional[str] = None,
    min_stars: int = 0,
    topic: Optional[str] = None
):
    """Force refresh trending data from GitHub with filters"""
    repos = trending_service.fetch(
        language=language,
        since=since,
        spoken_language=spoken_lang,
        min_stars=min_stars,
        topic=topic
    )
    
    filters_used = {
        'language': language,
        'since': since,
        'spoken_lang': spoken_lang,
        'min_stars': min_stars,
        'topic': topic
    }
    
    trending_service.save_trending(repos, filters_used)
    
    return {
        'status': 'success',
        'count': len(repos),
        'filters': filters_used,
        'message': f'Fetched {len(repos)} trending repositories'
    }

# ============ Analysis Endpoints ============

@app.post("/api/analyze")
async def analyze_repo(request: AnalyzeRequest):
    """Analyze a repository and generate AI summary"""
    repo_data = {
        'name': request.repo_name,
        'url': request.repo_url or f"https://github.com/{request.repo_name}",
        'description': request.description or '',
        'language': 'Unknown',
        'total_stars': '0'
    }
    
    summary = await analyzer_service.generate_summary(repo_data)
    interest_score = interest_service.calculate_interest_score(repo_data, summary)
    
    return {
        'repo_name': request.repo_name,
        'summary': summary,
        'interest_score': interest_score
    }

@app.get("/api/analyze/{owner}/{repo}")
async def get_analysis(owner: str, repo: str):
    """Get cached analysis for a repo"""
    repo_name = f"{owner}/{repo}"
    summary = analyzer_service._load_summary(repo_name)
    
    if not summary:
        raise HTTPException(status_code=404, detail="Analysis not found. Use POST /api/analyze first.")
    
    return {
        'repo_name': repo_name,
        'summary': summary
    }

# ============ Clone Endpoints ============

@app.post("/api/clone")
async def clone_repo(request: CloneRequest):
    """Clone a repository on-demand"""
    result = clone_service.clone(request.repo_name, request.repo_url)
    
    if result['status'] == 'failed':
        raise HTTPException(status_code=500, detail=result['error'])
    
    return result

@app.delete("/api/clone/{owner}/{repo}")
async def delete_clone(owner: str, repo: str):
    """Delete a cloned repository"""
    repo_name = f"{owner}/{repo}"
    
    if clone_service.delete_clone(repo_name):
        return {'status': 'success', 'message': f'Deleted {repo_name}'}
    else:
        raise HTTPException(status_code=404, detail="Repository not found")

@app.get("/api/history")
async def get_history():
    """Get clone history"""
    return clone_service.get_history()

# ============ Run/Preview Endpoints ============

@app.post("/api/run")
async def run_repo(request: RunRequest):
    """
    Run a cloned repository and get preview URL.
    Detects project type, installs dependencies, starts dev server.
    
    Returns:
        preview_url: The local URL to preview the running app
        port: The port the app is running on
        project_type: Detected project type (nodejs, python-fastapi, docker, etc.)
    """
    result = runner_service.run_project(request.repo_name, request.auto_install)
    
    if result['status'] == 'failed':
        raise HTTPException(status_code=500, detail=result.get('error', 'Failed to start'))
    
    return result

@app.post("/api/run/{owner}/{repo}")
async def run_repo_by_path(owner: str, repo: str, auto_install: bool = True):
    """Run a cloned repository by owner/repo path"""
    repo_name = f"{owner}/{repo}"
    result = runner_service.run_project(repo_name, auto_install)
    return result

@app.delete("/api/run/{owner}/{repo}")
async def stop_repo(owner: str, repo: str):
    """Stop a running repository"""
    repo_name = f"{owner}/{repo}"
    result = runner_service.stop_project(repo_name)
    return result

@app.get("/api/running")
async def get_running():
    """Get all currently running projects with their preview URLs"""
    return runner_service.get_running()

@app.get("/api/run/{owner}/{repo}/status")
async def get_run_status(owner: str, repo: str):
    """Get the run status of a specific project"""
    repo_name = f"{owner}/{repo}"
    return runner_service.get_project_status(repo_name)

# ============ Interest Endpoints ============

@app.get("/api/interests")
async def get_interests():
    """Get current user interests"""
    return interest_service.get_interests()

@app.put("/api/interests")
async def update_interests(updates: InterestUpdate):
    """Update user interests"""
    update_dict = {k: v for k, v in updates.model_dump().items() if v is not None}
    return interest_service.update_interests(update_dict)

@app.post("/api/not-interested")
async def mark_not_interested(request: NotInterestedRequest):
    """Mark a repo as not interested (learn from behavior)"""
    interest_service.add_to_not_interested(request.repo_name)
    return {'status': 'success', 'message': f'Marked {request.repo_name} as not interested'}

# ============ Health & Metrics ============

@app.get("/api/health")
async def health_check():
    """Enhanced health check endpoint with system stats"""
    ollama_status = await analyzer_service.check_ollama()
    set_ollama_status(ollama_status)
    
    # Get running projects count
    running = runner_service.get_running()
    set_running_projects(running.get("count", 0))
    
    return {
        'status': 'healthy',
        'version': '3.0.0',
        'timestamp': datetime.utcnow().isoformat() + "Z",
        'services': {
            'ollama': {
                'available': ollama_status,
                'mode': 'ollama' if ollama_status else 'rules'
            },
            'runner': {
                'running_projects': running.get("count", 0)
            },
            'cache': {
                'trending_cached': bool(trending_service.load_trending().get('repos'))
            }
        }
    }

@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    return Response(
        content=get_metrics(),
        media_type=get_metrics_content_type()
    )

@app.get("/api/stats")
async def get_stats():
    """Get usage statistics"""
    trending_data = trending_service.load_trending()
    history = clone_service.get_history()
    running = runner_service.get_running()
    
    return {
        'trending': {
            'cached_repos': len(trending_data.get('repos', [])),
            'last_updated': trending_data.get('updated_at')
        },
        'cloning': {
            'total_cloned': len(history.get('repos', [])),
            'recent': history.get('repos', [])[:5]
        },
        'running': {
            'count': running.get('count', 0),
            'projects': list(running.get('projects', {}).keys())
        }
    }

# ============ Cleanup Endpoints ============

@app.get("/api/cleanup/stats")
async def get_workspace_stats():
    """Get workspace statistics (repos, sizes, disk usage)"""
    return cleanup_service.get_stats()

@app.get("/api/cleanup/list")
async def list_repos_for_cleanup():
    """List all cloned repositories with sizes"""
    return {"repos": cleanup_service.list_repos()}

@app.delete("/api/cleanup/repo/{owner}/{repo}")
async def delete_repo_endpoint(owner: str, repo: str, remove_from_history: bool = True):
    """Delete a specific repository"""
    repo_name = f"{owner}/{repo}"
    result = cleanup_service.delete_repo(repo_name, remove_from_history)
    
    if not result["deleted"]:
        raise HTTPException(status_code=404, detail=result["message"])
    
    return result

@app.post("/api/cleanup/delete-multiple")
async def delete_multiple_repos(repo_names: List[str]):
    """Delete multiple repositories at once"""
    results = []
    total_freed = 0
    
    for repo_name in repo_names:
        result = cleanup_service.delete_repo(repo_name)
        results.append(result)
        if result["deleted"]:
            total_freed += result["freed_space_mb"]
    
    return {
        "total": len(repo_names),
        "deleted": sum(1 for r in results if r["deleted"]),
        "failed": sum(1 for r in results if not r["deleted"]),
        "total_freed_mb": round(total_freed, 2),
        "details": results
    }

# ============ Web UI Serving ============

@app.get("/")
async def serve_ui():
    """Serve the Developer UI"""
    index_path = WEB_DIR / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return JSONResponse(
        content={'error': 'Web UI not found. Please check web/ directory.'},
        status_code=404
    )

@app.get("/agent")
async def serve_agent_ui():
    """Serve the Agent UI"""
    index_path = AGENT_UI_DIR / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return JSONResponse(
        content={'error': 'Agent UI not found. Please check agent-ui/ directory.'},
        status_code=404
    )

# Mount static files
if WEB_DIR.exists():
    app.mount("/css", StaticFiles(directory=WEB_DIR / "css"), name="css")
    app.mount("/js", StaticFiles(directory=WEB_DIR / "js"), name="js")

if AGENT_UI_DIR.exists():
    app.mount("/agent/css", StaticFiles(directory=AGENT_UI_DIR / "css"), name="agent-css")
    app.mount("/agent/js", StaticFiles(directory=AGENT_UI_DIR / "js"), name="agent-js")

# ============ Webhook Endpoints (for n8n/Telegram) ============

@app.get("/webhook/trending")
async def webhook_trending(
    format: str = Query("json", enum=["json", "markdown"]),
    limit: int = 5,
    language: Optional[str] = None,
    min_stars: int = 0
):
    """
    Webhook endpoint for external integrations (n8n, Telegram, etc.)
    Returns trending repos in JSON or Markdown format
    """
    existing = trending_service.load_trending()
    repos = existing.get('repos', [])
    
    # Apply filters
    if language:
        repos = [r for r in repos if r.get('language', '').lower() == language.lower()]
    if min_stars > 0:
        repos = [r for r in repos if trending_service._parse_stars(r.get('total_stars', '0')) >= min_stars]
    
    repos = repos[:limit]
    
    if format == "markdown":
        lines = ["# 🔥 Trending GitHub Repos\n"]
        for repo in repos:
            lines.append(f"## [{repo['name']}]({repo['url']})")
            lines.append(f"⭐ {repo.get('total_stars', 'N/A')} | 🔥 {repo.get('stars_today', 'N/A')} | 💻 {repo.get('language', 'Unknown')}")
            lines.append(f"{repo.get('description', 'No description')}\n")
        return {"text": "\n".join(lines)}
    
    return {"repos": repos}

@app.post("/webhook/clone")
async def webhook_clone(repo_name: str, repo_url: Optional[str] = None):
    """Webhook to clone a repo"""
    if not repo_url:
        repo_url = f"https://github.com/{repo_name}"
    
    result = clone_service.clone(repo_name, repo_url)
    return result

# ============ Run Server ============

if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting GitHub Trending Agent v2.1...")
    print("📊 Developer UI: http://localhost:8000")
    print("🤖 Agent UI:     http://localhost:8000/agent")
    print("📚 API Docs:     http://localhost:8000/docs")
    uvicorn.run(app, host="127.0.0.1", port=8000)
