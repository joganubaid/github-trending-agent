"""
Cleanup API Endpoints
Add these to your main.py to enable delete/cleanup functionality
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from services.cleanup import CleanupService

router = APIRouter(prefix="/api/cleanup", tags=["cleanup"])
cleanup_service = CleanupService()

# ============ Pydantic Models ============

class DeleteRepoRequest(BaseModel):
    repo_name: str
    remove_from_history: bool = True

class DeleteMultipleRequest(BaseModel):
    repo_names: List[str]

class DeleteOldRequest(BaseModel):
    days: int = 7

# ============ API Endpoints ============

@router.get("/stats")
async def get_workspace_stats():
    """Get workspace statistics (repos, sizes, etc.)"""
    return cleanup_service.get_workspace_stats()

@router.delete("/repo")
async def delete_repo(request: DeleteRepoRequest):
    """Delete a specific repository"""
    result = cleanup_service.delete_repo(
        request.repo_name,
        request.remove_from_history
    )
    
    if not result['deleted']:
        raise HTTPException(status_code=400, detail=result['message'])
    
    return result

@router.delete("/repos")
async def delete_multiple_repos(request: DeleteMultipleRequest):
    """Delete multiple repositories"""
    result = cleanup_service.delete_multiple(request.repo_names)
    return result

@router.delete("/old")
async def delete_old_repos(request: DeleteOldRequest):
    """Delete repositories older than specified days"""
    result = cleanup_service.clean_old_repos(request.days)
    return result

@router.delete("/all")
async def delete_all_repos(confirm: bool = False):
    """
    Delete ALL repositories (DANGEROUS!)
    Requires confirm=true query parameter
    """
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="Must pass confirm=true to delete all repos"
        )
    
    result = cleanup_service.delete_all_repos(confirm=True)
    return result

@router.delete("/cache")
async def clean_cache():
    """Clean cached data files"""
    return cleanup_service.clean_cache()

@router.get("/list")
async def list_deletable_repos():
    """Get list of all repos that can be deleted"""
    return cleanup_service.get_deletable_repos()


# ============ Add to main.py ============
"""
# In your main.py, add this:

from api.cleanup_routes import router as cleanup_router
app.include_router(cleanup_router)
"""
