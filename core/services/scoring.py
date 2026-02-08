"""
Scoring Service
Custom scoring models and preference learning
"""

import os
import json
from typing import Dict, Any, List, Optional
from pathlib import Path
from datetime import datetime
from collections import defaultdict

DATA_DIR = Path(__file__).parent.parent.parent / "data"


class ScoringService:
    """
    Custom scoring models for ranking repositories.
    
    Features:
    - Interest-based scoring (keywords, languages, topics)
    - Behavior learning (track clones, runs, dismissals)
    - Exportable/importable preferences
    """
    
    def __init__(self):
        self.data_dir = DATA_DIR / "scoring"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self.weights_file = self.data_dir / "weights.json"
        self.history_file = self.data_dir / "history.json"
        
        self._load_data()
    
    def _load_data(self):
        """Load scoring data"""
        # Default weights
        self.weights = {
            "stars": 0.2,
            "stars_today": 0.3,
            "language_match": 0.25,
            "topic_match": 0.15,
            "keyword_match": 0.1
        }
        
        # User behavior history
        self.history = {
            "cloned": [],
            "run": [],
            "dismissed": [],
            "language_affinity": {},
            "topic_affinity": {}
        }
        
        try:
            if self.weights_file.exists():
                self.weights.update(json.loads(self.weights_file.read_text()))
        except:
            pass
        
        try:
            if self.history_file.exists():
                self.history.update(json.loads(self.history_file.read_text()))
        except:
            pass
    
    def _save_data(self):
        """Save scoring data"""
        self.weights_file.write_text(json.dumps(self.weights, indent=2))
        self.history_file.write_text(json.dumps(self.history, indent=2, default=str))
    
    def score_repo(
        self,
        repo: Dict[str, Any],
        interests: Dict[str, Any] = None
    ) -> float:
        """
        Calculate a score for a repository.
        
        Args:
            repo: Repository data
            interests: User interests (keywords, languages, topics)
        
        Returns:
            Score between 0 and 100
        """
        score = 0.0
        interests = interests or {}
        
        # Star-based score (normalized to 0-100)
        stars = self._parse_stars(repo.get("total_stars", repo.get("stars", 0)))
        star_score = min(stars / 1000, 1.0) * 100  # Cap at 100k stars
        score += star_score * self.weights["stars"]
        
        # Today's stars score
        stars_today = self._parse_stars(repo.get("stars_today", 0))
        today_score = min(stars_today / 100, 1.0) * 100  # Cap at 100
        score += today_score * self.weights["stars_today"]
        
        # Language match
        repo_lang = (repo.get("language") or "").lower()
        preferred_langs = [l.lower() for l in interests.get("languages", [])]
        lang_affinity = self.history.get("language_affinity", {})
        
        if repo_lang in preferred_langs:
            score += 100 * self.weights["language_match"]
        elif repo_lang in lang_affinity:
            # Learned preference
            affinity = lang_affinity[repo_lang]
            score += (affinity / max(lang_affinity.values(), default=1)) * 50 * self.weights["language_match"]
        
        # Topic match
        repo_topics = [t.lower() for t in repo.get("topics", [])]
        preferred_topics = [t.lower() for t in interests.get("topics", [])]
        topic_affinity = self.history.get("topic_affinity", {})
        
        matched_topics = set(repo_topics) & set(preferred_topics)
        if matched_topics:
            topic_score = (len(matched_topics) / len(preferred_topics)) * 100
            score += topic_score * self.weights["topic_match"]
        
        # Also check learned topic affinity
        for topic in repo_topics:
            if topic in topic_affinity:
                score += (topic_affinity[topic] / 10) * self.weights["topic_match"]
        
        # Keyword match in name/description
        keywords = interests.get("include_keywords", [])
        repo_text = (
            (repo.get("name") or "") + " " +
            (repo.get("description") or "")
        ).lower()
        
        matched_keywords = sum(1 for k in keywords if k.lower() in repo_text)
        if matched_keywords and keywords:
            keyword_score = (matched_keywords / len(keywords)) * 100
            score += keyword_score * self.weights["keyword_match"]
        
        # Penalty for dismissed repos
        if repo.get("name") in self.history.get("dismissed", []):
            score *= 0.1
        
        return round(min(score, 100), 2)
    
    def _parse_stars(self, stars) -> int:
        """Parse stars from string or int"""
        if isinstance(stars, int):
            return stars
        if isinstance(stars, str):
            stars = stars.replace(",", "").replace("k", "000").replace("K", "000")
            try:
                return int(float(stars))
            except:
                return 0
        return 0
    
    def record_action(
        self,
        action: str,
        repo_name: str,
        repo_data: Dict = None
    ):
        """
        Record a user action for learning.
        
        Args:
            action: 'clone', 'run', 'dismiss'
            repo_name: Repository name
            repo_data: Optional repository details
        """
        repo_data = repo_data or {}
        
        if action == "clone":
            if repo_name not in self.history["cloned"]:
                self.history["cloned"].append(repo_name)
                self._update_affinities(repo_data, weight=1)
        
        elif action == "run":
            if repo_name not in self.history["run"]:
                self.history["run"].append(repo_name)
                self._update_affinities(repo_data, weight=2)  # Running is stronger signal
        
        elif action == "dismiss":
            if repo_name not in self.history["dismissed"]:
                self.history["dismissed"].append(repo_name)
                self._update_affinities(repo_data, weight=-1)  # Negative weight
        
        self._save_data()
    
    def _update_affinities(self, repo_data: Dict, weight: int):
        """Update language and topic affinities"""
        # Language affinity
        lang = repo_data.get("language")
        if lang:
            lang = lang.lower()
            current = self.history["language_affinity"].get(lang, 0)
            self.history["language_affinity"][lang] = max(0, current + weight)
        
        # Topic affinity
        for topic in repo_data.get("topics", []):
            topic = topic.lower()
            current = self.history["topic_affinity"].get(topic, 0)
            self.history["topic_affinity"][topic] = max(0, current + weight)
    
    def get_weights(self) -> Dict[str, float]:
        """Get current scoring weights"""
        return self.weights
    
    def update_weights(self, weights: Dict[str, float]) -> Dict[str, Any]:
        """Update scoring weights"""
        # Validate weights
        for key in weights:
            if key not in self.weights:
                return {"error": f"Unknown weight: {key}"}
            if not (0 <= weights[key] <= 1):
                return {"error": f"Weight must be between 0 and 1: {key}"}
        
        self.weights.update(weights)
        self._save_data()
        
        return {"status": "updated", "weights": self.weights}
    
    def get_learned_preferences(self) -> Dict[str, Any]:
        """Get learned preferences from behavior"""
        # Sort by affinity
        top_languages = sorted(
            self.history["language_affinity"].items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]
        
        top_topics = sorted(
            self.history["topic_affinity"].items(),
            key=lambda x: x[1],
            reverse=True
        )[:20]
        
        return {
            "total_cloned": len(self.history["cloned"]),
            "total_run": len(self.history["run"]),
            "total_dismissed": len(self.history["dismissed"]),
            "top_languages": dict(top_languages),
            "top_topics": dict(top_topics)
        }
    
    def export_config(self) -> Dict[str, Any]:
        """Export scoring configuration"""
        return {
            "version": "1.0",
            "exported_at": datetime.utcnow().isoformat(),
            "weights": self.weights,
            "language_affinity": self.history["language_affinity"],
            "topic_affinity": self.history["topic_affinity"]
        }
    
    def import_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Import scoring configuration"""
        try:
            if "weights" in config:
                self.weights.update(config["weights"])
            
            if "language_affinity" in config:
                self.history["language_affinity"].update(config["language_affinity"])
            
            if "topic_affinity" in config:
                self.history["topic_affinity"].update(config["topic_affinity"])
            
            self._save_data()
            return {"status": "imported"}
        except Exception as e:
            return {"error": str(e)}
    
    def rank_repos(
        self,
        repos: List[Dict],
        interests: Dict = None
    ) -> List[Dict]:
        """Rank repositories by score"""
        scored = []
        for repo in repos:
            score = self.score_repo(repo, interests)
            scored.append({**repo, "score": score})
        
        return sorted(scored, key=lambda x: x["score"], reverse=True)
