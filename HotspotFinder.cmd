@echo off
setlocal DisableDelayedExpansion
title HotspotFinder
set "WSL=%SystemRoot%\System32\wsl.exe"
set "PS=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
set "WSL_UTF8=1"
echo HotspotFinder - Windows launcher
echo.
if not exist "%~dp0scripts\start.sh" goto extract
if not exist "%WSL%" goto unavailable
if not exist "%PS%" goto unavailable

:check
echo Checking for Ubuntu on WSL...
call :find_ubuntu
if defined distro goto launch

:setup
echo.
echo Ubuntu was not found. The full app runs in Ubuntu on WSL 2.
echo [I] Install Ubuntu and set up WSL if needed - internet required
echo [R] Check again    [D] Open saved demo only    [Q] Quit
"%SystemRoot%\System32\choice.exe" /C IRDQ /N /M "Choose I, R, D or Q: "
set "answer=%errorlevel%"
if "%answer%"=="1" goto install
if "%answer%"=="2" goto check
if "%answer%"=="3" goto demo
exit /b 1

:find_ubuntu
rem Older WSL versions write UTF-16 even to a pipe. Only return safe Ubuntu names.
set "distro="
for /f "delims=" %%U in ('%PS% -NoProfile -NonInteractive -Command "$names = & $env:WSL --list --quiet 2>$null; if ($LASTEXITCODE -eq 0) { foreach ($line in $names) { $name = ($line -replace '\x00','').Trim(); if ($name -match '^Ubuntu(-[0-9]+\.[0-9]+(-LTS)?|-Preview)?$') { $name; break } } }" ^<nul') do set "distro=%%U"
exit /b 0

:install
rem The user might have finished setup elsewhere while the menu was open.
call :find_ubuntu
if defined distro goto launch
"%WSL%" --version >nul 2>&1 <nul
if "%errorlevel%"=="0" goto ubuntu
echo Setting up WSL. Approve the Windows administrator prompt if requested.
rem Only the Windows component installer runs elevated. Ubuntu belongs to this user.
"%PS%" -NoProfile -NonInteractive -Command "try { $p = Start-Process -FilePath $env:WSL -ArgumentList '--install --no-distribution' -WorkingDirectory $env:SystemRoot -Verb RunAs -Wait -PassThru -ErrorAction Stop; exit $p.ExitCode } catch { Write-Host $_.Exception.Message; exit 1 }"
set "code=%errorlevel%"
if "%code%"=="3010" goto restart
if not "%code%"=="0" goto install_failed
"%WSL%" --version >nul 2>&1 <nul
if not "%errorlevel%"=="0" goto restart

:ubuntu
echo Installing Ubuntu for your Windows account. This can take several minutes.
"%WSL%" --install -d Ubuntu --no-launch
set "code=%errorlevel%"
if "%code%"=="3010" goto restart
if not "%code%"=="0" goto install_failed
call :find_ubuntu
if defined distro goto launch
echo Ubuntu is not registered yet. If Windows asks for a restart, restart first.
echo Open Ubuntu from Start to finish account setup, then press R here.
goto options

:restart
echo Restart Windows, then double-click HotspotFinder.cmd again.
echo If Ubuntu is still missing, select I to finish the installation.
goto options

:install_failed
echo WSL or Ubuntu setup failed or was cancelled. Exit code %code%.
echo Check your connection and any messages above. Restart Windows if requested.
echo WSL 2 inside a virtual machine also needs nested virtualization.
goto setup

:unavailable
echo This launcher requires Windows with wsl.exe and Windows PowerShell.
echo Check Windows updates or use the saved demo.
goto options

:launch
echo Starting HotspotFinder in %distro%...
echo On first launch, create your Ubuntu username and password when prompted.
rem WSL can treat quotes as part of the distro name. Keep the strict allowlist in find_ubuntu.
"%WSL%" --distribution %distro% --cd "%~dp0." --exec bash scripts/start.sh --windows-launcher
set "code=%errorlevel%"
if "%code%"=="0" goto stopped
echo.
echo HotspotFinder could not start. Exit code %code%.
if "%code%"=="20" goto demo
echo Check the error above. If WSL cannot open the folder, extract the ZIP
echo to a local Windows drive, for example C:\HotspotFinder.
echo If WSL 2 cannot start, check virtualization support. Windows running
echo inside a virtual machine also needs nested virtualization.
:options
echo.
echo [R] Retry full app    [D] Open saved demo only    [Q] Quit
"%SystemRoot%\System32\choice.exe" /C RDQ /N /M "Choose R, D or Q: "
set "answer=%errorlevel%"
if "%answer%"=="1" goto check
if "%answer%"=="2" goto demo
exit /b 1

:extract
echo Cannot find scripts\start.sh. Extract the entire ZIP before starting.
:demo
echo.
if not exist "%~dp0HotspotFinder-Demo.html" goto missing
echo Opening the saved 1JDH demo in your browser.
start "" "%~dp0HotspotFinder-Demo.html"
echo If it does not open, double-click HotspotFinder-Demo.html.
goto failed
:missing
echo HotspotFinder-Demo.html was not found. Extract the entire ZIP.
:failed
echo.
pause
exit /b 1
:stopped
echo HotspotFinder has exited. If no browser opened, check the messages above.
pause
exit /b 0
