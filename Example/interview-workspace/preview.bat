@echo off
setlocal
cd /d "%~dp0..\.."
call run.bat --setup
if errorlevel 1 exit /b %errorlevel%
".venv\Scripts\python.exe" Example/interview-workspace/preview.py %*
exit /b %errorlevel%
