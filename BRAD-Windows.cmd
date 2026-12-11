@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python desktop_bootstrap.py auto %*
) else (
  py -3 desktop_bootstrap.py auto %*
)
if errorlevel 1 pause
