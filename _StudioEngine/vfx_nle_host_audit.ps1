$ErrorActionPreference='Continue'
$root='C:\davinci ai\_VideoProductionStudio'; $morning=Join-Path $root 'Morning'; $engine=Join-Path $root '_StudioEngine'; $comfy=Join-Path $engine 'ComfyUI'
$o=[ordered]@{}
$o.comfyPortOwners=@(); $owners=@(Get-NetTCPConnection -LocalPort 8188 -State Listen -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique)
foreach($id in $owners){$p=Get-CimInstance Win32_Process -Filter ('ProcessId='+$id); if($p){$o.comfyPortOwners+=@{pid=$id;name=$p.Name;commandLine=$p.CommandLine}}}
$o.comfyProcesses=@(Get-CimInstance Win32_Process | Where-Object {$_.CommandLine -match 'ComfyUI\\main.py|ComfyUI.*main.py'} | Select-Object ProcessId,Name,CommandLine)
try{$info=Invoke-RestMethod 'http://127.0.0.1:8188/object_info' -TimeoutSec 5; $o.loadedVfxNodes=@($info.PSObject.Properties.Name | Where-Object {$_ -match '(?i)nvidia|rtx|vfx'}); $o.loadedVhsNodes=@($info.PSObject.Properties.Name | Where-Object {$_ -match '(?i)^VHS_'})}catch{$o.comfyApiError=$_.Exception.Message}
try{$q=Invoke-RestMethod 'http://127.0.0.1:8188/queue' -TimeoutSec 5; $o.comfyQueue=@{running=@($q.queue_running).Count;pending=@($q.queue_pending).Count}}catch{$o.comfyQueueError=$_.Exception.Message}
$o.comfyPluginFiles=@(Get-ChildItem (Join-Path $comfy 'custom_nodes\ComfyUI_Nvidia_VFX_Nodes') -File -Depth 2 -ErrorAction SilentlyContinue | Select-Object -First 20 -ExpandProperty FullName)
$py=Join-Path $comfy '.venv\Scripts\python.exe'; if(Test-Path $py){$o.nvvfxImport=(& $py -c "import nvvfx; print(nvvfx.__file__)" 2>&1 | Out-String).Trim()}
$mcpdir='C:\Tools\Obscura\VideoProductionStudio\mcp'; $o.mcpConfigFiles=@(Get-ChildItem $mcpdir -File -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Name); $o.premiereConfigs=@(Get-ChildItem $mcpdir -File -Filter *.json -ErrorAction SilentlyContinue | Where-Object {$_.Name -match 'premiere|adobe'} | ForEach-Object {Get-Content $_.FullName -Raw})
$connectors=Join-Path $env:LOCALAPPDATA 'Programs\cowork-os\resources\connectors'; $o.coworkConnectors=@(Get-ChildItem $connectors -Directory -ErrorAction SilentlyContinue | Where-Object {$_.Name -match 'premiere|resolve|makemyclip'} | Select-Object Name,FullName)
$o.relatedProcesses=@(Get-CimInstance Win32_Process | Where-Object {$_.CommandLine -match '(?i)premiere|mcp.*premiere|resolve-mcp|davinci-resolve-mcp'} | Select-Object -First 30 ProcessId,Name,CommandLine)
$o.auditTime=(Get-Date -Format o)
$o|ConvertTo-Json -Depth 7|Set-Content (Join-Path $morning '12_Reports\vfx_and_nle_host_audit.json') -Encoding UTF8
Write-Output (Get-Content (Join-Path $morning '12_Reports\vfx_and_nle_host_audit.json') -Raw)