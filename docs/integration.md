# Integration Guide

## Overview

This guide shows how to integrate the GitHub Trending Agent into your existing systems and workflows.

## Integration Options

### 1. CLI Integration

Use the agent's CLI for simple integrations:

```bash
# JSON output for programmatic use
python agent.py --format json --limit 5 > trending.json

# Pretty output for humans
python agent.py --format pretty --language python
```

### 2. Python API Integration

Use the service layer directly in your Python code:

```python
from pathlib import Path
from core.models.config import AppConfig
from core.services.processor_service import ProcessorService

# Load config
config = AppConfig.load_from_file(Path('config.json'))

# Get workspace
workspace = config.agent_settings.get_workspace_path()

# Process repos
processor = ProcessorService(
    workspace=workspace,
    timeout=config.agent_settings.timeout_seconds
)

response = processor.process_trending(
    language=config.trending_settings.language,
    since=config.trending_settings.since,
    limit=config.agent_settings.max_repos_per_run,
    keywords=config.trending_settings.keywords
)

# Handle response
if response.success:
    print(f"Duration: {response.metadata.duration_ms}ms")
    print(f"Processed: {response.data['summary']['processed']}")
else:
    print(f"Error: {response.error_code.value}")
    print(f"Message: {response.error_message}")
```

### 3. FastAPI Integration

Integrate with the included FastAPI server:

```python
from fastapi import FastAPI
from api.services.deployment_engine import DeploymentEngine

app = FastAPI()
deployment_engine = DeploymentEngine("/path/to/workspace")

@app.post("/api/deploy")
async def deploy_repo(repo_name: str, auto_install: bool = True):
    result = await deployment_engine.deploy(repo_name, auto_install)
    return result
```

### 4. MCP Server Integration

Use the MCP server with Claude Desktop or other LLM tools. See [MCP Guide](./mcp-guide.md) for details.

## Service Layer Integration

### Using SafeRunner

The SafeRunner provides safe command execution with error handling:

```python
from api.services.safe_runner import SafeRunner

runner = SafeRunner("/path/to/workspace")

# Execute with safety checks
result = await runner.safe_execute(
    ["npm", "install"],
    cwd=repo_path,
    timeout=600
)

# Result includes:
# - success: bool
# - output: str
# - error: str
# - suggestion: str (beginner-friendly!)
# - needs_env: list
# - execution_time: float
```

### Using DeploymentEngine

The DeploymentEngine handles automatic deployment:

```python
from api.services.deployment_engine import DeploymentEngine

engine = DeploymentEngine("/path/to/workspace")

# Auto-detect and deploy
result = await engine.deploy(repo_name, auto_install=True)

# Handles:
# - Docker projects (docker-compose, Dockerfile)
# - Node.js projects (package.json)
# - Python projects (requirements.txt)
# - Environment variable checks
# - Dependency installation
```

## Web UI Integration

### Update Your Frontend

Modify your frontend to handle the structured response format:

```javascript
async function deployRepo(repoName) {
    const response = await fetch('/api/deploy', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            repo_name: repoName,
            auto_install: true
        })
    });
    
    const result = await response.json();
    
    // Handle different statuses
    if (result.status === 'running') {
        showSuccess(`✅ ${repoName} is running!`);
        showPreviewLink(result.url, result.port);
        displayLogs(result.logs);
    }
    else if (result.status === 'needs_env') {
        showWarning('Environment variables required:');
        showEnvVars(result.env_vars_needed);
    }
    else if (result.status === 'error') {
        showError('Deployment failed:');
        displayErrors(result.errors);
    }
}
```

## Dashboard Integration

The included Vite + Tailwind dashboard can be customized:

```bash
cd dashboard
npm install
npm run dev  # Development server
npm run build  # Production build
```

