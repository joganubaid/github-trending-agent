"""
Interest Matching Service
Filters repos based on user interests and learns from behavior
"""

import json
from pathlib import Path
from typing import List, Set

DATA_DIR = Path(__file__).parent.parent.parent / "data"

DEFAULT_INTERESTS = {
    "include_keywords": [
        "llm", "ai", "gpt", "agent", "rag", "embedding", "vector",
        "language model", "transformer", "machine learning", "ml",
        "neural", "chatbot", "anthropic", "openai", "ollama", "langchain"
    ],
    "exclude_keywords": [
        "supabase", "vercel", "netlify", "enterprise", "pricing",
        "ui update", "patch", "hotfix", "changelog"
    ],
    "preferred_languages": ["python", "typescript", "javascript", "rust"],
    "min_stars": 50,
    "hide_enterprise": True
}

class InterestService:
    def __init__(self):
        self.interests = self._load_interests()
    
    def _load_interests(self) -> dict:
        """Load user interests from file"""
        try:
            with open(DATA_DIR / "interests.json", 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            self._save_interests(DEFAULT_INTERESTS)
            return DEFAULT_INTERESTS
    
    def _save_interests(self, interests: dict) -> None:
        """Save interests to file"""
        DATA_DIR.mkdir(exist_ok=True)
        with open(DATA_DIR / "interests.json", 'w', encoding='utf-8') as f:
            json.dump(interests, f, indent=2)
    
    def calculate_interest_score(self, repo: dict, summary: dict = None) -> float:
        """
        Calculate interest score for a repo (0.0 to 1.0)
        Higher = more relevant to user's interests
        """
        score = 0.5  # Start neutral
        
        name = repo['name'].lower()
        desc = repo['description'].lower()
        lang = repo['language'].lower() if repo.get('language') else ''
        search_text = f"{name} {desc}"
        
        # Boost for include keywords
        include_matches = sum(1 for kw in self.interests.get('include_keywords', []) 
                             if kw.lower() in search_text)
        score += min(include_matches * 0.15, 0.4)  # Max +0.4
        
        # Penalty for exclude keywords
        exclude_matches = sum(1 for kw in self.interests.get('exclude_keywords', [])
                             if kw.lower() in search_text)
        score -= exclude_matches * 0.2
        
        # Boost for preferred languages
        if lang in [l.lower() for l in self.interests.get('preferred_languages', [])]:
            score += 0.1
        
        # Penalty for enterprise repos
        if summary and summary.get('is_enterprise') and self.interests.get('hide_enterprise', True):
            score -= 0.3
        
        # Boost based on stars (popular = interesting)
        try:
            stars = int(str(repo.get('total_stars', '0')).replace(',', ''))
            if stars > 1000:
                score += 0.1
            elif stars > 500:
                score += 0.05
        except:
            pass
        
        return max(0.0, min(1.0, score))  # Clamp between 0 and 1
    
    def filter_repos(self, repos: List[dict], summaries: dict = None, 
                    min_score: float = 0.3) -> List[dict]:
        """Filter and sort repos by interest score"""
        scored_repos = []
        
        for repo in repos:
            summary = summaries.get(repo['name'].replace('/', '_'), {}) if summaries else {}
            score = self.calculate_interest_score(repo, summary)
            
            if score >= min_score:
                repo_with_score = repo.copy()
                repo_with_score['interest_score'] = round(score, 2)
                repo_with_score['interest_level'] = (
                    'high' if score >= 0.7 else
                    'medium' if score >= 0.5 else
                    'low'
                )
                scored_repos.append(repo_with_score)
        
        # Sort by interest score (highest first)
        return sorted(scored_repos, key=lambda x: x['interest_score'], reverse=True)
    
    def update_interests(self, updates: dict) -> dict:
        """Update user interests"""
        self.interests.update(updates)
        self._save_interests(self.interests)
        return self.interests
    
    def get_interests(self) -> dict:
        """Get current interests"""
        return self.interests
    
    def add_to_not_interested(self, repo_name: str) -> None:
        """Mark a repo as not interested (learn from behavior)"""
        # Extract keywords from repo name to add to exclude list
        parts = repo_name.lower().replace('-', ' ').replace('_', ' ').split('/')
        if len(parts) > 1:
            project_name = parts[1].split()[0]  # First word of project name
            if project_name not in self.interests.get('exclude_keywords', []):
                if 'exclude_keywords' not in self.interests:
                    self.interests['exclude_keywords'] = []
                # Don't add common words
                common_words = {'the', 'a', 'an', 'and', 'or', 'for', 'to', 'of', 'in', 'on'}
                if project_name not in common_words and len(project_name) > 2:
                    self.interests['exclude_keywords'].append(project_name)
                    self._save_interests(self.interests)
