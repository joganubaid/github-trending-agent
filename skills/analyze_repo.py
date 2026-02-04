#!/usr/bin/env python3
"""
CLI Skill: Analyze Repository
Generate AI-powered summary for a repository

Usage:
    python analyze_repo.py <repo_name> [options]
    
Options:
    --description DESC   Repository description (optional)
    --language LANG      Programming language (optional)
    --format FMT         Output format: json, markdown (default: json)
    --force              Force re-analysis even if cached

Example:
    python analyze_repo.py langchain-ai/langchain --format markdown
"""

import sys
import json
import argparse
import asyncio
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "api"))

from services.analyzer import AnalyzerService
from services.interests import InterestService

async def analyze(args):
    analyzer = AnalyzerService()
    interests = InterestService()
    
    # Build repo data
    repo_data = {
        'name': args.repo,
        'url': f"https://github.com/{args.repo}",
        'description': args.description or '',
        'language': args.language or 'Unknown',
        'total_stars': '0'
    }
    
    # Check for cached summary
    if not args.force:
        cached = analyzer._load_summary(args.repo)
        if cached:
            summary = cached
        else:
            summary = await analyzer.generate_summary(repo_data)
    else:
        summary = await analyzer.generate_summary(repo_data)
    
    # Calculate interest score
    interest_score = interests.calculate_interest_score(repo_data, summary)
    
    result = {
        'repo': args.repo,
        'url': repo_data['url'],
        'summary': summary,
        'interest_score': round(interest_score, 2),
        'interest_level': (
            'high' if interest_score >= 0.7 else
            'medium' if interest_score >= 0.5 else
            'low'
        )
    }
    
    # Output in requested format
    if args.format == "json":
        print(json.dumps(result, indent=2, ensure_ascii=False))
    
    elif args.format == "markdown":
        level = result['interest_level']
        emoji = '🟢' if level == 'high' else '🟡' if level == 'medium' else '🔴'
        
        print(f"# 📊 Analysis: {args.repo}\n")
        print(f"**Interest Score:** {emoji} {int(interest_score * 100)}% ({level})\n")
        
        if summary.get('summary'):
            print(f"## Summary\n{summary['summary']}\n")
        
        if summary.get('category'):
            print(f"**Category:** {summary['category']}")
        if summary.get('complexity'):
            print(f"**Complexity:** {summary['complexity']}")
        if summary.get('use_case'):
            print(f"**Use Case:** {summary['use_case']}")
        
        if summary.get('interest_tags'):
            tags = ', '.join(summary['interest_tags'])
            print(f"**Tags:** {tags}")
        
        if summary.get('is_enterprise'):
            print("\n⚠️ **Note:** This appears to be an enterprise/framework update")
        
        print(f"\n**Analysis Source:** {summary.get('source', 'unknown')}")
        print(f"\n🔗 [View on GitHub]({repo_data['url']})")

def main():
    parser = argparse.ArgumentParser(description="Analyze a GitHub repository")
    parser.add_argument("repo", help="Repository name (owner/repo)")
    parser.add_argument("--description", "-d", help="Repository description")
    parser.add_argument("--language", "-l", help="Programming language")
    parser.add_argument("--format", "-f", default="json",
                        choices=["json", "markdown"],
                        help="Output format")
    parser.add_argument("--force", action="store_true",
                        help="Force re-analysis")
    
    args = parser.parse_args()
    
    # Run async analysis
    asyncio.run(analyze(args))

if __name__ == "__main__":
    main()
