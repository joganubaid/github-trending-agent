#!/usr/bin/env python3
"""
Claude Desktop Integration
Run this from Claude Desktop to analyze trending repos interactively
"""

import json
import os
from pathlib import Path

def analyze_results():
    """Analyze test results and provide summary"""
    workspace = Path("C:\\github-trending-workspace")
    results_file = workspace / "test_results.json"
    
    if not results_file.exists():
        print("❌ No results found. Run the agent first!")
        return
    
    with open(results_file, 'r') as f:
        results = json.load(f)
    
    print("📊 GitHub Trending Agent - Results Analysis")
    print("=" * 60)
    
    # Statistics
    total = len(results)
    successful = sum(1 for r in results.values() if r['status'] == 'success')
    failed = total - successful
    
    # Group by project type
    by_type = {}
    for repo, data in results.items():
        ptype = data.get('project_type', 'unknown')
        by_type[ptype] = by_type.get(ptype, 0) + 1
    
    print(f"\n📈 Overall Statistics:")
    print(f"  Total Repositories: {total}")
    print(f"  ✅ Successful: {successful}")
    print(f"  ❌ Failed: {failed}")
    print(f"  Success Rate: {successful/total*100:.1f}%")
    
    print(f"\n🏗️  Project Types:")
    for ptype, count in sorted(by_type.items(), key=lambda x: x[1], reverse=True):
        print(f"  {ptype}: {count}")
    
    print(f"\n✅ Successful Setups:")
    for repo, data in results.items():
        if data['status'] == 'success':
            print(f"  • {repo} ({data['project_type']})")
    
    print(f"\n❌ Failed Setups:")
    for repo, data in results.items():
        if data['status'] != 'success':
            errors = ', '.join(data.get('errors', ['Unknown error']))
            print(f"  • {repo} - {errors}")
    
    print(f"\n📁 Workspace: {workspace}")
    print(f"💡 Tip: Ask Claude to help you explore specific repos!")

def list_repos():
    """List all cloned repositories"""
    workspace = Path("C:\\github-trending-workspace")
    
    print("📦 Cloned Repositories:")
    print("=" * 60)
    
    if not workspace.exists():
        print("❌ Workspace not found!")
        return
    
    repos = [d for d in workspace.iterdir() if d.is_dir() and not d.name.startswith('.')]
    
    for repo in sorted(repos):
        size_mb = sum(f.stat().st_size for f in repo.rglob('*') if f.is_file()) / 1024 / 1024
        print(f"  📁 {repo.name} ({size_mb:.1f} MB)")
    
    print(f"\nTotal: {len(repos)} repositories")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == 'list':
        list_repos()
    else:
        analyze_results()
