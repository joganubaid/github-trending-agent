@echo off
REM GitHub Trending Agent Runner
REM This script runs the agent using the CLI

echo ============================================
echo GitHub Trending Agent
echo ============================================
echo.

REM Run the agent CLI
echo Running agent...
python agent.py
if errorlevel 1 (
    echo Error running agent!
    pause
    exit /b 1
)

echo.
echo ============================================
echo Agent completed successfully!
echo ============================================
pause
