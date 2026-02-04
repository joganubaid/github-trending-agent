#!/usr/bin/env python3
"""
GitHub Trending Repository Fetcher
Scrapes GitHub trending page and filters for specific topics
"""

import requests
from bs4 import BeautifulSoup
import json
from datetime import datetime
import os
import time
import logging
from typing import List, Optional

from utils.validation import validate_github_url, validate_url

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

class TrendingFetcher:
    def __init__(self, language=None, since='daily'):
        self.base_url = "https://github.com/trending"
        self.api_base_url = "https://api.github.com"
        self.language = language
        self.since = since  # daily, weekly, monthly
        self.github_token = os.environ.get('GITHUB_TOKEN')
        self.max_retries = 3
        self.retry_delay = 2  # seconds
        self.rate_limit_delay = 1  # seconds between requests
        
    def _get_headers(self, api=False):
        """Get headers for requests"""
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        if api and self.github_token:
            headers['Authorization'] = f'token {self.github_token}'
        return headers
    
    def _retry_request(self, url, headers, timeout=30):
        """Make a request with retry logic and exponential backoff"""
        for attempt in range(self.max_retries):
            try:
                response = requests.get(url, headers=headers, timeout=timeout)
                response.raise_for_status()
                
                # Rate limiting - respect GitHub's rate limit
                if 'X-RateLimit-Remaining' in response.headers:
                    remaining = int(response.headers['X-RateLimit-Remaining'])
                    if remaining < 10:
                        logger.warning(f"API rate limit low: {remaining} requests remaining")
                        time.sleep(self.rate_limit_delay * 2)
                
                return response
            except requests.RequestException as e:
                logger.warning(f"Request attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retries - 1:
                    # Exponential backoff
                    delay = self.retry_delay * (2 ** attempt)
                    logger.info(f"Retrying in {delay} seconds...")
                    time.sleep(delay)
                else:
                    raise
        return None
    
    def fetch_trending_api(self, keywords=None):
        """Fetch trending repositories using GitHub API as fallback"""
        logger.info("Using GitHub API fallback")
        
        # Determine date for "since" parameter
        from datetime import timedelta
        now = datetime.now()
        if self.since == 'daily':
            since_date = (now - timedelta(days=1)).strftime('%Y-%m-%d')
        elif self.since == 'weekly':
            since_date = (now - timedelta(days=7)).strftime('%Y-%m-%d')
        else:  # monthly
            since_date = (now - timedelta(days=30)).strftime('%Y-%m-%d')
        
        # Build API query
        query_parts = [f'pushed:>{since_date}', 'stars:>100']
        if self.language:
            query_parts.append(f'language:{self.language}')
        if keywords:
            for keyword in keywords[:3]:  # Limit to 3 keywords for API
                query_parts.append(keyword)
        
        query = ' '.join(query_parts)
        url = f"{self.api_base_url}/search/repositories?q={query}&sort=stars&order=desc&per_page=30"
        
        try:
            response = self._retry_request(url, self._get_headers(api=True))
            data = response.json()
            
            repos = []
            for item in data.get('items', []):
                repo_data = {
                    'name': item['full_name'],
                    'url': item['html_url'],
                    'description': item.get('description', ''),
                    'language': item.get('language', 'Unknown'),
                    'stars_today': 'N/A',  # API doesn't provide this
                    'fetched_at': datetime.now().isoformat()
                }
                
                # Validate URL
                if validate_github_url(repo_data['url']):
                    repos.append(repo_data)
                else:
                    logger.warning(f"Invalid URL from API: {repo_data['url']}")
            
            # Rate limiting
            time.sleep(self.rate_limit_delay)
            
            return repos
        except Exception as e:
            logger.error(f"API fetch failed: {e}")
            return []
        
    def fetch_trending(self, keywords=None):
        """Fetch trending repositories"""
        url = self.base_url
        if self.language:
            url += f"/{self.language}"
        url += f"?since={self.since}"
        
        # Validate URL
        if not validate_url(url):
            logger.error(f"Invalid URL: {url}")
            return []
        
        logger.info(f"Fetching trending repos from: {url}")
        
        try:
            response = self._retry_request(url, self._get_headers())
            soup = BeautifulSoup(response.content, 'html.parser')
            
            repos = []
            articles = soup.find_all('article', class_='Box-row')
            
            # If no articles found, try API fallback
            if not articles:
                logger.warning("No repos found via scraping, trying API fallback")
                return self.fetch_trending_api(keywords)
            
            for article in articles:
                # Get repository name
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
                
                # Get stars today
                stars_elem = article.find('span', class_='d-inline-block float-sm-right')
                stars_today = stars_elem.text.strip() if stars_elem else "0"
                
                repo_url = f"https://github.com/{repo_name}"
                
                # Validate URL
                if not validate_github_url(repo_url):
                    logger.warning(f"Invalid repository URL: {repo_url}")
                    continue
                
                repo_data = {
                    'name': repo_name,
                    'url': repo_url,
                    'description': description,
                    'language': language,
                    'stars_today': stars_today,
                    'fetched_at': datetime.now().isoformat()
                }
                
                # Filter by keywords if provided
                if keywords:
                    text_to_search = f"{repo_name} {description}".lower()
                    if any(keyword.lower() in text_to_search for keyword in keywords):
                        repos.append(repo_data)
                else:
                    repos.append(repo_data)
            
            # Rate limiting - add delay between requests
            time.sleep(self.rate_limit_delay)
            
            return repos
            
        except requests.RequestException as e:
            logger.error(f"Failed to fetch trending repos via scraping: {e}")
            logger.info("Trying API fallback...")
            return self.fetch_trending_api(keywords)
        except Exception as e:
            logger.error(f"Unexpected error during fetch: {e}")
            return []
    
    def save_to_file(self, repos, filename='trending_repos.json'):
        """Save repos to JSON file"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(repos, f, indent=2, ensure_ascii=False)
        logger.info(f"Saved {len(repos)} repos to {filename}")

if __name__ == "__main__":
    # Example usage
    fetcher = TrendingFetcher(since='daily')
    
    # Keywords to filter (LLM, AI, ML related)
    keywords = ['llm', 'ai', 'gpt', 'language model', 'transformer', 
                'machine learning', 'ml', 'neural', 'chatbot', 'agent']
    
    repos = fetcher.fetch_trending(keywords=keywords)
    
    logger.info(f"\nFound {len(repos)} trending repos matching keywords:")
    for repo in repos:
        logger.info(f"\n  {repo['name']}")
        logger.info(f"  Language: {repo['language']}")
        logger.info(f"  Description: {repo['description'][:100]}...")
    
    fetcher.save_to_file(repos)
