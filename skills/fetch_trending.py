#!/usr/bin/env python3
"""
CLI Skill: Fetch Trending Repositories
Can be run standalone or called by Claude/other agents

Usage:
    python fetch_trending.py [options]
    
Options:
    --language LANG      Filter by programming language
    --since PERIOD       Time period: daily, weekly, monthly (default: daily)
    --spoken-lang CODE   Spoken language code (en, zh, ja, etc.)
    --min-stars N        Minimum star count
    --sort BY            Sort by: stars, forks, updated (default: stars)
    --topic TOPIC        Filter by topic
    --limit N            Max repos to return (default: 10)
    --format FMT         Output format: json, markdown, summary (default: json)
    --refresh            Force refresh from GitHub

Example:
    python fetch_trending.py --language python --min-stars 100 --format summary
"""

import sys
import json
import argparse
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "api"))

from services.trending import TrendingService
from services.interests import InterestService

def main():
    parser = argparse.ArgumentParser(description="Fetch trending GitHub repositories")
    parser.add_argument("--language", "-l", help="Programming language filter")
    parser.add_argument("--since", "-s", default="daily", 
                        choices=["daily", "weekly", "monthly"],
                        help="Time period")
    parser.add_argument("--spoken-lang", help="Spoken language code")
    parser.add_argument("--min-stars", type=int, default=0, help="Minimum stars")
    parser.add_argument("--sort", default="stars",
                        choices=["stars", "forks", "updated"],
                        help="Sort order")
    parser.add_argument("--topic", help="Topic filter")
    parser.add_argument("--limit", "-n", type=int, default=10, help="Max repos")
    parser.add_argument("--format", "-f", default="json",
                        choices=["json", "markdown", "summary"],
                        help="Output format")
    parser.add_argument("--refresh", "-r", action="store_true",
                        help="Force refresh from GitHub")
    parser.add_argument("--with-scores", action="store_true",
                        help="Include interest scores")
    
    args = parser.parse_args()
    
    # Initialize services
    trending = TrendingService()
    interests = InterestService()
    
    # Load or fetch repos
    if args.refresh:
        repos = trending.fetch(
            language=args.language,
            since=args.since,
            spoken_language=args.spoken_lang,
            min_stars=args.min_stars,
            sort_by=args.sort,
            topic=args.topic
        )
        trending.save_trending(repos, {
            'language': args.language,
            'since': args.since,
            'min_stars': args.min_stars,
            'topic': args.topic
        })
    else:
        cached = trending.load_trending()
        repos = cached.get('repos', [])
        # Apply filters to cached data
        repos = trending._apply_filters(repos, args.min_stars, args.sort, args.topic)
        
        if args.language:
            repos = [r for r in repos 
                    if r.get('language', '').lower() == args.language.lower()]
    
    # Limit results
    repos = repos[:args.limit]
    
    # Add interest scores if requested
    if args.with_scores:
        for repo in repos:
            score = interests.calculate_interest_score(repo)
            repo['interest_score'] = round(score, 2)
            repo['interest_level'] = (
                'high' if score >= 0.7 else
                'medium' if score >= 0.5 else
                'low'
            )
    
    # Output in requested format
    if args.format == "json":
        print(json.dumps({
            'count': len(repos),
            'repos': repos
        }, indent=2, ensure_ascii=False))
    
    elif args.format == "markdown":
        print("# 🔥 Trending GitHub Repos\n")
        for i, repo in enumerate(repos, 1):
            score_badge = ""
            if args.with_scores:
                level = repo.get('interest_level', 'medium')
                emoji = '🟢' if level == 'high' else '🟡' if level == 'medium' else '🔴'
                score_badge = f" {emoji} {int(repo.get('interest_score', 0.5) * 100)}%"
            
            print(f"## {i}. [{repo['name']}]({repo['url']}){score_badge}")
            print(f"⭐ {repo.get('total_stars', 'N/A')} | "
                  f"🔥 {repo.get('stars_today', 'N/A')} | "
                  f"💻 {repo.get('language', 'Unknown')}")
            print(f"\n{repo.get('description', 'No description')}\n")
    
    elif args.format == "summary":
        print(f"📊 Found {len(repos)} trending repos")
        print("-" * 40)
        for i, repo in enumerate(repos, 1):
            stars = repo.get('total_stars', '?')
            lang = repo.get('language', '?')
            score = ""
            if args.with_scores:
                score = f" [{int(repo.get('interest_score', 0.5) * 100)}%]"
            print(f"{i}. {repo['name']} (⭐{stars}, {lang}){score}")
            desc = repo.get('description', '')[:60]
            if desc:
                print(f"   {desc}...")
        print("-" * 40)

if __name__ == "__main__":
    main()
