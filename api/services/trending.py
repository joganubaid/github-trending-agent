"""
Trending Repository Fetcher Service
Fetches trending repos from GitHub with full filter support
"""

import requests
from bs4 import BeautifulSoup
from datetime import datetime
from typing import List, Optional, Dict, Any
import json
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent.parent / "data"

# GitHub supported spoken languages (subset of most common)
SPOKEN_LANGUAGES = {
    'en': 'English',
    'zh': 'Chinese',
    'es': 'Spanish',
    'pt': 'Portuguese',
    'ja': 'Japanese',
    'ko': 'Korean',
    'de': 'German',
    'fr': 'French',
    'ru': 'Russian',
    'it': 'Italian',
    'ar': 'Arabic',
    'hi': 'Hindi'
}

# Popular programming languages on GitHub
PROGRAMMING_LANGUAGES = [
    'python', 'javascript', 'typescript', 'java', 'go', 'rust',
    'c++', 'c', 'c#', 'ruby', 'php', 'swift', 'kotlin', 'scala',
    'r', 'julia', 'dart', 'elixir', 'haskell', 'lua', 'perl',
    'shell', 'powershell', 'html', 'css', 'vue', 'svelte'
]

class TrendingService:
    def __init__(self):
        self.base_url = "https://github.com/trending"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
    
    def get_available_filters(self) -> Dict[str, Any]:
        """Return all available filter options"""
        return {
            'since': ['daily', 'weekly', 'monthly'],
            'languages': PROGRAMMING_LANGUAGES,
            'spoken_languages': SPOKEN_LANGUAGES,
            'sort_by': ['stars', 'forks', 'updated'],
            'topics': [
                'machine-learning', 'deep-learning', 'artificial-intelligence',
                'nlp', 'computer-vision', 'llm', 'chatgpt', 'langchain',
                'react', 'vue', 'nextjs', 'docker', 'kubernetes',
                'api', 'cli', 'devops', 'security', 'blockchain'
            ]
        }
    
    def fetch(
        self,
        language: Optional[str] = None,
        since: str = "daily",
        spoken_language: Optional[str] = None,
        min_stars: int = 0,
        sort_by: str = "stars",
        topic: Optional[str] = None
    ) -> List[dict]:
        """
        Fetch trending repositories from GitHub with filters
        
        Args:
            language: Programming language (python, javascript, etc.)
            since: Time period (daily, weekly, monthly)
            spoken_language: Spoken language code (en, zh, ja, etc.)
            min_stars: Minimum star count filter
            sort_by: Sort order (stars, forks, updated)
            topic: Filter by topic (machine-learning, docker, etc.)
        """
        # Build URL
        url = self.base_url
        if language:
            url += f"/{language.lower()}"
        
        # Add query parameters
        params = []
        params.append(f"since={since}")
        
        if spoken_language and spoken_language in SPOKEN_LANGUAGES:
            params.append(f"spoken_language_code={spoken_language}")
        
        if params:
            url += "?" + "&".join(params)
        
        try:
            response = requests.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            repos = self._parse_trending(response.content)
            
            # Apply additional filters
            repos = self._apply_filters(repos, min_stars, sort_by, topic)
            
            return repos
        except Exception as e:
            print(f"Error fetching trending: {e}")
            return []
    
    def _parse_trending(self, html_content: bytes) -> List[dict]:
        """Parse GitHub trending page HTML"""
        soup = BeautifulSoup(html_content, 'lxml')
        repos = []
        
        articles = soup.find_all('article', class_='Box-row')
        
        for article in articles:
            try:
                # Get repo name
                h2 = article.find('h2', class_='h3')
                if not h2:
                    continue
                repo_link = h2.find('a')
                if not repo_link:
                    continue
                repo_name = repo_link['href'].strip('/')
                
                # Get description
                desc_elem = article.find('p', class_='col-9')
                description = desc_elem.text.strip() if desc_elem else ""
                
                # Get language
                lang_elem = article.find('span', attrs={'itemprop': 'programmingLanguage'})
                language = lang_elem.text.strip() if lang_elem else "Unknown"
                
                # Get language color
                lang_color_elem = article.find('span', class_='repo-language-color')
                lang_color = "#8b949e"  # default gray
                if lang_color_elem and lang_color_elem.get('style'):
                    style = lang_color_elem.get('style', '')
                    if 'background-color:' in style:
                        lang_color = style.split('background-color:')[1].split(';')[0].strip()
                
                # Get stars today
                stars_elem = article.find('span', class_='d-inline-block float-sm-right')
                stars_today = stars_elem.text.strip() if stars_elem else "0 stars today"
                
                # Get total stars and forks
                star_links = article.find_all('a', class_='Link--muted')
                total_stars = "0"
                forks = "0"
                for link in star_links:
                    href = link.get('href', '')
                    if '/stargazers' in href:
                        total_stars = link.text.strip().replace(',', '')
                    elif '/forks' in href:
                        forks = link.text.strip().replace(',', '')
                
                # Get built by (contributors)
                built_by = []
                contributors = article.find_all('a', attrs={'data-hovercard-type': 'user'})
                for contrib in contributors[:3]:  # Max 3 contributors
                    img = contrib.find('img')
                    if img:
                        built_by.append({
                            'username': img.get('alt', '').replace('@', ''),
                            'avatar': img.get('src', '')
                        })
                
                repos.append({
                    'name': repo_name,
                    'url': f"https://github.com/{repo_name}",
                    'description': description,
                    'language': language,
                    'language_color': lang_color,
                    'stars_today': stars_today,
                    'total_stars': total_stars,
                    'forks': forks,
                    'built_by': built_by,
                    'fetched_at': datetime.now().isoformat()
                })
            except Exception as e:
                continue
        
        return repos
    
    def _apply_filters(
        self,
        repos: List[dict],
        min_stars: int = 0,
        sort_by: str = "stars",
        topic: Optional[str] = None
    ) -> List[dict]:
        """Apply additional filters and sorting"""
        filtered = repos
        
        # Filter by minimum stars
        if min_stars > 0:
            filtered = [
                r for r in filtered
                if self._parse_stars(r.get('total_stars', '0')) >= min_stars
            ]
        
        # Filter by topic (check in description)
        if topic:
            topic_lower = topic.lower().replace('-', ' ')
            filtered = [
                r for r in filtered
                if topic_lower in r.get('description', '').lower() or
                   topic_lower in r.get('name', '').lower()
            ]
        
        # Sort
        if sort_by == "stars":
            filtered.sort(
                key=lambda x: self._parse_stars(x.get('total_stars', '0')),
                reverse=True
            )
        elif sort_by == "forks":
            filtered.sort(
                key=lambda x: self._parse_stars(x.get('forks', '0')),
                reverse=True
            )
        
        return filtered
    
    def _parse_stars(self, stars_str: str) -> int:
        """Parse star count string to int"""
        try:
            stars = str(stars_str).replace(',', '').strip()
            if 'k' in stars.lower():
                return int(float(stars.lower().replace('k', '')) * 1000)
            return int(stars)
        except:
            return 0
    
    def save_trending(self, repos: List[dict], filters: dict = None) -> None:
        """Save trending repos to data file"""
        DATA_DIR.mkdir(exist_ok=True)
        with open(DATA_DIR / "trending.json", 'w', encoding='utf-8') as f:
            json.dump({
                'updated_at': datetime.now().isoformat(),
                'filters_used': filters or {},
                'count': len(repos),
                'repos': repos
            }, f, indent=2, ensure_ascii=False)
    
    def load_trending(self) -> dict:
        """Load trending repos from data file"""
        try:
            with open(DATA_DIR / "trending.json", 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            return {'updated_at': None, 'repos': [], 'count': 0}
