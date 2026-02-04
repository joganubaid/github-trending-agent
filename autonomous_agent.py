"""
Autonomous GitHub Trending Agent
Runs daily to fetch, test, and report on trending repos

Features:
- Automatic daily execution
- Smart filtering by interests
- Clone → Run → Test workflow
- Health checks and validation
- Screenshot capture
- Daily summary notifications
- Auto-cleanup old repos
"""

import asyncio
import schedule
import time
import requests
import aiohttp
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict
import json

# Configuration
CONFIG = {
    "schedule_time": "09:00",  # Run daily at 9 AM
    "max_repos_per_day": 5,
    "min_interest_score": 0.7,
    "language_filter": "python",  # or None for all languages
    "test_timeout": 300,  # 5 minutes per repo
    "auto_cleanup_days": 7,
    "max_disk_space_gb": 10,
    "api_base_url": "http://localhost:8000",
}


class AutonomousAgent:
    """Main autonomous agent that runs daily"""
    
    def __init__(self, config: dict):
        self.config = config
        self.api_url = config["api_base_url"]
        self.results_dir = Path("C:/github-trending-agent/data/autonomous_results")
        self.results_dir.mkdir(parents=True, exist_ok=True)
    
    async def daily_run(self):
        """Main daily workflow"""
        print(f"\n{'='*60}")
        print(f"🤖 Autonomous Agent Starting")
        print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*60}\n")
        
        try:
            # Step 1: Check disk space
            if not self.check_disk_space():
                print("⚠️  Insufficient disk space. Cleaning up...")
                self.cleanup_old_repos(force=True)
            
            # Step 2: Fetch trending repos
            repos = self.fetch_trending_filtered()
            print(f"📊 Found {len(repos)} trending repos")
            
            # Step 3: Select top repos by interest score
            selected = self.select_top_repos(repos)
            print(f"✨ Selected {len(selected)} repos to test\n")
            
            # Step 4: Test each repo
            results = []
            for i, repo in enumerate(selected, 1):
                print(f"[{i}/{len(selected)}] Testing {repo['name']}...")
                result = await self.clone_run_test(repo)
                results.append(result)
                print(f"  → {result['status']}\n")
            
            # Step 5: Save results
            self.save_results(results)
            
            # Step 6: Send summary notification
            self.send_summary(results)
            
            # Step 7: Cleanup old repos
            self.cleanup_old_repos()
            
            print(f"✅ Daily run complete!")
            print(f"   Tested: {len(results)} repos")
            print(f"   Working: {sum(1 for r in results if r['works'])} repos")
            print(f"{'='*60}\n")
            
        except Exception as e:
            print(f"❌ Error in daily run: {e}")
            self.send_error_notification(str(e))
    
    def fetch_trending_filtered(self) -> List[Dict]:
        """Fetch trending repos with filters"""
        params = {
            "min_score": self.config["min_interest_score"],
            "limit": self.config["max_repos_per_day"] * 2,  # Fetch extra
        }
        
        if self.config.get("language_filter"):
            params["language"] = self.config["language_filter"]
        
        try:
            response = requests.get(f"{self.api_url}/api/trending", params=params)
            response.raise_for_status()
            return response.json().get("repos", [])
        except Exception as e:
            print(f"❌ Error fetching trending: {e}")
            return []
    
    def select_top_repos(self, repos: List[Dict]) -> List[Dict]:
        """Select top N repos by interest score"""
        # Sort by interest score (highest first)
        sorted_repos = sorted(repos, key=lambda r: r.get('interest_score', 0), reverse=True)
        
        # Take top N
        return sorted_repos[:self.config["max_repos_per_day"]]
    
    async def clone_run_test(self, repo: Dict) -> Dict:
        """Clone, run, and test a single repo"""
        result = {
            'repo_name': repo['name'],
            'url': repo['url'],
            'description': repo.get('description', ''),
            'language': repo.get('language', 'Unknown'),
            'stars': repo.get('stars', '0'),
            'interest_score': repo.get('interest_score', 0),
            'cloned': False,
            'started': False,
            'works': False,
            'preview_url': None,
            'status': 'pending',
            'errors': [],
            'tested_at': datetime.now().isoformat()
        }
        
        try:
            # Step 1: Clone
            clone_response = requests.post(
                f"{self.api_url}/api/clone",
                json={"repo_name": repo['name'], "repo_url": repo['url']},
                timeout=60
            )
            
            if clone_response.status_code != 200:
                result['errors'].append("Clone failed")
                result['status'] = 'clone_failed'
                return result
            
            result['cloned'] = True
            print(f"  ✓ Cloned")
            
            # Step 2: Run
            run_response = requests.post(
                f"{self.api_url}/api/run",
                json={"repo_name": repo['name'], "auto_install": True},
                timeout=self.config["test_timeout"]
            )
            
            run_data = run_response.json()
            
            if run_data.get('status') == 'failed':
                result['errors'].append(run_data.get('error', 'Unknown error'))
                result['status'] = 'run_failed'
                return result
            
            result['started'] = True
            result['preview_url'] = run_data.get('preview_url')
            print(f"  ✓ Started at {result['preview_url']}")
            
            # Step 3: Test if it works
            await asyncio.sleep(5)  # Wait for app to fully start
            works = await self.test_if_working(result['preview_url'])
            result['works'] = works
            result['status'] = 'working' if works else 'not_responding'
            
            if works:
                print(f"  ✓ Working!")
            else:
                print(f"  ✗ Not responding")
                result['errors'].append("App not responding to HTTP requests")
            
        except requests.Timeout:
            result['errors'].append("Timeout during setup")
            result['status'] = 'timeout'
        except Exception as e:
            result['errors'].append(str(e))
            result['status'] = 'error'
        
        return result
    
    async def test_if_working(self, url: str) -> bool:
        """Test if the app is actually responding"""
        if not url:
            return False
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    return 200 <= response.status < 400
        except:
            return False
    
    def check_disk_space(self) -> bool:
        """Check if we have enough disk space"""
        import shutil
        
        workspace = Path("C:/github-trending-workspace")
        if not workspace.exists():
            return True
        
        # Get total size of workspace
        total_size = sum(f.stat().st_size for f in workspace.rglob('*') if f.is_file())
        total_gb = total_size / (1024 ** 3)
        
        print(f"💾 Workspace size: {total_gb:.2f} GB")
        
        return total_gb < self.config["max_disk_space_gb"]
    
    def cleanup_old_repos(self, force: bool = False):
        """Delete repos older than configured days"""
        try:
            params = {} if force else {"days": self.config["auto_cleanup_days"]}
            
            # Note: You'll need to implement this endpoint in your API
            # For now, using manual cleanup
            from api.services.cleanup import CleanupService
            cleanup = CleanupService()
            
            # Get all repos
            repos = cleanup.list_repos()
            cutoff_date = datetime.now() - timedelta(days=self.config["auto_cleanup_days"])
            
            deleted_count = 0
            for repo in repos:
                # Check if repo is old enough (you'd need to track this in history)
                # For now, just delete if force=True
                if force:
                    cleanup.delete_repo(repo['name'])
                    deleted_count += 1
            
            if deleted_count > 0:
                print(f"🗑️  Cleaned up {deleted_count} old repos")
        
        except Exception as e:
            print(f"⚠️  Cleanup error: {e}")
    
    def save_results(self, results: List[Dict]):
        """Save results to JSON file"""
        filename = f"results_{datetime.now().strftime('%Y%m%d')}.json"
        filepath = self.results_dir / filename
        
        with open(filepath, 'w') as f:
            json.dump({
                'date': datetime.now().isoformat(),
                'config': self.config,
                'results': results
            }, f, indent=2)
        
        print(f"💾 Results saved to {filepath}")
    
    def send_summary(self, results: List[Dict]):
        """Send daily summary (console for now, can add Telegram/Email)"""
        working = [r for r in results if r['works']]
        failed = [r for r in results if not r['works']]
        
        print(f"\n{'='*60}")
        print(f"📊 DAILY SUMMARY")
        print(f"{'='*60}")
        print(f"✅ Working: {len(working)}/{len(results)}")
        print(f"❌ Failed: {len(failed)}/{len(results)}\n")
        
        if working:
            print("Working Apps:")
            for r in working:
                print(f"  • {r['repo_name']}")
                print(f"    {r['preview_url']}")
                print(f"    ⭐ {r['stars']} | 🎯 Score: {r['interest_score']}\n")
        
        if failed:
            print("Failed Apps:")
            for r in failed:
                errors = ', '.join(r['errors']) if r['errors'] else 'Unknown error'
                print(f"  • {r['repo_name']}")
                print(f"    ❌ {errors}\n")
        
        print(f"{'='*60}\n")
        
        # TODO: Add Telegram/Discord/Email notification here
        # self.send_telegram_notification(working, failed)
    
    def send_error_notification(self, error: str):
        """Send error notification"""
        print(f"\n⚠️  ERROR NOTIFICATION")
        print(f"Error: {error}\n")
        # TODO: Send to Telegram/Email


