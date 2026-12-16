$ErrorActionPreference = 'Stop'
$serviceRoot = Join-Path $PSScriptRoot 'house-a-domain'
$dependencies = Join-Path (Split-Path $PSScriptRoot -Parent) '.kg-deps'
if (Test-Path -LiteralPath $dependencies) { $env:PYTHONPATH = "$dependencies;$env:PYTHONPATH" }
$env:PYTHONIOENCODING = 'utf-8'
try {
    $response = Invoke-RestMethod 'http://127.0.0.1:8765/api/rag/status' -TimeoutSec 2
    Write-Host 'RAG service is already running: http://127.0.0.1:8765/'
    return
} catch {}
$runtime = Join-Path $serviceRoot 'runtime'
New-Item -ItemType Directory -Path $runtime -Force | Out-Null
$python = (Get-Command python -ErrorAction Stop).Source
$process = Start-Process -FilePath $python -ArgumentList @('-u','app.py','--port','8765') -WorkingDirectory $serviceRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $runtime 'server.stdout.log') -RedirectStandardError (Join-Path $runtime 'server.stderr.log') -PassThru
$process.Id | Set-Content -LiteralPath (Join-Path $runtime 'server.pid')
$ready = $false
for ($attempt = 0; $attempt -lt 20; $attempt++) {
    try {
        $response = Invoke-RestMethod 'http://127.0.0.1:8765/api/rag/status' -TimeoutSec 1
        $ready = $true
        break
    } catch { Start-Sleep -Milliseconds 300 }
}
if (-not $ready) { throw "RAG did not become ready. Check $runtime\server.stderr.log" }
Write-Host "Verified local RAG service (PID $($process.Id)): http://127.0.0.1:8765/"
