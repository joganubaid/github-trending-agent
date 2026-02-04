@echo off
REM GitHub Trending Agent - Cleanup Tool
REM Easy cleanup of cloned repositories

echo ========================================
echo GitHub Trending Agent - Cleanup Tool
echo ========================================
echo.

:menu
echo What would you like to do?
echo.
echo 1. Show workspace statistics
echo 2. Delete a specific repo
echo 3. Delete repos older than 7 days
echo 4. Clean cache files
echo 5. Delete ALL repos (DANGER!)
echo 6. Exit
echo.

set /p choice="Enter your choice (1-6): "

if "%choice%"=="1" goto stats
if "%choice%"=="2" goto delete_one
if "%choice%"=="3" goto delete_old
if "%choice%"=="4" goto clean_cache
if "%choice%"=="5" goto delete_all
if "%choice%"=="6" goto end

echo Invalid choice!
goto menu

:stats
echo.
echo Fetching workspace statistics...
python api\services\cleanup.py stats
echo.
pause
goto menu

:delete_one
echo.
set /p repo="Enter repo name (e.g., facebook/react): "
echo.
echo Deleting %repo%...
python api\services\cleanup.py delete %repo%
echo.
pause
goto menu

:delete_old
echo.
set /p days="Enter number of days (default 7): "
if "%days%"=="" set days=7
echo.
echo Deleting repos older than %days% days...
python api\services\cleanup.py delete-old %days%
echo.
pause
goto menu

:clean_cache
echo.
echo Cleaning cache files...
python api\services\cleanup.py clean-cache
echo.
pause
goto menu

:delete_all
echo.
echo ========================================
echo WARNING: DELETE ALL REPOSITORIES
echo ========================================
echo This will delete ALL cloned repos!
echo.
python api\services\cleanup.py delete-all
echo.
pause
goto menu

:end
echo.
echo Goodbye!
