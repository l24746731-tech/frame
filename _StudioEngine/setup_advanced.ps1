$ErrorActionPreference = 'Continue'
$root = 'C:\davinci ai\_VideoProductionStudio'
$engine = Join-Path $root '_StudioEngine'
$morning = Join-Path $root 'Morning'
$subdirs = @('00_Brief_and_Story','01_Source_References','02_Resolve_Project','03_Premiere_Project','04_Proxy_and_Optimized_Media','05_VFX_and_Generative','06_Photo_Stills','07_Music_SFX_Voice','08_Captions_and_Graphics','09_Exports\Longform_16x9','09_Exports\Shorts_9x16','09_Exports\Square_1x1','10_QC_and_Playback','11_Comparison_and_Review','12_Reports','13_Project_Backups')
New-Item -ItemType Directory -Force -Path $morning | Out-Null
foreach ($d in $subdirs) { New-Item -ItemType Directory -Force -Path (Join-Path $morning $d) | Out-Null }
@'
# Morning Production — AI Cinematic Studio

This workspace contains the first controlled production set: cinematic travel, adventure, luxury, documentary, nostalgic, multiple vertical shorts, photo selects, VFX inserts, and evidence-based QC.

Original footage remains read-only. Work from staged media and duplicated Resolve/Premiere projects only.

Pipeline: media analysis -> semantic shot selection -> story/edit decision list -> Resolve editorial assembly -> colour, Fairlight audio, Fusion/VFX, titles -> dedicated 16:9 / 9:16 / 1:1 timelines -> render -> frame/audio/metadata checks -> actual playback review.

A deliverable is not "final" until media relink, frame integrity, exposure/skin tones, audio peaks/loudness, subject framing, captions, encoding and playback all pass.
'@ | Set-Content -LiteralPath (Join-Path $morning 'README.md') -Encoding UTF8
Write-Output '=== MORNING_WORKSPACE ==='
Write-Output $morning
Write-Output ('Created folders: ' + $subdirs.Count)
Write-Output '=== INSTALLED_TOOLCHAIN ==='
foreach ($name in @('git','python','py','node','npm','go','rustc','cargo','buf','just','ffmpeg','ffprobe','claude','ollama')) {
  $c = Get-Command $name -ErrorAction SilentlyContinue
  if ($c) { Write-Output ($name + ': ' + $c.Source) } else { Write-Output ($name + ': MISSING') }
}
Write-Output '=== OBSCURA_PATHS ==='
foreach ($p in @('C:\Tools\Obscura','C:\Tools\Obscura\vault','C:\Tools\Obscura\VideoProductionStudio','C:\davinci ai\_VideoProductionStudio\_StudioEngine\workspace\AI_Director')) {
  if (Test-Path $p) {
    Write-Output ('PATH ' + $p)
    Get-ChildItem -LiteralPath $p -Force | Select-Object -First 12 | ForEach-Object { Write-Output ($_.Mode + ' ' + $_.Name) }
  } else { Write-Output ('NOT_FOUND ' + $p) }
}
Write-Output '=== COMFY_CUSTOM_NODES ==='
$nodes = Join-Path $engine 'ComfyUI\custom_nodes'
New-Item -ItemType Directory -Force -Path $nodes | Out-Null
Get-ChildItem -LiteralPath $nodes -Directory | Select-Object -First 30 | ForEach-Object { Write-Output $_.Name }
$venvPy = Join-Path $engine 'ComfyUI\.venv\Scripts\python.exe'
if (Test-Path $venvPy) {
  & $venvPy -c "import sys,torch; print(sys.version); print('torch',torch.__version__,'cuda',torch.version.cuda,'available',torch.cuda.is_available()); import cv2; print('opencv',cv2.__version__)" 2>&1
} else { Write-Output 'Comfy venv python not found' }
Write-Output '=== CLONE_SELECTED_REPOS ==='
$integrations = Join-Path $engine 'integrations'
New-Item -ItemType Directory -Force -Path $integrations | Out-Null
$repos = @(
  @{Name='ComfyUI-VideoHelperSuite';Url='https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite.git';Path=(Join-Path $nodes 'ComfyUI-VideoHelperSuite')},
  @{Name='ComfyUI_Nvidia_VFX_Nodes';Url='https://github.com/Comfy-Org/ComfyUI_Nvidia_VFX_Nodes.git';Path=(Join-Path $nodes 'ComfyUI_Nvidia_VFX_Nodes')},
  @{Name='AdobePremiereProMCP';Url='https://github.com/ayushozha/AdobePremiereProMCP.git';Path=(Join-Path $integrations 'AdobePremiereProMCP')}
)
foreach ($r in $repos) {
  if (Test-Path (Join-Path $r.Path '.git')) { Write-Output ('EXISTS ' + $r.Name) }
  elseif (Test-Path $r.Path) { Write-Output ('PATH_EXISTS ' + $r.Name) }
  else {
    Write-Output ('CLONING ' + $r.Name)
    git clone --depth 1 $r.Url $r.Path 2>&1
    Write-Output ('CLONE_EXIT ' + $r.Name + ' ' + $LASTEXITCODE)
  }
}
Write-Output '=== CHECK_PREMIERE_MCP_BUILD_REQUIREMENTS ==='
$mcp = Join-Path $integrations 'AdobePremiereProMCP'
if (Test-Path $mcp) {
  foreach ($name in @('README.md','justfile','Justfile','.env.example','go.mod','Cargo.toml','package.json')) {
    $f = Join-Path $mcp $name
    if (Test-Path $f) { Write-Output ('FOUND ' + $name); if ($name -eq 'README.md') { Get-Content $f -TotalCount 90 } }
  }
}
Write-Output '=== CHECK_NODE_REQUIREMENTS ==='
foreach ($name in @('ComfyUI-VideoHelperSuite','ComfyUI_Nvidia_VFX_Nodes')) {
  $f = Join-Path (Join-Path $nodes $name) 'requirements.txt'
  if (Test-Path $f) { Write-Output ('REQUIREMENTS ' + $name); Get-Content $f -TotalCount 100 }
  else { Write-Output ('NO_REQUIREMENTS ' + $name) }
}
Write-Output '=== PRIOR_OUTPUTS ==='
foreach ($p in @((Join-Path $engine 'workspace\AI_Director\deliverables'),(Join-Path $engine 'workspace\AI_Director\generative_assets'),(Join-Path $root '06_Exports'))) {
  if (Test-Path $p) { Write-Output ('EXISTS ' + $p); if ((Get-Item $p).PSIsContainer) { Get-ChildItem -LiteralPath $p -File -Recurse -ErrorAction SilentlyContinue | Select-Object -First 15 | ForEach-Object { Write-Output ($_.FullName + ' ' + $_.Length) } } }
  else { Write-Output ('NOT_FOUND ' + $p) }
}
Write-Output '=== DONE ==='