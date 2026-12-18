@echo off
rem Run the live test suite against the open BibleWorks 9 window.
cd /d "%~dp0"
.venv\Scripts\python.exe test_bw.py
echo.
echo Results are saved in test_output.txt.
pause
