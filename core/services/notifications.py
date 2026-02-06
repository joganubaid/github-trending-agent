"""
Notifications Service
Slack, Teams, and other webhook notifications
"""

import os
import httpx
from typing import Dict, Any, List, Optional
from datetime import datetime
import json


class NotificationService:
    """
    Send notifications to various platforms.
    
    Supported:
    - Slack (webhook)
    - Microsoft Teams (webhook)
    - Generic webhooks
    """
    
    def __init__(self):
        self.slack_url = os.getenv("SLACK_WEBHOOK_URL")
        self.teams_url = os.getenv("TEAMS_WEBHOOK_URL")
        self.generic_urls = self._parse_generic_webhooks()
    
    def _parse_generic_webhooks(self) -> List[str]:
        """Parse generic webhook URLs from env"""
        urls = os.getenv("WEBHOOK_URLS", "")
        return [u.strip() for u in urls.split(",") if u.strip()]
    
    @property
    def is_configured(self) -> bool:
        """Check if any notification channel is configured"""
        return bool(self.slack_url or self.teams_url or self.generic_urls)
    
    async def send_slack(self, message: str, blocks: List[Dict] = None) -> Dict[str, Any]:
        """Send a Slack notification"""
        if not self.slack_url:
            return {"error": "Slack webhook not configured"}
        
        payload = {"text": message}
        if blocks:
            payload["blocks"] = blocks
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.slack_url,
                    json=payload,
                    timeout=10.0
                )
                return {
                    "status": "sent" if response.status_code == 200 else "failed",
                    "platform": "slack",
                    "status_code": response.status_code
                }
        except Exception as e:
            return {"error": str(e), "platform": "slack"}
    
    async def send_teams(self, title: str, message: str, facts: List[Dict] = None) -> Dict[str, Any]:
        """Send a Microsoft Teams notification"""
        if not self.teams_url:
            return {"error": "Teams webhook not configured"}
        
        # Teams Adaptive Card format
        card = {
            "@type": "MessageCard",
            "@context": "http://schema.org/extensions",
            "themeColor": "0076D7",
            "summary": title,
            "sections": [{
                "activityTitle": title,
                "text": message,
                "facts": facts or []
            }]
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.teams_url,
                    json=card,
                    timeout=10.0
                )
                return {
                    "status": "sent" if response.status_code == 200 else "failed",
                    "platform": "teams",
                    "status_code": response.status_code
                }
        except Exception as e:
            return {"error": str(e), "platform": "teams"}
    
    async def send_generic(self, data: Dict) -> List[Dict[str, Any]]:
        """Send to all generic webhooks"""
        results = []
        
        for url in self.generic_urls:
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.post(url, json=data, timeout=10.0)
                    results.append({
                        "url": url[:50] + "...",
                        "status": "sent" if response.status_code < 400 else "failed",
                        "status_code": response.status_code
                    })
            except Exception as e:
                results.append({
                    "url": url[:50] + "...",
                    "error": str(e)
                })
        
        return results
    
    async def notify_trending_digest(self, digest: Dict) -> Dict[str, Any]:
        """Send a trending digest notification"""
        repos = digest.get("repos", [])[:5]
        
        # Build message
        title = f"🔥 GitHub Trending Digest - {datetime.utcnow().strftime('%Y-%m-%d')}"
        
        message_lines = [f"Found {digest.get('repo_count', 0)} trending repositories"]
        if digest.get("language"):
            message_lines.append(f"Language: {digest['language']}")
        message_lines.append("")
        
        for repo in repos:
            stars = repo.get('total_stars', repo.get('stars', 'N/A'))
            message_lines.append(f"• **{repo['name']}** ⭐ {stars}")
            if repo.get('description'):
                message_lines.append(f"  {repo['description'][:100]}")
        
        message = "\n".join(message_lines)
        
        results = {"title": title, "platforms": {}}
        
        # Send to all configured platforms
        if self.slack_url:
            results["platforms"]["slack"] = await self.send_slack(f"{title}\n\n{message}")
        
        if self.teams_url:
            facts = [
                {"name": repo["name"], "value": f"⭐ {repo.get('total_stars', 'N/A')}"}
                for repo in repos
            ]
            results["platforms"]["teams"] = await self.send_teams(title, message, facts)
        
        if self.generic_urls:
            results["platforms"]["generic"] = await self.send_generic({
                "type": "trending_digest",
                "title": title,
                "repos": repos,
                "generated_at": digest.get("generated_at"),
                "repo_count": digest.get("repo_count")
            })
        
        return results
    
    async def notify_repo_cloned(self, repo_name: str, path: str) -> Dict[str, Any]:
        """Notify when a repo is cloned"""
        message = f"📦 Repository cloned: **{repo_name}**\nPath: `{path}`"
        
        results = {}
        if self.slack_url:
            results["slack"] = await self.send_slack(message)
        if self.teams_url:
            results["teams"] = await self.send_teams("Repository Cloned", message)
        
        return results
    
    async def notify_project_started(self, repo_name: str, preview_url: str) -> Dict[str, Any]:
        """Notify when a project is started"""
        message = f"🚀 Project running: **{repo_name}**\nPreview: {preview_url}"
        
        results = {}
        if self.slack_url:
            results["slack"] = await self.send_slack(message)
        if self.teams_url:
            results["teams"] = await self.send_teams("Project Started", message, [
                {"name": "Repository", "value": repo_name},
                {"name": "Preview URL", "value": preview_url}
            ])
        
        return results
    
    def get_status(self) -> Dict[str, Any]:
        """Get notification configuration status"""
        return {
            "configured": self.is_configured,
            "platforms": {
                "slack": bool(self.slack_url),
                "teams": bool(self.teams_url),
                "generic": len(self.generic_urls)
            }
        }


# Global instance
_notification_service = None

def get_notification_service() -> NotificationService:
    """Get or create notification service"""
    global _notification_service
    if _notification_service is None:
        _notification_service = NotificationService()
    return _notification_service
