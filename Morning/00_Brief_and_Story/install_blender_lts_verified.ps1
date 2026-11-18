$ErrorActionPreference='Stop'
$tools='C:\Tools\Obscura\VideoProductionStudio\tools'
$zip=Join-Path $tools 'blender-5.2.4-windows-x64.zip'
$dest=Join-Path $tools 'blender-5.2.4-lts'
$expectedSize=405779142
$expectedHash='bbd78f8931dc940444da4ff2983374930f9f5c092ae0e330588e9760bb9d967c'
$shaUrl='https://download.blender.org/release/Blender5.2/blender-5.2.4.sha256'
$shaPath=Join-Path $tools 'blender-5.2.4.sha256'
$official='https://download.blender.org/release/Blender5.2/blender-5.2.4-windows-x64.zip'
$mirror='https://mirror.blender.org/release/Blender5.2/blender-5.2.4-windows-x64.zip'
# Stop only the earlier installer script if it is still blocked in the previous downloader.
Get-CimInstance Win32_Process | Where-Object {$_.CommandLine -match 'install_blender_lts\.ps1' -and $_.ProcessId -ne $PID} | ForEach-Object {
 try{Stop-Process -Id $_.ProcessId -Force -ErrorAction Stop}catch{}
}
if(-not (Test-Path $shaPath)){Invoke-WebRequest -Uri $shaUrl -OutFile $shaPath -TimeoutSec 60}
$shaText=Get-Content $shaPath -Raw
if($shaText -notmatch $expectedHash){throw 'Official Blender SHA256 sidecar does not contain the known archive checksum.'}
$size=if(Test-Path $zip){(Get-Item $zip).Length}else{0}
if($size -ne $expectedSize){
 $curl=(Get-Command curl.exe -ErrorAction Stop).Source
 if(-not (Test-Path $zip)){New-Item -ItemType File -Path $zip -Force | Out-Null}
 & $curl -fL --retry 5 --retry-delay 3 --connect-timeout 30 --max-time 900 -C - -o $zip $mirror
 if($LASTEXITCODE -ne 0){throw "Blender portable download failed, curl exit=$LASTEXITCODE"}
}
$actual=(Get-FileHash -Path $zip -Algorithm SHA256).Hash.ToLower()
if($actual -ne $expectedHash){throw "Blender archive checksum mismatch. expected=$expectedHash actual=$actual"}
if((Get-Item $zip).Length -ne $expectedSize){throw 'Blender archive size is not the official expected size.'}
if(-not (Test-Path (Join-Path $dest 'blender-5.2.4-windows-x64\blender.exe'))){
 New-Item -ItemType Directory -Force -Path $dest | Out-Null
 Expand-Archive -LiteralPath $zip -DestinationPath $dest -Force
}
$exe=Join-Path $dest 'blender-5.2.4-windows-x64\blender.exe'
if(-not (Test-Path $exe)){throw 'blender.exe missing after extraction'}
$expr="import bpy; print('BLENDER_VERSION='+bpy.app.version_string); print('CYCLES='+str(bpy.app.build_options.cycles)); print('COMPOSITOR='+str(bpy.app.build_options.compositor)); print('FFMPEG='+str(bpy.app.build_options.ffmpeg)); print('SEQUENCER='+str(bpy.app.build_options.sequencer)); print('TRACKING='+str(bpy.app.build_options.movie_clip_editor))"
$test=& $exe --background --factory-startup --python-expr $expr 2>&1
$testExit=$LASTEXITCODE
$report=[ordered]@{
 version='5.2.4 LTS';release='2026-11-10';official_url=$official;download_mirror=$mirror;sha256_sidecar=$shaUrl
 expected_sha256=$expectedHash;actual_sha256=$actual;archive_bytes=(Get-Item $zip).Length
 extracted_to=$dest;exe=$exe;headless_test_exit=$testExit;headless_test=($test|Out-String)
}
$report|ConvertTo-Json -Depth 6|Set-Content 'C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\blender_install_and_capabilities.json' -Encoding UTF8
Write-Output ($report|ConvertTo-Json -Depth 6)
if($testExit -ne 0){throw "Blender headless feature test failed with exit $testExit"}
