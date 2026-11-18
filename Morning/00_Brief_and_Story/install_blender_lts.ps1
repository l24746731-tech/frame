$ErrorActionPreference='Stop'
$tools='C:\Tools\Obscura\VideoProductionStudio\tools'
$zip=Join-Path $tools 'blender-5.2.4-windows-x64.zip'
$dest=Join-Path $tools 'blender-5.2.4-lts'
$shaUrl='https://download.blender.org/release/Blender5.2/blender-5.2.4.sha256'
$zipUrl='https://download.blender.org/release/Blender5.2/blender-5.2.4-windows-x64.zip'
$expectedSize=405779142
$shaPath=Join-Path $tools 'blender-5.2.4.sha256'
New-Item -ItemType Directory -Force -Path $tools | Out-Null
$existing=@()
foreach($p in @('C:\Program Files\Blender Foundation','C:\Program Files\Blender','C:\Tools\Obscura\VideoProductionStudio\tools\blender-5.2.4-lts')){
 if(Test-Path $p){$existing+=$p}
}
if(-not (Test-Path $shaPath)){Invoke-WebRequest -Uri $shaUrl -OutFile $shaPath}
$shaText=Get-Content $shaPath -Raw
$expected=$null
foreach($line in ($shaText -split '\r?\n')){
 if($line -match '([0-9a-fA-F]{64}).*blender-5\.2\.4-windows-x64\.zip' -or $line -match 'blender-5\.2\.4-windows-x64\.zip.*([0-9a-fA-F]{64})'){
  $expected=$Matches[1];break
 }
}
if(-not $expected){throw "Could not parse official Blender SHA256 sidecar: $shaText"}
if(-not (Test-Path $zip) -or (Get-Item $zip).Length -ne $expectedSize){
 Invoke-WebRequest -Uri $zipUrl -OutFile $zip
}
$actual=(Get-FileHash -Path $zip -Algorithm SHA256).Hash
if($actual.ToLower() -ne $expected.ToLower()){throw "Blender archive SHA256 mismatch. expected=$expected actual=$actual"}
if(-not (Test-Path (Join-Path $dest 'blender.exe'))){
 New-Item -ItemType Directory -Force -Path $dest | Out-Null
 Expand-Archive -LiteralPath $zip -DestinationPath $dest -Force
}
$exe=Get-ChildItem -LiteralPath $dest -Filter blender.exe -File -Recurse | Select-Object -First 1
if(-not $exe){throw 'blender.exe not found after extraction'}
$expr="import bpy; print('BLENDER_VERSION='+bpy.app.version_string); print('BUILD_HASH='+str(bpy.app.build_hash)); print('CYCLES='+str(bpy.app.build_options.cycles)); print('COMPOSITOR='+str(bpy.app.build_options.compositor)); print('FFMPEG='+str(bpy.app.build_options.ffmpeg)); print('SEQUENCER='+str(bpy.app.build_options.sequencer)); print('TRACKING='+str(bpy.app.build_options.movie_clip_editor))"
$test=& $exe.FullName --background --factory-startup --python-expr $expr 2>&1
$testExit=$LASTEXITCODE
$report=[ordered]@{
 version='5.2.4 LTS';release='2026-11-10';official_url=$zipUrl;sha256_sidecar=$shaUrl;expected_sha256=$expected;actual_sha256=$actual;archive_bytes=(Get-Item $zip).Length
 extracted_to=$dest;exe=$exe.FullName;existing_install_paths=$existing;headless_test_exit=$testExit;headless_test=($test | Out-String)
}
$report | ConvertTo-Json -Depth 6 | Set-Content 'C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\blender_install_and_capabilities.json' -Encoding UTF8
Write-Output ($report | ConvertTo-Json -Depth 6)
if($testExit -ne 0){throw "Blender headless feature test failed with exit $testExit"}
