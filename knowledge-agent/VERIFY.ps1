$ErrorActionPreference = 'Stop'
$priorPythonPath = $env:PYTHONPATH
$dependencies = Join-Path (Split-Path $PSScriptRoot -Parent) '.kg-deps'
if (Test-Path -LiteralPath $dependencies) { $env:PYTHONPATH = "$dependencies;$env:PYTHONPATH" }
$env:PYTHONIOENCODING = 'utf-8'
try { & (Join-Path $PSScriptRoot 'house-a-domain/verify.ps1') }
finally { $env:PYTHONPATH = $priorPythonPath }
