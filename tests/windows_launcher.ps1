# By default all WSL, elevation and browser calls are stubs.
# Use -WithWSL on Windows with an initialized Ubuntu to also test real wsl.exe.
param([switch]$WithWSL)

$ErrorActionPreference = 'Stop'
$source = Get-Content -Raw -LiteralPath "$PSScriptRoot\..\HotspotFinder.cmd"
$dir = Join-Path $env:TEMP ("Hotspot launcher " + [guid]::NewGuid())
$null = New-Item -ItemType Directory "$dir\scripts"
Push-Location $dir
try {
    Set-Content scripts\start.sh 'unused'
    Set-Content HotspotFinder-Demo.html 'unused'
    $source = $source -replace "\r?\n", "`r`n"
    if ($WithWSL) {
        # Exercise the real CMD -> wsl.exe argument parser in a path with spaces.
        # Q exits any setup/error menu. Only a tiny test script runs in Ubuntu.
        $probe = '[ "$1" = "--windows-launcher" ] && echo WSL_START_OK'
        [IO.File]::WriteAllText("$dir\scripts\start.sh", $probe, [Text.Encoding]::ASCII)
        Set-Content -Encoding Ascii probe.cmd $source.Replace('pause', 'rem pause')
        [IO.File]::WriteAllText("$dir\keys.txt", 'Q')
        $result = cmd.exe /d /c 'probe.cmd < keys.txt' | Out-String
        if ($LASTEXITCODE -ne 0 -or !$result.Contains('WSL_START_OK')) {
            throw "Real WSL launch failed. Check that Ubuntu is initialized. $result"
        }
        Write-Output 'Passed: real WSL distribution lookup and project directory'
    }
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
    # TEMP may contain an 8.3 alias (RUNNER~1). Compare the path as CMD sees it.
    $cmdDir = cmd.exe /d /c cd
    $appArgs = '--cd "' + $cmdDir + '\." --exec bash scripts/start.sh --windows-launcher'
    Test-Menu 'Q' "--distribution Ubuntu-24.04 $appArgs" '--install|Choose I' -existing Ubuntu-24.04
    Test-Menu 'I' @('--install -d Ubuntu --no-launch',"--distribution Ubuntu $appArgs") '--component|DEMO_OPEN'
    Test-Menu 'IQ' 'Restart Windows' '--install|--distribution' -version 1 -component 3010
    Test-Menu 'IQ' 'cancelled' '--install|--distribution' -version 1 -component 1
    Test-Menu 'ID' @('Exit code -1','DEMO_OPEN') '--distribution' -install -1
    Test-Menu 'Q' 'Exit code -1' '--install|Choose I' -existing Ubuntu -launch -1
    Test-Menu 'Q' 'DEMO_OPEN' '--install|Choose I' -existing Ubuntu -launch 20
    # The last negative test intentionally makes cmd.exe exit with code 1.
    exit 0
} finally {
    Pop-Location
    Remove-Item -LiteralPath $dir -Recurse -Force
}
