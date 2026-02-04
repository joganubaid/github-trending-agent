@echo off
REM GitHub Trending Agent Runner
REM This script runs the complete pipeline

echo ============================================
echo GitHub Trending Agent
echo ============================================
echo.

REM Step 1: Fetch trending repos
echo [1/2] Fetching trending repositories...
python fetch_trending.py
if errorlevel 1 (
    echo Error fetching repos!
    pause
    exit /b 1
)

echo.
echo [2/2] Processing repositories...
python agent.py
if errorlevel 1 (
    echo Error processing repos!
    pause
    exit /b 1
)

echo.
echo ============================================
echo Agent completed successfully!
echo ============================================
pause
