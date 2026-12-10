param([switch]$LocalPostgres)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$statePath = Join-Path $projectRoot '.runtime/server-pids.json'
if (Test-Path -LiteralPath $statePath) {
    $servers = Get-Content -LiteralPath $statePath -Raw | ConvertFrom-Json
    foreach ($processId in @($servers.backend, $servers.frontend)) {
        $processInfo = Get-CimInstance Win32_Process -Filter "ProcessId = $processId" -ErrorAction SilentlyContinue
        if (!$processInfo) { continue }
        $commandLine = $processInfo.CommandLine
        $isFrontend = $commandLine -and $commandLine.Contains($projectRoot) -and $commandLine.Contains('vite')
        $isBackend = $processInfo.ExecutablePath -eq (Join-Path $projectRoot 'backend/.venv/Scripts/python.exe') -and $commandLine.Contains('run.py')
        if ($isFrontend -or $isBackend) { & taskkill.exe /PID $processId /T /F | Out-Null }
        else { Write-Warning "Skipped process $processId because its command does not match this project." }
    }
    Remove-Item -LiteralPath $statePath
}
if ($LocalPostgres) { & (Join-Path $projectRoot 'backend/.venv/Scripts/python.exe') (Join-Path $PSScriptRoot 'local_postgres.py') stop }
