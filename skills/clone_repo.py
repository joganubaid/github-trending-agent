#!/usr/bin/env python3
"""
CLI Skill: Clone Repository
Clone a repository on-demand

Usage:
    python clone_repo.py <repo_name> [options]
    
Options:
    --url URL            Custom clone URL (default: https://github.com/<repo>)
    --workspace DIR      Clone destination directory
    --format FMT         Output format: json, summary (default: summary)

Example:
    python clone_repo.py langchain-ai/langchain --format summary
"""

import sys
import json
import argparse
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "api"))

from services.cloner import CloneService

def main():
    parser = argparse.ArgumentParser(description="Clone a GitHub repository")
    parser.add_argument("repo", help="Repository name (owner/repo)")
    parser.add_argument("--url", help="Custom clone URL")
    parser.add_argument("--workspace", help="Clone destination directory")
    parser.add_argument("--format", "-f", default="summary",
                        choices=["json", "summary"],
                        help="Output format")
    
    args = parser.parse_args()
    
    # Initialize cloner
    workspace = Path(args.workspace) if args.workspace else None
    cloner = CloneService(workspace)
    
    # Build URL
    repo_url = args.url or f"https://github.com/{args.repo}"
    
    # Check if already cloned
    if cloner.is_cloned(args.repo):
        print(f"⚠️  Repository {args.repo} is already cloned!")
        safe_name = args.repo.replace('/', '_')
        print(f"📁 Location: {cloner.workspace / safe_name}")
        return
    
    # Clone
    print(f"📥 Cloning {args.repo}...")
    result = cloner.clone(args.repo, repo_url)
    
    # Output
    if args.format == "json":
        print(json.dumps(result, indent=2, ensure_ascii=False))
    
    elif args.format == "summary":
        if result['status'] == 'success':
            print(f"✅ Successfully cloned {args.repo}!")
            print(f"📁 Path: {result['path']}")
            print(f"📦 Type: {result.get('project_type', 'unknown')}")
            print(f"💾 Size: {result.get('size_mb', '?')} MB")
        else:
            print(f"❌ Failed to clone {args.repo}")
            print(f"Error: {result.get('error', 'Unknown error')}")

if __name__ == "__main__":
    main()
