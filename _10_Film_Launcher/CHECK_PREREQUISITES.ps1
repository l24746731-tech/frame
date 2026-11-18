$ErrorActionPreference = 'Continue'
$root = 'C:\davinci ai\_VideoProductionStudio\_StudioEngine'
$ai = 'http://127.0.0.1:8484'
$comfy = 'http://127.0.0.1:8188'
$ollama = 'http://127.0.0.1:11434'
$checks = [System.Collections.Generic.List[object]]::new()
function Add-Check([string]$Name, [bool]$Ok, [string]$Detail) {
  $status = if ($Ok) { 'PASS' } else { 'CHECK' }
  $checks.Add([pscustomobject]@{Check=$Name; Status=$status; Detail=$Detail})
}
function Get-Json([string]$Url) {
  try { return Invoke-RestMethod -Uri $Url -TimeoutSec 12 }
  catch { return $null }
}
$free = [math]::Round((Get-PSDrive C).Free/1GB,2)
Add-Check 'Disk space (>=20 GiB)' ($free -ge 20) "$free GiB available"
Add-Check 'AI Director' ([bool](Get-Json "$ai/openapi.json")) "$ai"
Add-Check 'ComfyUI' ([bool](Get-Json "$comfy/system_stats")) "$comfy"
$tags = Get-Json "$ollama/api/tags"
$modelNames = @($tags.models | ForEach-Object {$_.name})
$visionReady = ($modelNames -contains 'qwen3-vl:8b')
Add-Check 'Ollama / Qwen3-VL 8B' $visionReady (($modelNames -join ', '))
$job = Get-Json "$ai/api/create/status"
$jobDetail = if($job){"status=$($job.status), phase=$($job.phase), progress=$($job.progress.done)/$($job.progress.total) $($job.progress.item)"} else {'AI Director status endpoint unavailable'}
Add-Check 'AI Director reanalysis status' ([bool]$job) $jobDetail
if($job -and $job.status -eq 'running'){$checks.Add([pscustomobject]@{Check='AI Director create slot';Status='WAIT';Detail='A previous analysis is running. The production runner will wait automatically before creating plans.'})}
$comfyInfo = Get-Json "$comfy/object_info"
$wanNodes = @('UNETLoader','CLIPLoader','VAELoader','ModelSamplingSD3','Wan22ImageToVideoLatent','CLIPTextEncode','KSampler','VAEDecode','CreateVideo','SaveVideo')
$wanMissing = @($wanNodes | Where-Object {$null -eq $comfyInfo.PSObject.Properties[$_]})
Add-Check 'Wan 2.2 ComfyUI nodes' ($wanMissing.Count -eq 0) $(if($wanMissing.Count){'Missing: '+($wanMissing -join ', ')}else{'All required node classes available'})
$wan = @(
  @{Name='Wan diffusion';Path="$root\ComfyUI\models\diffusion_models\wan2.2_ti2v_5B_fp16.safetensors";Min=9999658848},
  @{Name='Wan VAE';Path="$root\ComfyUI\models\vae\wan2.2_vae.safetensors";Min=1409400960},
  @{Name='Wan UMT5';Path="$root\ComfyUI\models\text_encoders\umt5_xxl_fp8_e4m3fn_scaled.safetensors";Min=6735906897}
)
foreach($m in $wan){$bytes=if(Test-Path $m.Path){(Get-Item $m.Path).Length}else{0};Add-Check $m.Name ($bytes -ge ($m.Min*0.995)) "$bytes / expected about $($m.Min) bytes"}
$sdxlPath="$root\ComfyUI\models\checkpoints\sd_xl_base_1.0.safetensors"
$sdxlBytes=if(Test-Path $sdxlPath){(Get-Item $sdxlPath).Length}else{0}
Add-Check 'SDXL checkpoint size' ($sdxlBytes -ge 6800000000) "$sdxlBytes bytes; requires >=6,800,000,000 before checksum validation"
$resolve = Get-Process Resolve -ErrorAction SilentlyContinue
Add-Check 'DaVinci Resolve running' ([bool]$resolve) $(if($resolve){'Resolve.exe is running'}else{'Open Resolve Studio before running the production bundle'})
$mcpPy='C:\Users\AMITH REDDY YANALA\AppData\Local\davinci-resolve-mcp\venv\Scripts\python.exe'
$mcpSrv='C:\Users\AMITH REDDY YANALA\AppData\Local\davinci-resolve-mcp\src\server.py'
Add-Check 'Resolve MCP installation' ((Test-Path $mcpPy) -and (Test-Path $mcpSrv)) "$mcpPy"
$quality=Test-Path "$root\quality_pipeline.py"
Add-Check 'FRAME quality pipeline' $quality "$root\quality_pipeline.py"
$yunet=Test-Path "$root\models\face_detection_yunet_2023mar.onnx"
Add-Check 'YuNet smart crop model' $yunet 'Optional; centre crop fallback remains available'
$ffmpeg=Test-Path 'C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe'
$ffprobe=Test-Path 'C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe'
Add-Check 'FFmpeg / FFprobe' ($ffmpeg -and $ffprobe) 'Required for reframe, finishing and QC'
$checks | Format-Table -AutoSize
if(@($checks | Where-Object {$_.Status -eq 'CHECK' -and $_.Check -notin @('SDXL checkpoint size','YuNet smart crop model','AI Director reanalysis status')}).Count){
  Write-Host 'One or more production prerequisites need attention before launching.' -ForegroundColor Yellow
  exit 1
}
Write-Host 'Core prerequisites checked. SDXL posters are optional until the checkpoint is complete.' -ForegroundColor Green
