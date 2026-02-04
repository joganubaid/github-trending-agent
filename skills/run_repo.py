#!/usr/bin/env python3
"""
CLI Skill: Run a cloned repository
Detects project type, installs dependencies, starts dev server, returns preview URL

Usage:
    python run_repo.py owner/repo
    python run_repo.py owner/repo --no-install
    python run_repo.py owner/repo --stop
    python run_repo.py --list

Output formats: json, summary
"""

import sys
import json
import argparse
from pathlib import Path

# Add parent directory for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "api"))

from services.runner import RunnerService


def main():
    parser = argparse.ArgumentParser(description="Run a cloned repository")
    parser.add_argument("repo", nargs="?", help="Repository name (owner/repo)")
    parser.add_argument("--stop", "-x", action="store_true", help="Stop the running project")
    parser.add_argument("--list", "-l", action="store_true", help="List all running projects")
    parser.add_argument("--status", "-s", action="store_true", help="Get project status")
    parser.add_argument("--no-install", action="store_true", help="Skip dependency installation")
    parser.add_argument("--format", "-f", choices=["json", "summary"], default="summary", help="Output format")
    
    args = parser.parse_args()
    
    runner = RunnerService()
    
    # List running projects
    if args.list:
        result = runner.get_running()
        if args.format == "json":
            print(json.dumps(result, indent=2))
        else:
            if result["count"] == 0:
                print("🔴 No projects currently running")
            else:
                print(f"🟢 {result['count']} project(s) running:\n")
                for name, info in result["projects"].items():
                    print(f"  • {name}")
                    print(f"    URL: {info['preview_url']}")
                    print(f"    Type: {info['project_type']}")
                    print(f"    Started: {info.get('started_at', 'unknown')}")
                    print()
        return
    
    if not args.repo:
        parser.print_help()
        return
    
    # Get status
    if args.status:
        result = runner.get_project_status(args.repo)
        if args.format == "json":
            print(json.dumps(result, indent=2))
        else:
            status = result.get("status")
            if status == "running":
                print(f"🟢 {args.repo} is RUNNING")
                print(f"   URL: {result.get('preview_url')}")
                print(f"   Port: {result.get('port')}")
                print(f"   Type: {result.get('project_type')}")
            elif status == "stopped":
                print(f"🟡 {args.repo} is STOPPED")
                print(f"   Type: {result.get('project_type', 'unknown')}")
                print(f"   Can run: {'Yes' if result.get('can_run') else 'No'}")
            else:
                print(f"🔴 {args.repo} is NOT CLONED")
        return
    
    # Stop project
    if args.stop:
        result = runner.stop_project(args.repo)
        if args.format == "json":
            print(json.dumps(result, indent=2))
        else:
            if result["status"] == "stopped":
                print(f"✅ Stopped {args.repo} (port {result.get('port')})")
            elif result["status"] == "not_running":
                print(f"⚠️ {args.repo} was not running")
            else:
                print(f"❌ Error: {result.get('error')}")
        return
    
    # Run project
    print(f"🚀 Starting {args.repo}...")
    
    result = runner.run_project(args.repo, auto_install=not args.no_install)
    
    if args.format == "json":
        print(json.dumps(result, indent=2))
    else:
        status = result.get("status")
        
        if status == "running":
            print(f"\n✅ Project is running!")
            print(f"   📍 Preview URL: {result['preview_url']}")
            print(f"   🔌 Port: {result['port']}")
            print(f"   📦 Type: {result['project_type']}")
            print(f"   💻 Command: {result.get('command')}")
            print(f"\n   Open in browser: {result['preview_url']}")
        elif status == "already_running":
            print(f"\n🟢 Already running!")
            print(f"   📍 Preview URL: {result['preview_url']}")
            print(f"   🔌 Port: {result['port']}")
        elif status == "not_found":
            print(f"\n❌ Repository not cloned!")
            print(f"   Clone it first: python clone_repo.py {args.repo}")
        elif status == "unsupported":
            print(f"\n⚠️ Unsupported project type")
            print(f"   Error: {result.get('error')}")
        else:
            print(f"\n❌ Failed to start")
            print(f"   Error: {result.get('error')}")
            print(f"   Type: {result.get('project_type')}")


if __name__ == "__main__":
    main()
