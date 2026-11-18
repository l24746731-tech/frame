@echo off
setlocal
cd /d "%~dp0"
echo FRAME Studio - FAST MORNING VIDEO DELIVERY
echo Optional Wan/SDXL generation and Resolve import are skipped for speed.
echo The runner will wait for any active AI Director analysis automatically.
echo.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0RUN_FRAME_STUDIO_10_FILMS_5_SHORTS.ps1" -SkipComfy -SkipResolve -TimeoutMinutes 240 -StallMinutes 60
if errorlevel 1 (
  echo.
  echo Production stopped. Check the output folder's 08_Logs\production_run.log.
) else (
  echo.
  echo Fast production run completed. Review the MP4 masters and QC report.
)
pause
endlocal
