@echo off
setlocal EnableExtensions
title Sandbox - update and run
rem ============================================================
rem  Sandbox updater/launcher. Double-click this file, forever.
rem  Downloads the latest main from GitHub, extracts it over
rem  this folder (your local sandbox.db is preserved), then
rem  runs the demo and The Calls. No git, no manual extracting.
rem  One-time setup: save just this one .bat anywhere, e.g.
rem  Downloads or Desktop, and double-click it.
rem ============================================================
cd /d "%~dp0"
set "ZIP_URL=https://github.com/varunsrinivas2904-dev/sandbox-memory/archive/refs/heads/main.zip"
set "ZIP=%TEMP%\sandbox-memory-main.zip"
set "STAGE=%TEMP%\sandbox-memory-stage"

echo Downloading latest Sandbox from GitHub...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "try { Invoke-WebRequest -Uri '%ZIP_URL%' -OutFile '%ZIP%' -UseBasicParsing } catch { exit 1 }"
if errorlevel 1 (
  echo.
  echo Download failed. Check your internet connection and try again.
  pause
  exit /b 1
)

echo Extracting...
if exist "%STAGE%" rmdir /s /q "%STAGE%"
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "try { Expand-Archive -LiteralPath '%ZIP%' -DestinationPath '%STAGE%' -Force } catch { exit 1 }"
if errorlevel 1 (
  echo.
  echo Extract failed.
  pause
  exit /b 1
)

rem Copy the fresh code over this folder. /E = all subfolders.
rem sandbox.db is excluded so your local memory survives updates.
rem This .bat itself is excluded so it never overwrites itself mid-run.
robocopy "%STAGE%\sandbox-memory-main" "%~dp0." /E /XF sandbox.db update-and-run.bat /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 (
  echo.
  echo Copy failed.
  pause
  exit /b 1
)
rmdir /s /q "%STAGE%" 2>nul
del "%ZIP%" 2>nul

echo.
echo Updated. Running demo...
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
echo Done. Double-click update-and-run.bat any time for the latest version.
echo Just run without updating: start-sandbox.bat
pause
endlocal
