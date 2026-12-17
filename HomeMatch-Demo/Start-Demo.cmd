@echo off
cd /d "%~dp0"
node demo.mjs
if errorlevel 1 pause