### Dashboard Features:
- 📊 **Stats Cards** - Total, Success, Failed, Success Rate
- 🔍 **Search & Filter** - By status and repo name
- 📜 **Timeline View** - All deployments with logs
- 💡 **Error Suggestions** - Helpful hints for failed deployments
- 🔄 **Auto-refresh** - Every 30 seconds

## Testing Integration

Run tests to verify integration:

```bash
# All tests
python -m unittest discover tests

# Specific test file
python -m unittest tests.test_core_models

# Verbose output
python -m unittest tests.test_core_models -v
```

## Migration Path

### Before (Old Code):
```python
def run_project(self, repo_name):
    # Direct subprocess call - no error handling
    subprocess.run(["npm", "install"], cwd=repo_path)
    subprocess.run(["npm", "start"], cwd=repo_path)
```

### After (With SafeRunner):
```python
async def run_project(self, repo_name):
    # Smart execution with error handling
    install_result = await self.runner.safe_execute(
        ["npm", "install"],
        cwd=repo_path,
        timeout=600
    )
    
    if not install_result["success"]:
        return {
            "error": install_result["error"],
            "suggestion": install_result["suggestion"]
        }
```

### After (With DeploymentEngine - Even Better):
```python
async def run_project(self, repo_name):
    # Fully automated with Docker fallback
    return await self.deployment_engine.deploy(
        repo_name, 
        auto_install=True
    )
```

## Expected Results

After integration, your system will:

1. ✅ **Auto-detect project type** (Docker, Node, Python, Go, Rust)
2. ✅ **Try Docker first** if Dockerfile exists
3. ✅ **Fallback to local** if Docker unavailable
4. ✅ **Check for .env** before running
5. ✅ **Provide install commands** for missing tools
6. ✅ **Return structured JSON** perfect for UI
7. ✅ **Track execution time** for each step
8. ✅ **Log every action** for debugging

## Common Integration Patterns

### Pattern 1: Daily Trending Report

```python
from core.services.processor_service import ProcessorService

# Run daily at 9 AM
processor = ProcessorService(workspace, timeout=600)
response = processor.process_trending(
    language=None,  # All languages
    since='daily',
    limit=10,
    keywords=['ai', 'ml', 'llm']
)

# Send email/notification with results
send_notification(response.data)
```

### Pattern 2: CI/CD Pipeline Integration

```yaml
# .github/workflows/trending-check.yml
name: Check Trending

on:
  schedule:
    - cron: '0 9 * * *'  # Daily at 9 AM

jobs:
  check-trending:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Run agent
        run: |
          python agent.py --format json --limit 5 > trending.json
      - name: Process results
        run: |
          python scripts/process_trending.py trending.json
```

### Pattern 3: Slack Bot Integration

```python
from slack_sdk import WebClient

# Fetch trending repos
response = processor.process_trending(language='python', limit=5)

if response.success:
    # Format for Slack
    message = format_slack_message(response.data)
    
    # Post to Slack
    client = WebClient(token=os.environ['SLACK_TOKEN'])
    client.chat_postMessage(channel='#trending', text=message)
```

## Troubleshooting

### Import Errors
- Ensure all dependencies are installed: `pip install -r requirements.txt`
- Verify Python path includes the repository root

### Service Unavailable
- Check that the FastAPI server is running: `python -m api.main`
- Verify port 8000 is not in use

### MCP Connection Issues
- Restart Claude Desktop after config changes
- Check MCP server logs for errors
- Verify paths in Claude Desktop config

## Best Practices

1. **Use Structured Responses**: Always check `response.success` before accessing `response.data`
2. **Handle Errors Gracefully**: Display `response.error_message` to users
3. **Set Timeouts**: Use appropriate timeouts for long-running operations
4. **Log Everything**: Enable logging for debugging: `logger.setLevel(logging.DEBUG)`
5. **Test Thoroughly**: Write tests for your integration code

## Next Steps

- Read the [Architecture Guide](./architecture.md) for technical details
- Check the [MCP Guide](./mcp-guide.md) for LLM integration
- Review the example code in `/tests/` for usage patterns
