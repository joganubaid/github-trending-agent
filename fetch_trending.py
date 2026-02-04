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

class TrendingFetcher:
    def __init__(self, language=None, since='daily'):
        self.base_url = "https://github.com/trending"
        self.language = language
        self.since = since  # daily, weekly, monthly
        
    def fetch_trending(self, keywords=None):
        """Fetch trending repositories"""
        url = self.base_url
        if self.language:
            url += f"/{self.language}"
        url += f"?since={self.since}"
        
        print(f"Fetching trending repos from: {url}")
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        response = requests.get(url, headers=headers)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        repos = []
        articles = soup.find_all('article', class_='Box-row')
        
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
            
            repo_data = {
                'name': repo_name,
                'url': f"https://github.com/{repo_name}",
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
        
        return repos
    
    def save_to_file(self, repos, filename='trending_repos.json'):
        """Save repos to JSON file"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(repos, f, indent=2, ensure_ascii=False)
        print(f"Saved {len(repos)} repos to {filename}")

if __name__ == "__main__":
    # Example usage
    fetcher = TrendingFetcher(since='daily')
    
    # Keywords to filter (LLM, AI, ML related)
    keywords = ['llm', 'ai', 'gpt', 'language model', 'transformer', 
                'machine learning', 'ml', 'neural', 'chatbot', 'agent']
    
    repos = fetcher.fetch_trending(keywords=keywords)
    
    print(f"\nFound {len(repos)} trending repos matching keywords:")
    for repo in repos:
        print(f"\n  {repo['name']}")
        print(f"  Language: {repo['language']}")
        print(f"  Description: {repo['description'][:100]}...")
    
    fetcher.save_to_file(repos)
