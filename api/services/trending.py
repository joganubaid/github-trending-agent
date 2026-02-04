"""
Trending Repository Fetcher Service
Fetches trending repos from GitHub with full filter support
"""

import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
import json
import time
import logging
import os
from pathlib import Path

from utils.validation import validate_github_url, validate_url

logger = logging.getLogger(__name__)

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
        self.api_base_url = "https://api.github.com"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        self.github_token = os.environ.get('GITHUB_TOKEN')
        self.max_retries = 3
        self.retry_delay = 2
        self.rate_limit_delay = 1
    
    def _get_api_headers(self):
        """Get headers for API requests"""
        headers = self.headers.copy()
        if self.github_token:
            headers['Authorization'] = f'token {self.github_token}'
        return headers
    
    def _retry_request(self, url, headers, timeout=30):
        """Make a request with retry logic and exponential backoff"""
        for attempt in range(self.max_retries):
            try:
                response = requests.get(url, headers=headers, timeout=timeout)
                response.raise_for_status()
                
                # Rate limiting
                if 'X-RateLimit-Remaining' in response.headers:
                    remaining = int(response.headers['X-RateLimit-Remaining'])
                    if remaining < 10:
                        logger.warning(f"API rate limit low: {remaining} requests remaining")
                        time.sleep(self.rate_limit_delay * 2)
                
                return response
            except requests.RequestException as e:
                logger.warning(f"Request attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retries - 1:
                    delay = self.retry_delay * (2 ** attempt)
                    logger.info(f"Retrying in {delay} seconds...")
                    time.sleep(delay)
                else:
                    raise
        return None
    
    def _fetch_api_fallback(self, language=None, since="daily", min_stars=100):
        """Fetch trending repositories using GitHub API as fallback"""
        logger.info("Using GitHub API fallback")
        
        # Determine date for "since" parameter
        now = datetime.now()
        if since == 'daily':
            since_date = (now - timedelta(days=1)).strftime('%Y-%m-%d')
        elif since == 'weekly':
            since_date = (now - timedelta(days=7)).strftime('%Y-%m-%d')
        else:  # monthly
            since_date = (now - timedelta(days=30)).strftime('%Y-%m-%d')
        
        # Build API query
        query_parts = [f'pushed:>{since_date}', f'stars:>{min_stars}']
        if language:
            query_parts.append(f'language:{language}')
        
        query = ' '.join(query_parts)
        url = f"{self.api_base_url}/search/repositories?q={query}&sort=stars&order=desc&per_page=30"
        
        try:
            response = self._retry_request(url, self._get_api_headers())
            data = response.json()
            
            repos = []
            for item in data.get('items', []):
                repo_url = item['html_url']
                
                # Validate URL
                if not validate_github_url(repo_url):
                    logger.warning(f"Invalid URL from API: {repo_url}")
                    continue
                
                repos.append({
                    'name': item['full_name'],
                    'url': repo_url,
                    'description': item.get('description', ''),
                    'language': item.get('language', 'Unknown'),
                    'language_color': '#8b949e',
                    'stars_today': 'N/A',
                    'total_stars': str(item.get('stargazers_count', 0)),
                    'forks': str(item.get('forks_count', 0)),
                    'built_by': [],
                    'fetched_at': datetime.now().isoformat()
                })
            
            # Rate limiting
            time.sleep(self.rate_limit_delay)
            
            return repos
        except Exception as e:
            logger.error(f"API fetch failed: {e}")
            return []
    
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
        
        # Validate URL
        if not validate_url(url):
            logger.error(f"Invalid URL: {url}")
            return self._fetch_api_fallback(language, since, min_stars)
        
        try:
            response = self._retry_request(url, self.headers)
            repos = self._parse_trending(response.content)
            
            # If no repos found, try API fallback
            if not repos:
                logger.warning("No repos found via scraping, trying API fallback")
                return self._fetch_api_fallback(language, since, min_stars)
            
            # Apply additional filters
            repos = self._apply_filters(repos, min_stars, sort_by, topic)
            
            # Rate limiting
            time.sleep(self.rate_limit_delay)
            
            return repos
        except Exception as e:
            logger.error(f"Error fetching trending: {e}")
            logger.info("Trying API fallback...")
            return self._fetch_api_fallback(language, since, min_stars)
    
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
                
                repo_url = f"https://github.com/{repo_name}"
                
                # Validate URL
                if not validate_github_url(repo_url):
                    logger.warning(f"Invalid repository URL: {repo_url}")
                    continue
                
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
                    'url': repo_url,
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
                logger.warning(f"Error parsing article: {e}")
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
