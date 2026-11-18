@echo off
setlocal
cd /d "%~dp0ComfyUI"
start "ComfyUI Local" /min "%~dp0ComfyUI\.venv\Scripts\python.exe" "%~dp0ComfyUI\main.py" --listen 127.0.0.1 --port 8188 --lowvram --preview-method auto
timeout /t 3 /nobreak >nul
start "" http://127.0.0.1:8188