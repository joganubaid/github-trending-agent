#!/usr/bin/env python3
"""
GitHub Trending Agent - MCP Server
Model Context Protocol server for Claude Desktop integration

Tools:
- github_trending: Fetch trending repos with filters
- github_analyze: Analyze a specific repository  
- github_clone: Clone a repository on-demand
- github_search: Search trending repos by criteria
"""

import sys
import json
import asyncio
from pathlib import Path
from typing import Any

# Add API services to path
API_PATH = Path(__file__).parent.parent / "api"
sys.path.insert(0, str(API_PATH))

from services.trending import TrendingService
from services.analyzer import AnalyzerService
from services.interests import InterestService
from services.cloner import CloneService
from services.runner import RunnerService
from services.cleanup import CleanupService

# Initialize services
trending_service = TrendingService()
analyzer_service = AnalyzerService()
interest_service = InterestService()
clone_service = CloneService()
runner_service = RunnerService()
cleanup_service = CleanupService()


class MCPServer:
    """MCP Server implementation for GitHub Trending Agent"""
    
    def __init__(self):
        self.tools = {
            "github_trending": {
                "description": "Fetch trending GitHub repositories with optional filters. Returns repos with AI summaries and interest scores.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "language": {
                            "type": "string",
                            "description": "Programming language filter (python, javascript, rust, go, etc.)"
                        },
                        "since": {
                            "type": "string",
                            "enum": ["daily", "weekly", "monthly"],
                            "description": "Time period for trending",
                            "default": "daily"
                        },
                        "min_stars": {
                            "type": "integer",
                            "description": "Minimum star count",
                            "default": 0
                        },
                        "limit": {
                            "type": "integer",
                            "description": "Maximum number of repos to return",
                            "default": 10
                        },
                        "topic": {
                            "type": "string",
                            "description": "Topic filter (machine-learning, llm, docker, etc.)"
                        }
                    }
                }
            },
            "github_analyze": {
                "description": "Analyze a GitHub repository and get AI-powered summary with category, complexity, and interest score.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "repo_name": {
                            "type": "string",
                            "description": "Repository name in owner/repo format"
                        },
                        "description": {
                            "type": "string",
                            "description": "Optional description to use for analysis"
                        }
                    },
                    "required": ["repo_name"]
                }
            },
            "github_clone": {
                "description": "Clone a GitHub repository to the local workspace.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "repo_name": {
                            "type": "string",
                            "description": "Repository name in owner/repo format"
                        }
                    },
                    "required": ["repo_name"]
                }
            },
            "github_interests": {
                "description": "Get or update your interest preferences for filtering repos.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "action": {
                            "type": "string",
                            "enum": ["get", "add_keyword", "remove_keyword"],
                            "description": "Action to perform",
                            "default": "get"
                        },
                        "keyword": {
                            "type": "string",
                            "description": "Keyword to add or remove (for add/remove actions)"
                        }
                    }
                }
            },
            "github_history": {
                "description": "Get clone history showing previously cloned repositories.",
                "inputSchema": {
                    "type": "object",
                    "properties": {}
                }
            },
            "github_run": {
                "description": "Run a cloned repository and get the preview URL. Detects project type (Node.js, Python, Docker, etc.), installs dependencies, and starts the dev server.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "repo_name": {
                            "type": "string",
                            "description": "Repository name in owner/repo format"
                        },
                        "auto_install": {
                            "type": "boolean",
                            "description": "Whether to auto-install dependencies",
                            "default": True
                        }
                    },
                    "required": ["repo_name"]
                }
            },
            "github_stop": {
                "description": "Stop a running repository.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "repo_name": {
                            "type": "string",
                            "description": "Repository name in owner/repo format"
                        }
                    },
                    "required": ["repo_name"]
                }
            },
            "github_running": {
                "description": "Get all currently running projects with their preview URLs.",
                "inputSchema": {
                    "type": "object",
                    "properties": {}
                }
            },
            "github_check_deps": {
                "description": "Check if required dependencies for a project are installed. Returns missing dependencies with install commands (e.g., 'winget install GoLang.Go' for Go).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "repo_name": {
                            "type": "string",
                            "description": "Repository name to check dependencies for (optional)"
                        },
                        "project_type": {
                            "type": "string",
                            "enum": ["nodejs", "python-fastapi", "python-flask", "python-streamlit", "docker", "go", "rust"],
                            "description": "Project type to check dependencies for (optional)"
                        }
                    }
                }
            },
            "github_cleanup_stats": {
                "description": "Get workspace statistics including total repos, disk space used, and largest repos.",
                "inputSchema": {
                    "type": "object",
                    "properties": {}
                }
            },
            "github_cleanup_list": {
                "description": "List all cloned repositories with their sizes and last modified dates.",
                "inputSchema": {
                    "type": "object",
                    "properties": {}
                }
            },
            "github_cleanup_delete": {
                "description": "Delete a specific cloned repository to free up disk space.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "repo_name": {
                            "type": "string",
                            "description": "Repository name in owner/repo format"
                        },
                        "remove_from_history": {
                            "type": "boolean",
                            "description": "Whether to also remove from history.json",
                            "default": True
                        }
                    },
                    "required": ["repo_name"]
                }
            }
        }
    
    async def handle_request(self, request: dict) -> dict:
        """Handle incoming MCP request"""
        method = request.get("method")
        params = request.get("params", {})
        request_id = request.get("id")
        
        if method == "initialize":
            return self._create_response(request_id, {
                "protocolVersion": "2024-11-05",
                "capabilities": {
                    "tools": {}
                },
                "serverInfo": {
                    "name": "github-trending-agent",
                    "version": "2.1.0"
                }
            })
        
        elif method == "tools/list":
            tools_list = [
                {
                    "name": name,
                    "description": info["description"],
                    "inputSchema": info["inputSchema"]
                }
                for name, info in self.tools.items()
            ]
            return self._create_response(request_id, {"tools": tools_list})
        
        elif method == "tools/call":
            tool_name = params.get("name")
            tool_args = params.get("arguments", {})
            
            try:
                result = await self._execute_tool(tool_name, tool_args)
                return self._create_response(request_id, {
                    "content": [{
                        "type": "text",
                        "text": json.dumps(result, indent=2, ensure_ascii=False)
                    }]
                })
            except Exception as e:
                return self._create_error(request_id, str(e))
        
        elif method == "notifications/initialized":
            return None  # No response needed for notifications
        
        else:
            return self._create_error(request_id, f"Unknown method: {method}")
    
    async def _execute_tool(self, name: str, args: dict) -> Any:
        """Execute a tool and return results"""
        
        if name == "github_trending":
            # Fetch trending repos
            repos = trending_service.fetch(
                language=args.get("language"),
                since=args.get("since", "daily"),
                min_stars=args.get("min_stars", 0),
                topic=args.get("topic")
            )
            
            limit = args.get("limit", 10)
            repos = repos[:limit]
            
            # Generate summaries and add interest scores
            results = []
            for repo in repos:
                summary = await analyzer_service.generate_summary(repo)
                score = interest_service.calculate_interest_score(repo, summary)
                
                results.append({
                    "name": repo["name"],
                    "url": repo["url"],
                    "description": repo.get("description", ""),
                    "language": repo.get("language", "Unknown"),
                    "stars": repo.get("total_stars", "0"),
                    "stars_today": repo.get("stars_today", ""),
                    "summary": summary.get("summary", ""),
                    "category": summary.get("category", "unknown"),
                    "interest_score": round(score, 2),
                    "interest_level": "high" if score >= 0.7 else "medium" if score >= 0.5 else "low"
                })
            
            return {
                "count": len(results),
                "repos": results
            }
        
        elif name == "github_analyze":
            repo_name = args["repo_name"]
            repo_data = {
                "name": repo_name,
                "url": f"https://github.com/{repo_name}",
                "description": args.get("description", ""),
                "language": "Unknown",
                "total_stars": "0"
            }
            
            summary = await analyzer_service.generate_summary(repo_data)
            score = interest_service.calculate_interest_score(repo_data, summary)
            
            return {
                "repo": repo_name,
                "url": repo_data["url"],
                "summary": summary,
                "interest_score": round(score, 2),
                "interest_level": "high" if score >= 0.7 else "medium" if score >= 0.5 else "low"
            }
        
        elif name == "github_clone":
            repo_name = args["repo_name"]
            repo_url = f"https://github.com/{repo_name}"
            
            # Check if already cloned
            if clone_service.is_cloned(repo_name):
                return {
                    "status": "already_cloned",
                    "repo": repo_name,
                    "message": f"{repo_name} is already cloned"
                }
            
            result = clone_service.clone(repo_name, repo_url)
            return result
        
        elif name == "github_interests":
            action = args.get("action", "get")
            
            if action == "get":
                return interest_service.get_interests()
            
            elif action == "add_keyword":
                keyword = args.get("keyword")
                if keyword:
                    interests = interest_service.get_interests()
                    if keyword not in interests.get("include_keywords", []):
                        interests["include_keywords"].append(keyword)
                        interest_service.update_interests(interests)
                    return {"status": "added", "keyword": keyword}
                return {"error": "keyword required"}
            
            elif action == "remove_keyword":
                keyword = args.get("keyword")
                if keyword:
                    interests = interest_service.get_interests()
                    if keyword in interests.get("include_keywords", []):
                        interests["include_keywords"].remove(keyword)
                        interest_service.update_interests(interests)
                    return {"status": "removed", "keyword": keyword}
                return {"error": "keyword required"}
        
        elif name == "github_history":
            return clone_service.get_history()
        
        elif name == "github_run":
            repo_name = args["repo_name"]
            auto_install = args.get("auto_install", True)
            
            result = runner_service.run_project(repo_name, auto_install)
            return result
        
        elif name == "github_stop":
            repo_name = args["repo_name"]
            result = runner_service.stop_project(repo_name)
            return result
        
        elif name == "github_running":
            return runner_service.get_running()
        
        elif name == "github_check_deps":
            return runner_service.check_dependencies(
                repo_name=args.get("repo_name"),
                project_type=args.get("project_type")
            )
        
        elif name == "github_cleanup_stats":
            stats = cleanup_service.get_stats()
            return {
                "total_repos": stats["total_repos"],
                "total_size_mb": stats["total_size_mb"],
                "total_size_gb": stats["total_size_gb"],
                "largest_repos": stats["repos"][:5]  # Top 5
            }
        
        elif name == "github_cleanup_list":
            repos = cleanup_service.list_repos()
            return {
                "repos": repos,
                "count": len(repos)
            }
        
        elif name == "github_cleanup_delete":
            repo_name = args["repo_name"]
            remove_from_history = args.get("remove_from_history", True)
            result = cleanup_service.delete_repo(repo_name, remove_from_history)
            return result
        
        else:
            raise ValueError(f"Unknown tool: {name}")
    
    def _create_response(self, request_id: Any, result: Any) -> dict:
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": result
        }
    
    def _create_error(self, request_id: Any, message: str) -> dict:
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {
                "code": -32000,
                "message": message
            }
        }


async def main():
    """Main entry point for MCP server"""
    server = MCPServer()
    
    # Read from stdin, write to stdout (MCP stdio transport)
    while True:
        try:
            line = sys.stdin.readline()
            if not line:
                break
            
            request = json.loads(line)
            response = await server.handle_request(request)
            
            if response:
                sys.stdout.write(json.dumps(response) + "\n")
                sys.stdout.flush()
                
        except json.JSONDecodeError:
            continue
        except KeyboardInterrupt:
            break
        except Exception as e:
            error_response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {
                    "code": -32603,
                    "message": str(e)
                }
            }
            sys.stdout.write(json.dumps(error_response) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    asyncio.run(main())