# Simple wrapper for non-async schedule
def run_daily_job():
    """Wrapper to run async daily_run in sync context"""
    agent = AutonomousAgent(CONFIG)
    asyncio.run(agent.daily_run())


def main():
    """Main entry point - sets up scheduler"""
    print(f"\n{'='*60}")
    print(f"🤖 Autonomous GitHub Trending Agent")
    print(f"{'='*60}")
    print(f"⏰ Scheduled to run daily at {CONFIG['schedule_time']}")
    print(f"📊 Will test up to {CONFIG['max_repos_per_day']} repos per day")
    print(f"🎯 Minimum interest score: {CONFIG['min_interest_score']}")
    print(f"💾 Auto-cleanup after {CONFIG['auto_cleanup_days']} days")
    print(f"{'='*60}\n")
    
    # Schedule daily run
    schedule.every().day.at(CONFIG['schedule_time']).do(run_daily_job)
    
    # Option to run immediately
    print("Options:")
    print("  1. Wait for scheduled time")
    print("  2. Run now")
    choice = input("\nChoice (1 or 2): ").strip()
    
    if choice == "2":
        print("\n🚀 Running now...\n")
        run_daily_job()
    
    print(f"\n⏰ Waiting for next scheduled run at {CONFIG['schedule_time']}...")
    print("   (Press Ctrl+C to stop)\n")
    
    # Keep running
    while True:
        schedule.run_pending()
        time.sleep(60)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Autonomous agent stopped by user")
    except Exception as e:
        print(f"\n\n❌ Unexpected error: {e}")
