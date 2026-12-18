@echo off
setlocal
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" goto check_dependencies
if defined PYTHON call :try_python "%PYTHON%"
if exist ".venv\Scripts\python.exe" goto check_dependencies
call :try_python py -3
if exist ".venv\Scripts\python.exe" goto check_dependencies
call :try_python python
if exist ".venv\Scripts\python.exe" goto check_dependencies
call :try_python python3
if exist ".venv\Scripts\python.exe" goto check_dependencies
echo Python 3.10 or newer is required. Install Python and try again. 1>&2
exit /b 1

:check_dependencies
".venv\Scripts\python.exe" -c "import sys; assert sys.version_info >= (3, 10)"
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -c "import fastapi, uvicorn, yaml, mistune, httpx; from pathlib import Path; marker = Path('.venv/.installed'); assert marker.exists() and all(p.stat().st_mtime <= marker.stat().st_mtime for p in (Path('web/requirements.txt'), Path('skills/sre-interview-practice/requirements.txt')))" >nul 2>&1
if not errorlevel 1 goto ready
".venv\Scripts\python.exe" -m pip install -r web/requirements.txt
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -c "from pathlib import Path; Path('.venv/.installed').touch()"
if errorlevel 1 exit /b 1

:ready
if "%~1"=="--setup" exit /b 0
".venv\Scripts\python.exe" web/server.py %*
exit /b %errorlevel%

:try_python
%* -c "import sys; assert sys.version_info >= (3, 10)" >nul 2>&1
if errorlevel 1 exit /b 1
%* -m venv .venv
exit /b %errorlevel%
