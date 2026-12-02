@echo off
setlocal
cd /d "%~dp0"
"%~dp0runtime\python.exe" -E -s -X utf8 "%~dp0portable_start.py" --prepare
if errorlevel 1 (
  echo Startup failed. Please keep this folder and the Data logs.
  pause
  exit /b 1
)
start "" "%~dp0runtime\pythonw.exe" -E -s -X utf8 "%~dp0portable_start.py"
