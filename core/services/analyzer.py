"""
Repository Analyzer Service
Generates AI-powered summaries using Ollama (with rule-based fallback)
"""

import httpx
import json
from pathlib import Path
from typing import Optional
import re

DATA_DIR = Path(__file__).parent.parent.parent / "data"

class AnalyzerService:
    def __init__(self, ollama_url: str = "http://localhost:11434", model: str = "llama3"):
        self.ollama_url = ollama_url
        self.model = model
        self.ollama_available = None
    
    async def check_ollama(self) -> bool:
        """Check if Ollama is running"""
        if self.ollama_available is not None:
            return self.ollama_available
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.ollama_url}/api/tags", timeout=5.0)
                self.ollama_available = response.status_code == 200
        except:
            self.ollama_available = False
        return self.ollama_available
    
    async def generate_summary(self, repo: dict) -> dict:
        """Generate a summary for a repository"""
        # Check if we already have a summary
        existing = self._load_summary(repo['name'])
        if existing:
            return existing
        
        # Try Ollama first, fallback to rules
        if await self.check_ollama():
            summary = await self._generate_with_ollama(repo)
        else:
            summary = self._generate_with_rules(repo)
        
        # Save and return
        self._save_summary(repo['name'], summary)
        return summary
    
    async def _generate_with_ollama(self, repo: dict) -> dict:
        """Generate summary using Ollama LLM"""
        prompt = f"""Analyze this GitHub repository and provide a brief summary for a developer.

Repository: {repo['name']}
Description: {repo['description']}
Language: {repo['language']}
Stars: {repo['total_stars']}

Respond in JSON format:
{{
  "summary": "2-3 sentence beginner-friendly explanation of what this project does",
  "category": "one of: ai-tool, framework, library, cli-tool, web-app, learning-resource, other",
  "interest_tags": ["list", "of", "relevant", "tags"],
  "is_enterprise": true/false (true if this is an enterprise product update like Supabase, Vercel, etc),
  "complexity": "beginner/intermediate/advanced",
  "use_case": "brief description of when you would use this"
}}

Only respond with valid JSON, no other text."""

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.ollama_url}/api/generate",
                    json={"model": self.model, "prompt": prompt, "stream": False},
                    timeout=60.0
                )
                data = response.json()
                result = json.loads(data.get('response', '{}'))
                result['source'] = 'ollama'
                return result
        except Exception as e:
            print(f"Ollama error: {e}")
            return self._generate_with_rules(repo)
    
    def _generate_with_rules(self, repo: dict) -> dict:
        """Generate summary using rule-based logic (fallback)"""
        name = repo['name'].lower()
        desc = repo['description'].lower()
        
        # Detect category
        category = "other"
        if any(kw in desc for kw in ['cli', 'command line', 'terminal']):
            category = "cli-tool"
        elif any(kw in desc for kw in ['framework', 'sdk']):
            category = "framework"
        elif any(kw in desc for kw in ['library', 'package', 'module']):
            category = "library"
        elif any(kw in desc for kw in ['ai', 'llm', 'gpt', 'model', 'agent']):
            category = "ai-tool"
        elif any(kw in desc for kw in ['web', 'app', 'dashboard']):
            category = "web-app"
        
        # Detect enterprise repos (usually not interesting for learning)
        enterprise_keywords = ['supabase', 'vercel', 'netlify', 'firebase', 'aws', 
                               'azure', 'google cloud', 'enterprise', 'pricing']
        is_enterprise = any(kw in name or kw in desc for kw in enterprise_keywords)
        
        # Generate interest tags
        tags = []
        tag_keywords = {
            'ai': ['ai', 'artificial intelligence', 'machine learning', 'ml'],
            'llm': ['llm', 'language model', 'gpt', 'claude', 'gemini'],
            'agent': ['agent', 'autonomous', 'agentic'],
            'rag': ['rag', 'retrieval', 'embedding', 'vector'],
            'python': ['python', 'pip', 'pytorch', 'tensorflow'],
            'typescript': ['typescript', 'ts', 'node', 'npm'],
            'rust': ['rust', 'cargo'],
            'docker': ['docker', 'container', 'kubernetes'],
            'api': ['api', 'rest', 'graphql'],
            'cli': ['cli', 'terminal', 'command']
        }
        
        for tag, keywords in tag_keywords.items():
            if any(kw in name or kw in desc for kw in keywords):
                tags.append(tag)
        
        # Determine complexity
        complexity = "intermediate"
        if 'beginner' in desc or 'simple' in desc or 'easy' in desc:
            complexity = "beginner"
        elif 'advanced' in desc or 'enterprise' in desc:
            complexity = "advanced"
        
        return {
            'summary': repo['description'][:200] if repo['description'] else f"A {repo['language']} project on GitHub.",
            'category': category,
            'interest_tags': tags,
            'is_enterprise': is_enterprise,
            'complexity': complexity,
            'use_case': f"Use this for {category.replace('-', ' ')} development.",
            'source': 'rules'
        }
    
    def _load_summary(self, repo_name: str) -> Optional[dict]:
        """Load existing summary from cache"""
        try:
            with open(DATA_DIR / "summaries.json", 'r', encoding='utf-8') as f:
                summaries = json.load(f)
                return summaries.get(repo_name.replace('/', '_'))
        except:
            return None
    
    def _save_summary(self, repo_name: str, summary: dict) -> None:
        """Save summary to cache"""
        DATA_DIR.mkdir(exist_ok=True)
        summaries = {}
        try:
            with open(DATA_DIR / "summaries.json", 'r', encoding='utf-8') as f:
                summaries = json.load(f)
        except:
            pass
        
        summaries[repo_name.replace('/', '_')] = summary
        
        with open(DATA_DIR / "summaries.json", 'w', encoding='utf-8') as f:
            json.dump(summaries, f, indent=2, ensure_ascii=False)
