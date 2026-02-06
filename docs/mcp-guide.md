# MCP Server Guide

## Overview

The GitHub Trending Agent includes a Model Context Protocol (MCP) server that provides LLM tools for discovering, analyzing, and working with GitHub trending repositories.

## Features

- ✨ Model Context Protocol (MCP) integration
- 🧠 Local LLM analysis with Ollama (privacy-first)
- 🎨 Beautiful Vite + Tailwind dashboard
- 📊 Smart error handling and suggestions
- 🔒 Environment variable safety checks
- 📜 48-hour history filtering

## Architecture

The MCP server is located in the `/mcp/` directory and uses Python:

```
mcp/
├── server.py           # MCP server entry point
├── cleanup_tools.py    # Cleanup utilities
├── manifest.json       # MCP tool manifest
└── README.md          # MCP-specific documentation
```

The MCP server integrates with the `/api/services/` layer for core functionality.

## Prerequisites

### Required:
- **Python 3.7+** - For the MCP server
- **Git** - For cloning repos

### Optional but Recommended:
- **Ollama** - For local LLM analysis
  ```bash
  # Install Ollama
  # Windows: Download from ollama.ai
  # Then pull a model:
  ollama pull llama3
  ```

## Quick Start

### 1. Running the MCP Server

```bash
cd /path/to/github-trending-agent
python -m mcp.server
```

### 2. Configure Claude Desktop

Add to your Claude Desktop MCP config:

**Windows**: `%APPDATA%\Claude\claude_desktop_config.json`
**macOS/Linux**: `~/.config/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "github-trending": {
      "command": "python",
      "args": [
        "-m",
        "mcp.server"
      ],
      "cwd": "/path/to/github-trending-agent"
    }
  }
}
```

### 3. Restart Claude Desktop

The agent will now be available as MCP tools!

## Usage

### With Claude Desktop:

**Fetch Trending Repos:**
```
You: "Fetch today's trending AI repos"
Claude: [Uses fetch_trending tool]
```

**Analyze a Repo:**
```
You: "Analyze https://github.com/facebook/llama"
Claude: [Uses analyze_repo tool with Ollama]
Returns: New Dev Guide with setup instructions
```

**Deploy a Repo:**
```
You: "Deploy the llama repo"
Claude: [Uses deploy_repo tool]
Checks for env vars → Installs deps → Starts service
```

**View History:**
```
You: "Show me my deployment history"
Claude: [Uses get_history tool]
Returns: Recent deployments with success/failure
```

## MCP Tools

The server provides several tools:

### fetch_trending
Fetch trending repositories from GitHub.

Parameters:
```json
{
  "language": "python",
  "since": "daily",
  "keywords": ["llm", "ai", "gpt"],
  "checkHistory": true
}
```

### analyze_repo
Analyze a repository using local LLM.

Parameters:
```json
{
  "repoUrl": "https://github.com/owner/repo",
  "useLocalLLM": true
}
```

### deploy_repo
Deploy a repository locally.

Parameters:
```json
{
  "repoPath": "/path/to/repo",
  "method": "auto",
  "envVars": {
    "API_KEY": "your-key-here"
  }
}
```

## Local LLM Analysis

The MCP server can use Ollama for local, privacy-first repository analysis.

### Setup Ollama

1. Install Ollama from [ollama.ai](https://ollama.ai)
2. Pull a model: `ollama pull llama3`
3. Run `ollama serve` to start the Ollama server

### Analysis Features

The LLM analysis provides:
- **What it does** - Beginner-friendly explanation
- **Hardware requirements** - RAM, CPU, GPU
- **Risk level** - Low/Medium/High based on system access
- **Estimated setup time** - e.g., "5-10 minutes"
- **Required env vars** - API keys, tokens
- **Port used** - If it's a web service

**Privacy First**: All analysis happens locally on your machine!

## Troubleshooting

### "Ollama not available"
- Install Ollama from ollama.ai
- Run `ollama serve` in a terminal
- Pull a model: `ollama pull llama3`
- Agent falls back to rule-based analysis if Ollama isn't running

### "MCP server not responding"
- Ensure Python 3.7+ is installed
- Check that all dependencies are installed: `pip install -r requirements.txt`
- Verify the MCP server path in Claude Desktop config

### "Cannot find module"
- Ensure you're running from the repository root
- Use `python -m mcp.server` instead of `python mcp/server.py`

## Configuration

### Keywords

Edit keywords for filtering trending repos:
```python
keywords: ['llm', 'ai', 'gpt', 'transformer', 'rag', 'embedding']
```

### Ollama Model

Configure which model to use for analysis (in your integration code):
```python
model: 'llama3'  # or 'mistral', 'codellama'
```

## Example Workflow

**Morning routine with Claude:**

```
You: "Good morning! Fetch today's trending LLM projects"
Claude: [Fetches and filters by 48-hour history]

Found: 8 new repos (12 filtered by history)

You: "Analyze the first three"
Claude: [Analyzes each with Ollama]
Returns: New Dev Guides with setup info

You: "Deploy the most promising one"
Claude: [Checks env vars, installs deps, starts server]
Status: ✅ Success - Running on port 8080
```

## Safety & Disclaimers

1. **This tool clones and runs code from the internet**
   - Always review repos before deploying
   - Use dedicated workspace directory
   - Consider running in a VM for extra safety

2. **API Keys & Secrets**
   - Agent scans for required env vars
   - Always provide real keys manually
   - Never commit keys to git

3. **Resource Usage**
   - Some repos require significant CPU/RAM
   - LLM models need 4-8GB RAM

4. **Rate Limits**
   - GitHub trending: No official API rate limits (scraping)
   - Ollama: Runs locally, no limits

## Next Steps

1. ✅ Install prerequisites (Python, Git, Ollama)
2. ✅ Start the MCP server
3. ✅ Configure Claude Desktop
4. ✅ Ask Claude to fetch trending repos
5. ✅ Watch the magic happen!
