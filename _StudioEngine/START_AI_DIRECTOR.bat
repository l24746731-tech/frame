@echo off
setlocal
set "AI_ROOT=%~dp0AI_Director"
cd /d "%AI_ROOT%"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
if not exist "desktop\bin\uv.exe" (
  echo AI Director environment setup has not completed.
  pause
  exit /b 1
)
start "AI Director Editorial Studio" /min "%AI_ROOT%\desktop\bin\uv.exe" run --directory "%AI_ROOT%" --no-sync aidirector app --port 8484 --no-browser
timeout /t 3 /nobreak >nul
start "" http://127.0.0.1:8484/