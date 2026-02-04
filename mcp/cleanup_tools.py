"""
Add these MCP tools to your mcp/server.py for cleanup functionality
"""

# In the tools dictionary, add these:

"github_delete": {
    "description": "Delete a cloned repository to free up space.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "repo_name": {
                "type": "string",
                "description": "Repository name in owner/repo format"
            },
            "remove_from_history": {
                "type": "boolean",
                "description": "Whether to remove from history",
                "default": True
            }
        },
        "required": ["repo_name"]
    }
},

"github_delete_multiple": {
    "description": "Delete multiple repositories at once.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "repo_names": {
                "type": "array",
                "items": {"type": "string"},
                "description": "List of repository names to delete"
            }
        },
        "required": ["repo_names"]
    }
},

"github_workspace_stats": {
    "description": "Get workspace statistics including total repos, sizes, and disk space used.",
    "inputSchema": {
        "type": "object",
        "properties": {}
    }
},

"github_clean_old": {
    "description": "Delete repositories older than specified days.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "days": {
                "type": "integer",
                "description": "Delete repos not accessed in this many days",
                "default": 7
            }
        }
    }
},

"github_clean_cache": {
    "description": "Clean cached data files to free up space.",
    "inputSchema": {
        "type": "object",
        "properties": {}
    }
}

# In the _execute_tool method, add these cases:

elif name == "github_delete":
    from services.cleanup import CleanupService
    cleanup = CleanupService()
    
    repo_name = args["repo_name"]
    remove_from_history = args.get("remove_from_history", True)
    
    result = cleanup.delete_repo(repo_name, remove_from_history)
    return result

elif name == "github_delete_multiple":
    from services.cleanup import CleanupService
    cleanup = CleanupService()
    
    repo_names = args["repo_names"]
    result = cleanup.delete_multiple(repo_names)
    return result

elif name == "github_workspace_stats":
    from services.cleanup import CleanupService
    cleanup = CleanupService()
    
    stats = cleanup.get_workspace_stats()
    return {
        "total_repos": stats["total_repos"],
        "total_size_mb": stats["total_size_mb"],
        "largest_repos": stats["repos"][:5],  # Top 5 largest
        "all_repos": stats["repos"]
    }

elif name == "github_clean_old":
    from services.cleanup import CleanupService
    cleanup = CleanupService()
    
    days = args.get("days", 7)
    result = cleanup.clean_old_repos(days)
    return result

elif name == "github_clean_cache":
    from services.cleanup import CleanupService
    cleanup = CleanupService()
    
    result = cleanup.clean_cache()
    return result
