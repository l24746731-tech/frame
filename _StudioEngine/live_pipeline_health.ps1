$ErrorActionPreference='Continue'
$morning='C:\davinci ai\_VideoProductionStudio\Morning'; $engine='C:\davinci ai\_VideoProductionStudio\_StudioEngine'; $report=Join-Path $morning '12_Reports\live_pipeline_health.json'
$o=[ordered]@{}
$p=Get-Process -Id 57228 -ErrorAction SilentlyContinue; $o.renderProcess=if($p){@{running=$true;cpu=$p.CPU;memory=$p.WorkingSet64}}else{@{running=$false}}
$o.ffmpegProcesses=@(Get-Process ffmpeg -ErrorAction SilentlyContinue | Select-Object Id,CPU,WorkingSet64)
$o.newOutputs=@(Get-ChildItem (Join-Path $morning '09_Exports\FFmpeg_StudioEngine') -File -Recurse -Filter *.mp4 -ErrorAction SilentlyContinue | ForEach-Object { @{path=$_.FullName;bytes=$_.Length;modified=$_.LastWriteTime} })
$node=(Get-Command node -ErrorAction SilentlyContinue).Source; $cli=Join-Path $env:APPDATA 'npm\node_modules\@makemyclip\editor\dist\cli.js'; $o.node=$node; $o.makeMyClipCliExists=Test-Path $cli
if((Test-Path $cli) -and $node){$env:MAKEMYCLIP_WORKSPACE=Join-Path $morning '01_Source_References'; $o.makeMyClipDoctor=(& $node $cli doctor --json 2>&1 | Out-String)}
try{$stats=Invoke-RestMethod 'http://127.0.0.1:8188/system_stats' -TimeoutSec 3; $o.comfyStats=$stats.system} catch {$o.comfyStatsError=$_.Exception.Message}
foreach($n in @('RTXVideoSuperResolution','RTXVideoFrameGeneration','VHS_LoadVideoPath','VHS_VideoCombine')){try{$x=Invoke-RestMethod ('http://127.0.0.1:8188/object_info/'+$n) -TimeoutSec 3; $o.comfyNodes[$n]=$true}catch{$o.comfyNodes[$n]=$false}}
$o.completedAt=(Get-Date -Format o); $o|ConvertTo-Json -Depth 8|Set-Content $report -Encoding UTF8
Write-Output '===LIVE PIPELINE HEALTH==='; Get-Content $report