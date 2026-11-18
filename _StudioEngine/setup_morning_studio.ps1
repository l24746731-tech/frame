$ErrorActionPreference = 'Continue'
$root = 'C:\davinci ai\_VideoProductionStudio'
$engine = Join-Path $root '_StudioEngine'
$morning = Join-Path $root 'Morning'
$dirs = @('00_Brief_and_Story','01_Source_References','02_Resolve_Project','03_Premiere_Project','04_Proxy_and_Optimized_Media','05_VFX_and_Generative','06_Photo_Stills','07_Music_SFX_Voice','08_Captions_and_Graphics','09_Exports\Longform_16x9','09_Exports\Shorts_9x16','09_Exports\Square_1x1','10_QC_and_Playback','11_Comparison_and_Review','12_Reports','13_Project_Backups')
New-Item -ItemType Directory -Force -Path $morning | Out-Null
foreach ($d in $dirs) { New-Item -ItemType Directory -Force -Path (Join-Path $morning $d) | Out-Null }
$readme = '# Morning Production' + [Environment]::NewLine + 'AI-assisted cinematic production workspace. Source footage stays read-only; edit from staging and duplicated NLE projects.' + [Environment]::NewLine + 'Deliverables: cinematic travel, adventure, luxury, documentary, nostalgic, vertical shorts, photo selects, VFX and QC evidence.'
Set-Content -LiteralPath (Join-Path $morning 'README.md') -Value $readme -Encoding UTF8
$log = Join-Path $morning 'setup_audit.log'
('MORNING=' + $morning) | Set-Content $log
foreach ($cmd in @('git','python','node','npm','go','rustc','cargo','ffmpeg','ffprobe','claude','ollama')) { $c=Get-Command $cmd -ErrorAction SilentlyContinue; if($c){ Add-Content $log ($cmd + '=' + $c.Source) } else { Add-Content $log ($cmd + '=MISSING') } }
$obs = 'C:\Tools\Obscura\VideoProductionStudio\vault\Video Production Studio\AI Director — Editorial Intelligence.md'; if(Test-Path $obs){ Add-Content $log 'OBSIDIAN_EDITORIAL_NOTE=FOUND'; Copy-Item $obs (Join-Path $morning '12_Reports\Obscura_Editorial_Intelligence.md') -Force } else { Add-Content $log 'OBSIDIAN_EDITORIAL_NOTE=NOT_FOUND' }
$nodes = Join-Path $engine 'ComfyUI\custom_nodes'; New-Item -ItemType Directory -Force -Path $nodes | Out-Null
$integrations = Join-Path $engine 'integrations'; New-Item -ItemType Directory -Force -Path $integrations | Out-Null
$repos = @(@{n='ComfyUI-VideoHelperSuite';u='https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite.git';p=(Join-Path $nodes 'ComfyUI-VideoHelperSuite')},@{n='ComfyUI_Nvidia_VFX_Nodes';u='https://github.com/Comfy-Org/ComfyUI_Nvidia_VFX_Nodes.git';p=(Join-Path $nodes 'ComfyUI_Nvidia_VFX_Nodes')},@{n='MakeMyClip-editor';u='https://github.com/MakeMyClip/editor.git';p=(Join-Path $integrations 'MakeMyClip-editor')},@{n='AdobePremiereProMCP';u='https://github.com/ayushozha/AdobePremiereProMCP.git';p=(Join-Path $integrations 'AdobePremiereProMCP')})
foreach($r in $repos){ if(Test-Path (Join-Path $r.p '.git')){ Add-Content $log ('EXISTS '+$r.n) } elseif(Test-Path $r.p){ Add-Content $log ('PATH_OCCUPIED '+$r.n) } else { Add-Content $log ('CLONING '+$r.n); git clone --depth 1 $r.u $r.p 2>&1 | Out-File -Append $log; Add-Content $log ('CLONE_EXIT '+$r.n+' '+$LASTEXITCODE) } }
foreach($n in @('ComfyUI-VideoHelperSuite','ComfyUI_Nvidia_VFX_Nodes')){ $p=Join-Path $nodes ($n+'\requirements.txt'); if(Test-Path $p){ Add-Content $log ('REQFILE '+$n); Get-Content $p | Out-File -Append $log } }
foreach($p in @((Join-Path $engine 'ComfyUI\.venv\Scripts\python.exe'),(Join-Path $engine 'ComfyUI\venv\Scripts\python.exe'))){ if(Test-Path $p){ Add-Content $log ('COMFY_PY='+$p); & $p -c "import torch,sys; print(sys.version); print(torch.__version__,torch.version.cuda,torch.cuda.is_available())" 2>&1 | Out-File -Append $log; break } }
Add-Content $log '===AI_DIRECTOR_EXPORTS==='
$ws=Join-Path $engine 'workspace\AI_Director'; foreach($p in @((Join-Path $ws 'deliverables'),(Join-Path $ws 'generative_assets'),(Join-Path $root '06_Exports'))){ if(Test-Path $p){ Add-Content $log ('FOUND '+$p); Get-ChildItem $p -File -Recurse -ErrorAction SilentlyContinue | Select-Object -First 20 | ForEach-Object { Add-Content $log ($_.FullName+' '+$_.Length) } } else { Add-Content $log ('MISSING '+$p) } }
Add-Content $log '===OBSCURA_PATHS==='; foreach($p in @('C:\Tools\Obscura','C:\Tools\Obscura\VideoProductionStudio')){ Add-Content $log ($p+' '+(Test-Path $p)) }
Add-Content $log '===DONE==='