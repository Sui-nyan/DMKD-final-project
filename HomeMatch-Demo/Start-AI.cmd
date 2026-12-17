@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -Command "$s=Read-Host 'Gemini API key (hidden, session only)' -AsSecureString; if(!$s.Length){exit 1}; $env:GEMINI_API_KEY=[Net.NetworkCredential]::new('', $s).Password; $env:GOOGLE_GENERATIVE_AI_API_KEY=$env:GEMINI_API_KEY; $env:GEMINI_MODEL='gemini-flash-lite-latest'; $env:AGENT_MODEL=$env:GEMINI_MODEL; node demo-ai.mjs"
if errorlevel 1 pause
