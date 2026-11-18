$ErrorActionPreference='Continue'
$base='C:\davinci ai\_VideoProductionStudio\Morning'
$pids=@(58628,62172,61788,45428,16472)
foreach($id in $pids){$p=Get-Process -Id $id -ErrorAction SilentlyContinue;if($p){Write-Output ('PROC '+$id+' '+$p.ProcessName+' CPU='+[math]::Round($p.CPU,1)+' MEM='+[math]::Round($p.WorkingSet64/1MB,0)+'MB')}else{Write-Output ('PROC '+$id+' EXITED')}}
foreach($d in @('Longform_16x9','Shorts_9x16')){$p=Join-Path $base ('09_Exports\FFmpeg_StudioEngine\'+$d);$fs=@(Get-ChildItem $p -File -Filter *.mp4 -ErrorAction SilentlyContinue);Write-Output ('OUTPUTS '+$d+' '+$fs.Count);$fs|Sort-Object Name|ForEach-Object{Write-Output ($_.Name+' '+$_.Length)}}
foreach($f in @('06_Photo_Stills\photo_grade_manifest.json','12_Reports\comfy_slowmo_run.json','12_Reports\premiere_launch_audit.json','12_Reports\nle_integration_audit.json')){$p=Join-Path $base $f;if(Test-Path $p){Write-Output ('REPORT '+$f);Get-Content $p -Raw|Write-Output}else{Write-Output ('MISSING '+$f)}}