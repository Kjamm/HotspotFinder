@echo off
setlocal
if not exist "%SystemRoot%\System32\wsl.exe" goto demo
"%SystemRoot%\System32\wsl.exe" --cd "%~dp0." --exec bash scripts/start.sh
if not errorlevel 1 exit /b 0
:demo
echo Opening the saved 1JDH demo in your browser.
start "" "%~dp0HotspotFinder-Demo.html"
