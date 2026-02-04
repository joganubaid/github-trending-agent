# 🔌 MCP Server for Claude Desktop

## Claude Desktop Configuration

Add this to your Claude Desktop configuration file:

**Windows**: `%APPDATA%\Claude\claude_desktop_config.json`
**macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "github-trending": {
      "command": "python",
      "args": ["C:\\github-trending-agent\\mcp\\server.py"]
    }
  }
}
```

## Available Tools

### 1. github_trending
Fetch trending repos with filters.

**Arguments:**
- `language` (optional): python, javascript, rust, go, etc.
- `since` (optional): daily, weekly, monthly
- `min_stars` (optional): minimum star count
- `limit` (optional): max repos to return
- `topic` (optional): machine-learning, llm, docker, etc.

**Example:**
```
Get trending Python repos with at least 500 stars
```

---

### 2. github_analyze
Analyze a repository with AI.

**Arguments:**
- `repo_name` (required): owner/repo format
- `description` (optional): description for context

**Example:**
```
Analyze the langchain-ai/langchain repository
```

---

### 3. github_clone
Clone a repository to local workspace.

**Arguments:**
- `repo_name` (required): owner/repo format

**Example:**
```
Clone microsoft/autogen
```

---

### 4. github_interests
Manage your interest preferences.

**Arguments:**
- `action`: get, add_keyword, remove_keyword
- `keyword` (for add/remove): the keyword

**Examples:**
```
Show my current interests
Add "mcp" to my interest keywords
Remove "enterprise" from my exclude keywords
```

---

### 5. github_history
View clone history.

**Example:**
```
Show me what repos I've cloned
```

---

## Usage in Claude

After configuring, restart Claude Desktop and try:

> "What's trending on GitHub today?"

> "Find me trending AI repos with more than 1000 stars"

> "Analyze the anthropics/anthropic-cookbook repository"

> "Clone the top trending Python repo"
