# Run on Windows with PowerShell. All WSL, elevation and browser calls are stubs.
$ErrorActionPreference = 'Stop'
$source = Get-Content -Raw -LiteralPath "$PSScriptRoot\..\HotspotFinder.cmd"
$dir = Join-Path $env:TEMP ("Hotspot launcher " + [guid]::NewGuid())
$null = New-Item -ItemType Directory "$dir\scripts"
Push-Location $dir
try {
    Set-Content scripts\start.sh 'unused'
    Set-Content HotspotFinder-Demo.html 'unused'
    $source = $source -replace "\r?\n", "`r`n"
    $source = $source.Replace('set "WSL=%SystemRoot%\System32\wsl.exe"', 'set "WSL=%~dp0fake.cmd"')
    $source = $source.Replace('"%WSL%" --', 'call "%WSL%" --')
    $source = $source -replace '(?m)^"%PS%" .+Start-Process .+$', 'call "%WSL%" --component'
    $source = $source.Replace('start "" "%~dp0HotspotFinder-Demo.html"', 'echo DEMO_OPEN')
    if ($source -match 'Start-Process|System32\\wsl.exe|start ""') { throw "Unmocked system command" }
    Set-Content -Encoding Ascii launcher.cmd $source.Replace('pause', 'rem pause')
    $stub = @'
@echo off
if "%1"=="--list" goto list
echo %*>>actions.txt
if "%1"=="--version" exit /b %version%
if "%1"=="--component" exit /b %component%
if "%1"=="--distribution" exit /b %launch%
if "%1"=="--install" goto install
exit /b 99
:list
echo docker-desktop
if exist registered echo Ubuntu
if defined existing echo %existing%
exit /b 0
:install
if "%install%"=="0" echo ready>registered
exit /b %install%
'@
    Set-Content -Encoding Ascii fake.cmd ($stub -replace "\r?\n", "`r`n")
    function Test-Menu($keys, $expected, $forbidden, $existing='', $version=0, $component=0, $install=0, $launch=0) {
        $settings = @("existing", "version", "component", "install", "launch") | ForEach-Object {
            "set $_=$(Get-Variable -Name $_ -ValueOnly)"
        }
        Set-Content -Encoding Ascii run.cmd ($settings + 'call launcher.cmd')
        if (Test-Path registered) { Remove-Item registered }
        Set-Content actions.txt '' -Encoding Ascii
        [IO.File]::WriteAllText("$dir\keys.txt", $keys)
        $log = cmd.exe /d /c 'run.cmd < keys.txt' | Out-String
        $log += Get-Content -Raw actions.txt
        foreach ($pattern in $expected) {
            if (!$log.Contains($pattern)) { throw "Missing $pattern in $log" }
        }
        if ($log -match $forbidden) { throw "Unexpected $forbidden in $log" }
        Write-Output "Passed: $keys $existing $expected"
    }
    Test-Menu 'Q' '[I] Install Ubuntu' 'DEMO_OPEN|--install|--distribution'
    Test-Menu 'D' 'DEMO_OPEN' '--install|--distribution'
    Test-Menu 'Q' '--distribution "Ubuntu-24.04"' '--install|Choose I' -existing Ubuntu-24.04
    Test-Menu 'I' @('--install -d Ubuntu --no-launch','--distribution "Ubuntu"') '--component|DEMO_OPEN'
    Test-Menu 'IQ' 'Restart Windows' '--install|--distribution' -version 1 -component 3010
    Test-Menu 'IQ' 'cancelled' '--install|--distribution' -version 1 -component 1
    Test-Menu 'ID' @('Exit code -1','DEMO_OPEN') '--distribution' -install -1
    Test-Menu 'Q' 'Exit code -1' '--install|Choose I' -existing Ubuntu -launch -1
    Test-Menu 'Q' 'DEMO_OPEN' '--install|Choose I' -existing Ubuntu -launch 20
} finally {
    Pop-Location
    Remove-Item -LiteralPath $dir -Recurse -Force
}
