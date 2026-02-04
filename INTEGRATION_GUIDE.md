# 🔌 Integration Guide - Enhanced Features

## Step-by-Step Integration

### Phase 1: Add SafeRunner to Your Existing System

**1. The SafeRunner is already created at:**
```
C:\github-trending-agent\api\services\safe_runner.py
```

**2. Update your existing `runner.py` to use it:**

```python
# In api/services/runner.py
from .safe_runner import SafeRunner

class RunnerService:
    def __init__(self):
        self.workspace = Path("C:\\github-trending-workspace")
        self.runner = SafeRunner(str(self.workspace))  # ← Add this
        
    def run_project(self, repo_name: str, auto_install: bool = True):
        repo_path = self.workspace / repo_name.replace('/', '_')
        
        # Replace subprocess calls with SafeRunner
        result = await self.runner.safe_execute(
            ["npm", "install"],
            cwd=repo_path,
            timeout=600
        )
        
        # Now result includes:
        # - success: bool
        # - output: str
        # - error: str
        # - suggestion: str (beginner-friendly!)
        # - needs_env: list
        # - execution_time: float
        
        return result
```

### Phase 2: Integrate DeploymentEngine

**1. The DeploymentEngine is at:**
```
C:\github-trending-agent\api\services\deployment_engine.py
```

**2. Add dependency:**
```bash
cd C:\github-trending-agent\api
pip install docker pyyaml
```

**3. Update your API endpoint:**
```python
# In api/main.py
from services.deployment_engine import DeploymentEngine

deployment_engine = DeploymentEngine("C:\\github-trending-workspace")

@app.post("/api/deploy")
async def deploy_repo(repo_name: str, auto_install: bool = True):
    result = await deployment_engine.deploy(repo_name, auto_install)
    return result
```

### Phase 3: Update Your Web UI

**1. Modify `/web/js/app.js` to handle new response format:**

```javascript
// In your deploy function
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
    
    // Always show logs
    result.logs.forEach(log => addLog(log));
}

function displayErrors(errors) {
    const errorDiv = document.getElementById('errors');
    errorDiv.innerHTML = '';
    
    errors.forEach(error => {
        const errorCard = document.createElement('div');
        errorCard.className = 'bg-red-100 border-l-4 border-red-500 p-4 my-2';
        errorCard.innerHTML = `
            <p class="text-red-700 font-mono text-sm">${error}</p>
        `;
        errorDiv.appendChild(errorCard);
    });
}

function showPreviewLink(url, port) {
    const previewDiv = document.getElementById('preview');
    previewDiv.innerHTML = `
        <div class="bg-green-100 border-l-4 border-green-500 p-4">
            <h3 class="font-bold text-green-800">🚀 Live Preview</h3>
            <a href="${url}" target="_blank" 
               class="text-blue-600 underline hover:text-blue-800">
                ${url}
            </a>
            <p class="text-sm text-gray-600">Running on port ${port}</p>
        </div>
    `;
}
```

### Phase 4: Update MCP Server

**1. Modify `mcp/server.py` to use DeploymentEngine:**

```python
# In mcp/server.py
from services.deployment_engine import DeploymentEngine

deployment_engine = DeploymentEngine("C:\\github-trending-workspace")

# In _execute_tool method
elif name == "github_run":
    repo_name = args["repo_name"]
    auto_install = args.get("auto_install", True)
    
    # Use new deployment engine
    result = await deployment_engine.deploy(repo_name, auto_install)
    
    # Format for Claude
    if result["status"] == "running":
        return {
            "success": True,
            "message": f"✅ {repo_name} is now running!",
            "url": result["url"],
            "port": result["port"],
            "method": result["method"],
            "logs": result["logs"]
        }
    elif result["status"] == "needs_env":
        return {
            "success": False,
            "message": "Environment variables required before running",
            "env_vars": result["env_vars_needed"],
            "suggestion": "Create a .env file with these variables"
        }
    else:
        return {
            "success": False,
            "message": "Deployment failed",
            "errors": result["errors"],
            "logs": result["logs"]
        }
```

