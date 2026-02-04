@echo off
REM ============================================
REM GitHub Trending Agent - One-Click Launcher
REM ============================================

echo.
echo  ========================================
echo   🔥 GitHub Trending Agent v2.0
echo  ========================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found! Please install Python 3.8+
    pause
    exit /b 1
)

REM Check/install dependencies
echo 📦 Checking dependencies...
pip show fastapi >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    pip install -r api\requirements.txt
)

REM Create data directory if not exists
if not exist "data" mkdir data

REM Start the server
echo.
echo 🚀 Starting server...
echo.
echo  📊 Dashboard: http://localhost:8000
echo  📚 API Docs:  http://localhost:8000/docs
echo  🔌 Webhooks:  http://localhost:8000/webhook/trending
echo.
echo  Press Ctrl+C to stop the server
echo.

cd api
python main.py
