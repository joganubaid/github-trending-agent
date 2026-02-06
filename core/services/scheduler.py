"""
Scheduler Service
Cron-based auto-fetch and digest generation
"""

import asyncio
import os
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List, Callable
from pathlib import Path
import json

# Try to import APScheduler
try:
    from apscheduler.schedulers.asyncio import AsyncIOScheduler
    from apscheduler.triggers.cron import CronTrigger
    from apscheduler.triggers.interval import IntervalTrigger
    SCHEDULER_AVAILABLE = True
except ImportError:
    SCHEDULER_AVAILABLE = False

DATA_DIR = Path(__file__).parent.parent.parent / "data"


class SchedulerService:
    """
    Automated scheduling for trending fetches and digests.
    
    Features:
    - Cron-based scheduling
    - Daily/hourly digests
    - Webhook notifications
    """
    
    def __init__(self):
        self.scheduler = None
        self.jobs: Dict[str, Any] = {}
        self.digest_dir = DATA_DIR / "digests"
        self.digest_dir.mkdir(parents=True, exist_ok=True)
        
        if SCHEDULER_AVAILABLE:
            self.scheduler = AsyncIOScheduler()
    
    def start(self):
        """Start the scheduler"""
        if self.scheduler and not self.scheduler.running:
            self.scheduler.start()
            return {"status": "started"}
        return {"status": "not_available" if not SCHEDULER_AVAILABLE else "already_running"}
    
    def stop(self):
        """Stop the scheduler"""
        if self.scheduler and self.scheduler.running:
            self.scheduler.shutdown()
            return {"status": "stopped"}
        return {"status": "not_running"}
    
    def add_trending_job(
        self,
        job_id: str = "daily_trending",
        hour: int = 9,
        minute: int = 0,
        language: str = None,
        callback: Callable = None
    ) -> Dict[str, Any]:
        """
        Add a scheduled job to fetch trending repos
        
        Args:
            job_id: Unique job identifier
            hour: Hour to run (0-23)
            minute: Minute to run (0-59)
            language: Optional language filter
            callback: Function to call with results
        """
        if not SCHEDULER_AVAILABLE:
            return {"error": "APScheduler not installed. Run: pip install apscheduler"}
        
        async def fetch_job():
            from core.services.trending import TrendingService
            from core.services.analyzer import AnalyzerService
            
            trending = TrendingService()
            analyzer = AnalyzerService()
            
            repos = trending.fetch(language=language)
            
            # Generate summaries
            summaries = {}
            for repo in repos[:20]:
                try:
                    summary = await analyzer.generate_summary(repo)
                    summaries[repo['name']] = summary
                except:
                    pass
            
            # Save digest
            digest = {
                "generated_at": datetime.utcnow().isoformat(),
                "language": language,
                "repo_count": len(repos),
                "repos": repos[:20],
                "summaries": summaries
            }
            
            self._save_digest(job_id, digest)
            
            if callback:
                await callback(digest)
            
            return digest
        
        self.scheduler.add_job(
            fetch_job,
            CronTrigger(hour=hour, minute=minute),
            id=job_id,
            replace_existing=True
        )
        
        self.jobs[job_id] = {
            "type": "trending",
            "schedule": f"{hour:02d}:{minute:02d} daily",
            "language": language,
            "created_at": datetime.utcnow().isoformat()
        }
        
        return {"status": "scheduled", "job_id": job_id, "schedule": f"{hour:02d}:{minute:02d}"}
    
    def add_interval_job(
        self,
        job_id: str,
        hours: int = 0,
        minutes: int = 0,
        callback: Callable = None
    ) -> Dict[str, Any]:
        """Add a job that runs at regular intervals"""
        if not SCHEDULER_AVAILABLE:
            return {"error": "APScheduler not installed"}
        
        if hours == 0 and minutes == 0:
            return {"error": "Must specify hours or minutes"}
        
        self.scheduler.add_job(
            callback,
            IntervalTrigger(hours=hours, minutes=minutes),
            id=job_id,
            replace_existing=True
        )
        
        interval_str = []
        if hours:
            interval_str.append(f"{hours}h")
        if minutes:
            interval_str.append(f"{minutes}m")
        
        self.jobs[job_id] = {
            "type": "interval",
            "interval": " ".join(interval_str),
            "created_at": datetime.utcnow().isoformat()
        }
        
        return {"status": "scheduled", "job_id": job_id}
    
    def remove_job(self, job_id: str) -> Dict[str, Any]:
        """Remove a scheduled job"""
        if not SCHEDULER_AVAILABLE:
            return {"error": "APScheduler not installed"}
        
        try:
            self.scheduler.remove_job(job_id)
            self.jobs.pop(job_id, None)
            return {"status": "removed", "job_id": job_id}
        except Exception as e:
            return {"error": str(e)}
    
    def list_jobs(self) -> Dict[str, Any]:
        """List all scheduled jobs"""
        return {
            "scheduler_available": SCHEDULER_AVAILABLE,
            "scheduler_running": self.scheduler.running if self.scheduler else False,
            "jobs": self.jobs
        }
    
    def _save_digest(self, job_id: str, digest: Dict):
        """Save digest to file"""
        date_str = datetime.utcnow().strftime("%Y-%m-%d")
        digest_file = self.digest_dir / f"{job_id}_{date_str}.json"
        digest_file.write_text(json.dumps(digest, indent=2))
    
    def get_latest_digest(self, job_id: str = "daily_trending") -> Optional[Dict]:
        """Get the most recent digest"""
        digest_files = sorted(
            self.digest_dir.glob(f"{job_id}_*.json"),
            reverse=True
        )
        
        if digest_files:
            try:
                return json.loads(digest_files[0].read_text())
            except:
                pass
        return None
    
    def get_digests(self, job_id: str = None, limit: int = 7) -> List[Dict]:
        """Get recent digests"""
        pattern = f"{job_id}_*.json" if job_id else "*.json"
        digest_files = sorted(
            self.digest_dir.glob(pattern),
            reverse=True
        )[:limit]
        
        digests = []
        for f in digest_files:
            try:
                data = json.loads(f.read_text())
                data["file"] = f.name
                digests.append(data)
            except:
                pass
        
        return digests


# Global scheduler instance
_scheduler_instance = None

def get_scheduler() -> SchedulerService:
    """Get or create the scheduler instance"""
    global _scheduler_instance
    if _scheduler_instance is None:
        _scheduler_instance = SchedulerService()
    return _scheduler_instance
