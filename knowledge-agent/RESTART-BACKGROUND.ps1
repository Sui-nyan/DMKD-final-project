$ErrorActionPreference = 'Stop'
$serviceRoot = Join-Path $PSScriptRoot 'house-a-domain'
$pidFile = Join-Path $serviceRoot 'runtime\server.pid'
if (Test-Path -LiteralPath $pidFile) {
    $servicePid = [int](Get-Content -LiteralPath $pidFile -Raw)
    $serviceProcess = Get-CimInstance Win32_Process -Filter "ProcessId = $servicePid"
    if ($serviceProcess) {
        $listener = Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue
        if ($serviceProcess.Name -ne 'python.exe' -or $serviceProcess.CommandLine -notmatch '(?:^|\s)app\.py\s+--port\s+8765(?:\s|$)' -or -not ($listener | Where-Object OwningProcess -eq $servicePid)) {
            throw 'The saved PID does not match this RAG launcher. Stop the original RAG server manually; no process was stopped.'
        }
        Stop-Process -Id $servicePid
        Wait-Process -Id $servicePid -Timeout 10 -ErrorAction SilentlyContinue
    }
}
& (Join-Path $PSScriptRoot 'START-BACKGROUND.ps1')
