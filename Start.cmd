@echo off
cd /d "%~dp0"
if not exist "local.py" (
  echo Extract ALL files from the ZIP, then run Start.cmd in the extracted folder.
  pause
  exit /b 1
)
set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" local.py
if errorlevel 1 pause
