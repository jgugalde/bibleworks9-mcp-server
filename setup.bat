@echo off
rem Sets up the BibleWorks MCP server in this folder.
cd /d "%~dp0"

echo Creating a Python environment in .venv ...
py -3 -m venv .venv 2>nul
if not exist .venv\Scripts\python.exe python -m venv .venv
if not exist .venv\Scripts\python.exe (
    echo Could not create the environment. Check that Python is installed and on PATH.
    pause
    exit /b 1
)
.venv\Scripts\python --version

.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.txt
if errorlevel 1 (
    echo Installing the requirements failed.
    pause
    exit /b 1
)

echo.
echo Done. Next:
echo   1. With BibleWorks 9 open, test it: double-click run_tests.bat
echo   2. Add the lines below to Claude's config, claude_desktop_config.json
echo      (Claude: Settings, Developer or Local MCP servers, Edit Config; see README step 5):
echo.
.venv\Scripts\python print_config.py
echo.
pause
