@echo off
cd /d "%~dp0"
node graph-tour.mjs
if errorlevel 1 pause
