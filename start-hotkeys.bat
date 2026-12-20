@echo off
setlocal EnableExtensions
title Sandbox hotkeys
rem Double-click: installs free pynput once if needed, then hotkeys go live.
rem Ctrl+Shift+S freeze/unfreeze - W why - F forget that - R spoken rule
cd /d "%~dp0"
python -c "import pynput" 2>nul
if errorlevel 1 (
  echo Installing pynput ^(free, one time^)...
  python -m pip install --user pynput
  if errorlevel 1 (
    echo.
    echo Install failed. Hotkeys off, everything else still works:
    echo   python -m sandbox.cli say "Sandbox, freeze"
    pause
    exit /b 1
  )
)
python -m sandbox.cli setup >nul
python -m sandbox.cli hotkeys
pause
endlocal
