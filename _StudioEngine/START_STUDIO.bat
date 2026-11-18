@echo off
setlocal
cd /d "%~dp0"
start "Video Production Studio" /min py -3.12 "%~dp0studio_server.py"
timeout /t 2 /nobreak >nul
start "" http://127.0.0.1:8777