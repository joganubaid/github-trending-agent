@echo off
REM GitHub Trending Agent - Complete Setup Script
echo ============================================
echo GitHub Trending Agent - MCP Edition Setup
echo ============================================
echo.

REM Check Node.js
echo [1/6] Checking Node.js...
node --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Node.js not found! Please install from nodejs.org
    pause
    exit /b 1
)
echo ✅ Node.js found

REM Check Python
echo.
echo [2/6] Checking Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo ⚠️  Python not found (optional for Python projects)
) else (
    echo ✅ Python found
)

REM Check Docker
echo.
echo [3/6] Checking Docker...
docker --version >nul 2>&1
if errorlevel 1 (
    echo ⚠️  Docker not found (optional for Docker projects)
) else (
    echo ✅ Docker found
)

REM Install MCP Server
echo.
echo [4/6] Installing MCP Server dependencies...
cd mcp-server
call npm install
if errorlevel 1 (
    echo ❌ Failed to install MCP server dependencies
    pause
    exit /b 1
)
echo ✅ MCP Server dependencies installed

REM Build MCP Server
echo.
echo [5/6] Building MCP Server...
call npm run build
if errorlevel 1 (
    echo ❌ Failed to build MCP server
    pause
    exit /b 1
)
echo ✅ MCP Server built successfully

REM Install Dashboard
echo.
echo [6/6] Installing Dashboard dependencies...
cd ..\dashboard
call npm install
if errorlevel 1 (
    echo ❌ Failed to install dashboard dependencies
    pause
    exit /b 1
)
echo ✅ Dashboard dependencies installed

REM Create workspace
echo.
echo Creating workspace directory...
mkdir C:\github-trending-workspace 2>nul
echo ✅ Workspace created

REM Success!
cd ..
echo.
echo ============================================
echo ✅ Setup Complete!
echo ============================================
echo.
echo Next steps:
echo.
echo 1. Configure Claude Desktop MCP:
echo    Edit: %%APPDATA%%\Claude\claude_desktop_config.json
echo    Add the github-trending MCP server configuration
echo    (See MCP_README.md for details)
echo.
echo 2. Restart Claude Desktop
echo.
echo 3. Start the dashboard:
echo    cd dashboard
echo    npm run dev
echo.
echo 4. Optional - Install Ollama for local LLM:
echo    Download from: ollama.ai
echo    Run: ollama pull llama3
echo.
echo 5. Ask Claude:
echo    "Fetch today's trending AI repos"
echo.
echo ============================================
pause
