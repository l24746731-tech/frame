param(
    [switch]$Resume,
    [switch]$SkipComfy,
    [switch]$SkipResolve,
    [int]$TimeoutMinutes = 240,
    [int]$StallMinutes = 60
)
$ErrorActionPreference = 'Stop'
$python = 'C:\Users\AMITH REDDY YANALA\AppData\Local\davinci-resolve-mcp\venv\Scripts\python.exe'
$script = Join-Path $PSScriptRoot 'FRAME_STUDIO_10_FILMS_5_SHORTS.py'
if (!(Test-Path $python)) { throw "Resolve MCP Python environment not found: $python" }
if (!(Test-Path $script)) { throw "Production runner not found: $script" }
$free = (Get-PSDrive -Name C).Free / 1GB
if ($free -lt 20) { throw "Only $([math]::Round($free,1)) GiB is free on C:. Keep at least 20 GiB free for render intermediates and exports." }
$arguments = @($script, '--timeout-minutes', $TimeoutMinutes, '--stall-minutes', $StallMinutes)
if ($Resume) { $arguments += '--resume' }
if ($SkipComfy) { $arguments += '--skip-comfy' }
if ($SkipResolve) { $arguments += '--skip-resolve' }
Write-Host "FRAME Studio production runner" -ForegroundColor Cyan
Write-Host "Python: $python"
Write-Host "Free disk: $([math]::Round($free,1)) GiB"
Write-Host "AI Director: http://127.0.0.1:8484/"
Write-Host "ComfyUI:     http://127.0.0.1:8188/"
Write-Host "Resolve MCP: installed local stdio server"
Write-Host "Existing project sources and Resolve projects will be preserved."
& $python @arguments
if ($LASTEXITCODE -ne 0) { throw "FRAME Studio runner exited with code $LASTEXITCODE. Inspect the run's 08_Logs\production_run.log and resume with -Resume after correcting the reported issue." }
Write-Host 'FRAME Studio production run completed. Review the final report and inspect the ten masters before publishing.' -ForegroundColor Green
