@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0RUN_FRAME_STUDIO_10_FILMS_5_SHORTS.ps1" %*
set "RC=%ERRORLEVEL%"
echo.
if not "%RC%"=="0" echo FRAME Studio production runner exited with code %RC%. Check the run's 08_Logs folder.
pause
exit /b %RC%
