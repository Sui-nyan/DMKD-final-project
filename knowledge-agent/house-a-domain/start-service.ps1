$ErrorActionPreference = 'Stop'
$dependencies = Join-Path (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent) '.kg-deps'
if (Test-Path -LiteralPath $dependencies) { $env:PYTHONPATH = "$dependencies;$env:PYTHONPATH" }
$env:PYTHONIOENCODING = 'utf-8'
Push-Location $PSScriptRoot
try { & python app.py --port 8765 } finally { Pop-Location }
