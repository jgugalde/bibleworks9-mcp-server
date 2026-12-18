@echo off
rem Robustness and clipboard checks (tests 7 and 8) against the open BibleWorks 9 window.
rem Leave the keyboard and mouse alone while it runs.
cd /d "%~dp0"
.venv\Scripts\python.exe test_robust.py
echo.
echo Results are saved in robust_output.txt.
pause
