@echo off
cd /d "%~dp0"
if not exist "local.py" (
 echo Extract the full ZIP before running the launcher.
 pause
 exit /b 1
)
set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" local.py --postgres
if errorlevel 1 pause
