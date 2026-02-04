---
description: Find and display trending GitHub repositories with AI summaries, using CLI skills
---

# 🔥 Trending GitHub Repos Workflow

This workflow helps you discover trending repositories on GitHub with intelligent filtering and AI-powered summaries.

## Available Skills

The following CLI skills are available in `C:\github-trending-agent\skills\`:

1. **fetch_trending.py** - Fetch trending repos with filters
2. **analyze_repo.py** - Get AI analysis of a specific repo
3. **clone_repo.py** - Clone a repo on-demand
4. **run_repo.py** - Run a cloned repo and get preview URL

---

## Quick Commands

### 1. Fetch Trending Repos

```bash
# Basic fetch (top 10 daily trending)
// turbo
python C:\github-trending-agent\skills\fetch_trending.py --format summary --with-scores

# With filters
// turbo
python C:\github-trending-agent\skills\fetch_trending.py --language python --min-stars 100 --format summary --with-scores

# Full options:
python C:\github-trending-agent\skills\fetch_trending.py \
  --language python \
  --since daily \
  --min-stars 100 \
  --sort stars \
  --limit 5 \
  --format markdown \
  --with-scores \
  --refresh
```

### 2. Analyze a Repository

```bash
// turbo
python C:\github-trending-agent\skills\analyze_repo.py owner/repo --format markdown

# Examples:
python C:\github-trending-agent\skills\analyze_repo.py langchain-ai/langchain --format markdown
python C:\github-trending-agent\skills\analyze_repo.py microsoft/autogen --format json
```

### 3. Clone a Repository

```bash
python C:\github-trending-agent\skills\clone_repo.py owner/repo --format summary

# Example:
python C:\github-trending-agent\skills\clone_repo.py langchain-ai/langchain
```

### 4. Run a Repository (Get Preview URL)

```bash
// turbo
python C:\github-trending-agent\skills\run_repo.py owner/repo

# Stop a running project
python C:\github-trending-agent\skills\run_repo.py owner/repo --stop

# List all running projects
python C:\github-trending-agent\skills\run_repo.py --list
```

---

## Full Workflow Steps

### Step 1: Start the Server (if not running)

Check if server is running:
```bash
// turbo
curl -s http://localhost:8000/api/health
```

If not running, start it:
```bash
cd C:\github-trending-agent\api && python main.py
```

### Step 2: Fetch Trending Repos

// turbo
```bash
python C:\github-trending-agent\skills\fetch_trending.py --format summary --with-scores --refresh
```

### Step 3: Analyze Top Repos

For each interesting repo from Step 2:
// turbo
```bash
python C:\github-trending-agent\skills\analyze_repo.py REPO_NAME --format markdown
```

### Step 4: Clone Selected Repos

When user confirms they want to clone:
```bash
python C:\github-trending-agent\skills\clone_repo.py REPO_NAME
```

---

## API Endpoints (Alternative)

If you prefer using the API directly:

```bash
# Get trending with filters
curl "http://localhost:8000/api/trending?language=python&min_stars=100&refresh=true"

# Analyze a repo
curl -X POST http://localhost:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"repo_name": "owner/repo"}'

# Clone a repo
curl -X POST http://localhost:8000/api/clone \
  -H "Content-Type: application/json" \
  -d '{"repo_name": "owner/repo", "repo_url": "https://github.com/owner/repo"}'
```

---

## Web UIs

- **Developer UI**: http://localhost:8000
- **Agent UI** (for Ollama): http://localhost:8000/agent
- **API Docs**: http://localhost:8000/docs

---

## Filter Options

| Filter | Values | Example |
|--------|--------|---------|
| --language | python, javascript, rust, go, etc. | --language python |
| --since | daily, weekly, monthly | --since weekly |
| --min-stars | any number | --min-stars 500 |
| --sort | stars, forks, updated | --sort stars |
| --topic | machine-learning, docker, etc. | --topic llm |
| --format | json, markdown, summary | --format markdown |
| --limit | 1-25 | --limit 5 |
