$ErrorActionPreference = 'Stop'
$secret = Read-Host 'Gemini API key (input hidden)' -AsSecureString
$model = Read-Host 'Gemini model ID available to your account'
if (-not $model -or $model -notmatch '^[A-Za-z0-9._-]{1,100}$') { throw 'A valid Gemini model ID is required' }
$pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
try {
    $plainKey = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
    if (-not $plainKey -or $plainKey.Contains("`n") -or $plainKey.Contains("`r")) { throw 'Invalid key' }
    $lines = "GEMINI_API_KEY=$plainKey`nGEMINI_MODEL=$model`nGEMINI_TIMEOUT_SECONDS=30`nRAG_USE_LLM=true`n"
    [IO.File]::WriteAllText((Join-Path $PSScriptRoot '.env.local'), $lines, (New-Object Text.UTF8Encoding($false)))
    Write-Host 'Saved local configuration. Refresh Gemini status in the RAG page.'
} finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
    $plainKey = $null
    $lines = $null
}
