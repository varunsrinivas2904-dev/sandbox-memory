@echo off
setlocal EnableExtensions
title Sandbox - real playbook
rem Double-click: first run creates your REAL playbook and seeds your profile.
rem Every run after: shows The Calls from real data. No demo, no operated UI.
cd /d "%~dp0"
if not exist sandbox\cli.py (
  echo Sandbox files not found next to this .bat.
  echo Run update-and-run.bat first - it downloads everything.
  pause
  exit /b 1
)
python -m sandbox.cli setup
if errorlevel 1 (
  echo.
  echo Failed. Is Python installed? Get it from https://www.python.org/downloads/
  echo During install, tick "Add python.exe to PATH".
  pause
  exit /b 1
)
echo.
echo Hotkeys: double-click start-hotkeys.bat  ^(Ctrl+Shift+S/W/F/R^)
echo Agents:  python -m sandbox.cli mcp-config Codex   ^(see MCP.md^)
echo Server:  python -m sandbox.cli serve   ^(http://127.0.0.1:3077/health^)
pause
endlocal