### Phase 5: Testing

**Test each scenario:**

```bash
# Test 1: Docker deployment
# Clone a repo with Dockerfile
curl -X POST http://localhost:8000/api/deploy \
  -H "Content-Type: application/json" \
  -d '{"repo_name": "vercel/next.js", "auto_install": true}'

# Test 2: Node.js deployment
curl -X POST http://localhost:8000/api/deploy \
  -H "Content-Type: application/json" \
  -d '{"repo_name": "facebook/react", "auto_install": true}'

# Test 3: Python deployment
curl -X POST http://localhost:8000/api/deploy \
  -H "Content-Type: application/json" \
  -d '{"repo_name": "tiangolo/fastapi", "auto_install": true}'

# Test 4: Missing dependency (Node not installed)
# Uninstall Node temporarily and test npm project
# Should return error with install command
```

## 🎯 Claude Desktop Integration Examples

Once integrated, you can interact like this:

### Example 1: Simple Deploy
```
User: "Find trending Python AI repos and deploy the top one"

Claude: [Uses github_trending with language=python, topic=ai]
Claude: [Calls github_clone on top result]
Claude: [Calls github_run with auto_install=true]
Claude: "I found 'openai/gpt-4' and deployed it! 
        It's now running on http://localhost:8000
        Setup took 42 seconds using Docker."
```

### Example 2: Error Handling
```
User: "Deploy facebook/react"

Claude: [Calls github_clone]
Claude: [Calls github_run]
Claude: "I tried to deploy React but ran into an issue:
        
        ❌ npm install failed: npm command not found
        💡 Node.js is not installed or not in PATH
        
        Solution: Install Node.js with:
        winget install OpenJS.NodeJS
        
        Shall I try again once you've installed it?"
```

### Example 3: Environment Variables
```
User: "Run the OpenAI chatbot repo"

Claude: [Calls github_clone]
Claude: [Calls github_run]
Claude: "This project needs environment variables:
        
        📋 Required (from .env.example):
        - OPENAI_API_KEY
        - DATABASE_URL
        
        Please create a .env file in the project directory with
        these values, then I can start it for you!"
```

## 🔄 Migration Path

**If you already have code, here's how to migrate:**

### Before (Old runner.py):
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

## 📊 Expected Results

After integration, your agent will:

1. ✅ **Auto-detect project type** (Docker, Node, Python, Go, Rust)
2. ✅ **Try Docker first** if Dockerfile exists
3. ✅ **Fallback to local** if Docker unavailable
4. ✅ **Check for .env** before running
5. ✅ **Provide install commands** for missing tools
6. ✅ **Return structured JSON** perfect for UI
7. ✅ **Track execution time** for each step
8. ✅ **Log every action** for debugging

## 🎁 Bonus: Add to Your start.bat

```batch
@echo off
echo ========================================
echo GitHub Trending Agent v3.0
echo ========================================
echo.

echo [1/4] Checking dependencies...
python -c "from services.safe_runner import SafeRunner; print('✅ SafeRunner loaded')"
python -c "from services.deployment_engine import DeploymentEngine; print('✅ DeploymentEngine loaded')"

echo.
echo [2/4] Starting FastAPI server...
start /B python api/main.py

echo.
echo [3/4] Waiting for server...
timeout /t 5

echo.
echo [4/4] Opening dashboard...
start http://localhost:8000

echo.
echo ========================================
echo ✅ Agent is running!
echo 📊 Dashboard: http://localhost:8000
echo 🤖 Agent UI: http://localhost:8000/agent
echo 📖 API Docs: http://localhost:8000/docs
echo ========================================
pause
```

## 🚀 You're All Set!

Your GitHub Trending Agent now has:
- ✅ Intelligent deployment (Docker → Local fallback)
- ✅ Beginner-friendly error messages
- ✅ Environment variable safety
- ✅ Multi-language support
- ✅ Structured logging
- ✅ Claude Desktop integration
- ✅ Rich UI feedback

**Next: Start deploying trending repos automatically!**
