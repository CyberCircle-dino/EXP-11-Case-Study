param([switch]$LocalPostgres)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$runtimePath = Join-Path $projectRoot '.runtime'
$pythonPath = Join-Path $projectRoot 'backend/.venv/Scripts/python.exe'
$vitePath = Join-Path $projectRoot 'frontend/node_modules/vite/bin/vite.js'
if (!(Test-Path -LiteralPath $pythonPath) -or !(Test-Path -LiteralPath $vitePath)) {
    throw 'Install backend and frontend dependencies first; see README.md.'
}
New-Item -ItemType Directory -Path $runtimePath -Force | Out-Null
if ($LocalPostgres) {
    & $pythonPath (Join-Path $PSScriptRoot 'local_postgres.py') start
    if ($LASTEXITCODE -ne 0) { throw 'Local PostgreSQL startup failed.' }
}
if (!(Test-Path -LiteralPath (Join-Path $projectRoot 'backend/.env'))) { throw 'Configure backend/.env first.' }
foreach ($portNumber in @(8000, 5173)) {
    if (Get-NetTCPConnection -LocalPort $portNumber -State Listen -ErrorAction SilentlyContinue) {
        throw "Port $portNumber is already in use. Reuse the running service or stop it before starting again."
    }
}
Push-Location (Join-Path $projectRoot 'backend')
try {
    & $pythonPath -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) { throw 'Database migration failed.' }
} finally { Pop-Location }
$backendProcess = Start-Process -FilePath $pythonPath -ArgumentList 'run.py' -WorkingDirectory (Join-Path $projectRoot 'backend') -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $runtimePath 'backend.out.log') -RedirectStandardError (Join-Path $runtimePath 'backend.err.log')
$nodePath = (Get-Command node).Source
$frontendProcess = Start-Process -FilePath $nodePath -ArgumentList @('"' + $vitePath + '"', '--host', '127.0.0.1', '--port', '5173', '--strictPort') -WorkingDirectory (Join-Path $projectRoot 'frontend') -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $runtimePath 'frontend.out.log') -RedirectStandardError (Join-Path $runtimePath 'frontend.err.log')
@{backend=$backendProcess.Id;frontend=$frontendProcess.Id} | ConvertTo-Json | Set-Content (Join-Path $runtimePath 'server-pids.json')
$ready = $false
for ($attempt = 0; $attempt -lt 20; $attempt++) {
    try {
        Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/ready' -TimeoutSec 2 | Out-Null
        Invoke-WebRequest 'http://127.0.0.1:5173' -UseBasicParsing -TimeoutSec 2 | Out-Null
        $ready = $true
        break
    } catch { Start-Sleep -Milliseconds 500 }
}
if (!$ready) { throw 'Startup not confirmed. Inspect .runtime/backend.err.log and frontend.err.log, then use stop-dev.ps1.' }
Write-Output 'Studio ready: http://127.0.0.1:5173'
Write-Output 'API docs: http://127.0.0.1:8000/docs'
