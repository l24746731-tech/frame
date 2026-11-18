$ErrorActionPreference='Continue'
$root='C:\davinci ai\_VideoProductionStudio'; $comfy=Join-Path $root '_StudioEngine\ComfyUI'; $morning=Join-Path $root 'Morning'; $py=Join-Path $comfy '.venv\Scripts\python.exe'
$report=Join-Path $morning '12_Reports\comfyui_nvidia_vfx_restart.json'; $log=Join-Path $morning '12_Reports\comfyui_nvidia_vfx_stdout.log'; $err=Join-Path $morning '12_Reports\comfyui_nvidia_vfx_stderr.log'
if(!(Test-Path $py)){throw 'ComfyUI venv Python not found'}
$q=Invoke-RestMethod 'http://127.0.0.1:8188/queue' -TimeoutSec 5; if(@($q.queue_running).Count -gt 0 -or @($q.queue_pending).Count -gt 0){throw 'Refusing restart: ComfyUI queue is not empty'}
$ids=@(25244,46140); $stopped=@(); foreach($id in $ids){$p=Get-CimInstance Win32_Process -Filter ('ProcessId='+$id) -ErrorAction SilentlyContinue; if($p -and $p.CommandLine -match 'ComfyUI\\main.py'){Stop-Process -Id $id -Force -ErrorAction SilentlyContinue; $stopped+=$id}}
Start-Sleep -Seconds 2
$proc=Start-Process -FilePath $py -ArgumentList 'main.py --listen 127.0.0.1 --port 8188 --enable-manager --lowvram --preview-method auto' -WorkingDirectory $comfy -PassThru -WindowStyle Hidden -RedirectStandardOutput $log -RedirectStandardError $err
$info=$null; for($i=0;$i -lt 30;$i++){Start-Sleep -Seconds 2; try{$info=Invoke-RestMethod 'http://127.0.0.1:8188/object_info' -TimeoutSec 3; break}catch{}}
$nodes=@(); if($info){$nodes=@($info.PSObject.Properties.Name | Where-Object {$_ -match '(?i)nvidia|rtx|vfx'})}
$o=@{queueBeforeRestart=@{running=@($q.queue_running).Count;pending=@($q.queue_pending).Count};stoppedProcessIds=$stopped;newServerPid=$proc.Id;python=$py;apiReady=[bool]$info;loadedNvidiaVfxNodes=$nodes;vhsNodes=if($info){@($info.PSObject.Properties.Name|Where-Object {$_ -match '^VHS_'})}else{@()};stdoutLog=$log;stderrLog=$err;checkedAt=(Get-Date -Format o)}
$o|ConvertTo-Json -Depth 5|Set-Content $report -Encoding UTF8
Write-Output (Get-Content $report -Raw)
if(!(Test-Path $err)){New-Item -ItemType File -Force -Path $err|Out-Null}; Write-Output 'VFX_NODE_STARTUP_LOG_TAIL'; Get-Content $err -Tail 40 -ErrorAction SilentlyContinue