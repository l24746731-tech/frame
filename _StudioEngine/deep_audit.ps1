$root='C:\davinci ai\_VideoProductionStudio'; $engine=Join-Path $root '_StudioEngine'; $morning=Join-Path $root 'Morning'; $log=Join-Path $morning '12_Reports\deep_audit.log'
'===TOOLS===' | Set-Content $log
foreach($cmd in @('node','npm','git','ffmpeg','ffprobe','python','ollama')){$c=Get-Command $cmd -ErrorAction SilentlyContinue;if($c){try{$ver=& $cmd --version 2>&1|Select-Object -First 1}catch{$ver=''};Add-Content $log ($cmd+' '+$c.Source+' '+$ver)}}
'===VFX_PACKAGE===' | Add-Content $log
$py=Join-Path $engine 'ComfyUI\.venv\Scripts\python.exe'; if(Test-Path $py){ & $py -c "import importlib.util,importlib.metadata as m; print('nvidia-vfx',m.version('nvidia-vfx') if importlib.util.find_spec('nvvfx') else 'no nvvfx module'); print('nvvfx',importlib.util.find_spec('nvvfx')); print('nvidia_vfx',importlib.util.find_spec('nvidia_vfx'))" 2>&1 | Out-File -Append $log }
'===OBSCURA===' | Add-Content $log
$ob='C:\Tools\Obscura'; if(Test-Path $ob){Get-ChildItem $ob -Force | ForEach-Object {Add-Content $log ($_.FullName+' '+$_.Mode)}; Get-ChildItem (Join-Path $ob 'VideoProductionStudio') -Recurse -File -Include *.md,*.json,*.yaml,*.yml -ErrorAction SilentlyContinue | Select-Object -First 100 | ForEach-Object {Add-Content $log ('OBSCURA_FILE '+$_.FullName)}}
'===AI_DIRECTOR_DB===' | Add-Content $log
$db=Join-Path $engine 'workspace\AI_Director\media_memory.sqlite3'; if(Test-Path $db){ $pybase=(Get-Command python).Source; & $pybase -c "import sqlite3,json; c=sqlite3.connect(r'$db'); c.row_factory=sqlite3.Row; print('TABLES'); [print(x[0]) for x in c.execute(\"select name from sqlite_master where type='table'\")]; print('ASSET_COLUMNS', [x[1] for x in c.execute('pragma table_info(assets)')]); print('SEGMENT_COLUMNS',[x[1] for x in c.execute('pragma table_info(segments)')]); print('SAMPLE_ASSETS',json.dumps([dict(x) for x in c.execute('select * from assets limit 15')],default=str)[:14000]); print('SAMPLE_SEGMENTS',json.dumps([dict(x) for x in c.execute('select * from segments limit 10')],default=str)[:10000])" 2>&1 | Out-File -Append $log }
'===SOURCE_MEDIA===' | Add-Content $log
$src=Join-Path $engine 'workspace\AI_Director\source_media'; if(Test-Path $src){$files=Get-ChildItem $src -Recurse -File | Where-Object {$_.Extension -match '^\.(mp4|mov|mkv|m4v|avi|jpg|jpeg|png|heic)$'}; Add-Content $log ('COUNT '+$files.Count); $files | Select-Object -First 80 | ForEach-Object {Add-Content $log ($_.Name+' | '+$_.Length+' | '+$_.FullName)}}
'===PREMIERE_REPO===' | Add-Content $log
$prem=Join-Path $engine 'integrations\AdobePremiereProMCP'; if(Test-Path $prem){Get-Content (Join-Path $prem 'README.md') -TotalCount 160 | Add-Content $log}
'===VHS_STATUS===' | Add-Content $log
$nodes=Join-Path $engine 'ComfyUI\custom_nodes'; Get-ChildItem $nodes -Directory | ForEach-Object {Add-Content $log ('NODE '+$_.Name)}
'===DONE===' | Add-Content $log