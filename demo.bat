@echo off
setlocal EnableExtensions
title Sandbox demo
rem DEMO only - throwaway in-memory data, your real playbook is untouched.
cd /d "%~dp0"
python demo.py
pause
endlocal
