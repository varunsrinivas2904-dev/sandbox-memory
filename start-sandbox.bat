@echo off
setlocal EnableExtensions
title Sandbox
rem Run Sandbox as-is, no update check. Double-click.
cd /d "%~dp0"
if not exist demo.py (
  echo Sandbox files not found next to this .bat.
  echo Run update-and-run.bat first - it downloads everything.
  pause
  exit /b 1
)
echo Running demo...
echo ------------------------------------------------------------
python demo.py
if errorlevel 1 (
  echo.
  echo Demo failed. Is Python installed? Get it from https://www.python.org/downloads/
  echo During install, tick "Add python.exe to PATH".
  pause
  exit /b 1
)
echo.
echo ------------------------------------------------------------
echo The Calls:
python -m sandbox.cli seed >nul
python -m sandbox.cli calls
echo.
pause
endlocal
