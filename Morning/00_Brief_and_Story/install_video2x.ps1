$ErrorActionPreference='Stop'
$root='C:\Tools\Obscura\VideoProductionStudio\tools'
$dest=Join-Path $root 'video2x-6.4.0'
$zip=Join-Path $root 'video2x-windows-amd64-6.4.0.zip'
New-Item -ItemType Directory -Force -Path $root | Out-Null
$release=Invoke-RestMethod -Uri 'https://api.github.com/repos/k4yt3x/video2x/releases/latest' -Headers @{'User-Agent'='MorningStudio/1.0'}
if($release.tag_name -ne '6.4.0'){throw "Unexpected Video2X release: $($release.tag_name)"}
$asset=$release.assets | Where-Object {$_.name -eq 'video2x-windows-amd64.zip'} | Select-Object -First 1
if(-not $asset){throw 'Official Video2X 6.4.0 Windows ZIP asset is missing'}
if(-not (Test-Path $zip) -or (Get-Item $zip).Length -ne $asset.size){
 Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $zip -Headers @{'User-Agent'='MorningStudio/1.0'}
}
$hash=(Get-FileHash -Algorithm SHA256 $zip).Hash.ToLower()
if(Test-Path $dest){$existing=Get-ChildItem $dest -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum}
else{$existing=$null}
if(-not (Test-Path (Join-Path $dest 'video2x.exe'))){
 New-Item -ItemType Directory -Force -Path $dest | Out-Null
 Expand-Archive -LiteralPath $zip -DestinationPath $dest -Force
}
$exe=Get-ChildItem $dest -Recurse -Filter video2x.exe -File | Select-Object -First 1
if(-not $exe){$exe=Get-ChildItem $dest -Recurse -Filter '*video2x*.exe' -File | Select-Object -First 1}
$files=Get-ChildItem $dest -Force | Select-Object Name,Mode
$report=[ordered]@{
 release=$release.tag_name;source=$asset.browser_download_url;asset_bytes=$asset.size;sha256=$hash
 extracted_to=$dest;exe=if($exe){$exe.FullName}else{$null}
 top_level=$files;installed=(Test-Path $dest)
}
$report|ConvertTo-Json -Depth 6 | Set-Content 'C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\video2x_install.json' -Encoding UTF8
if($exe){
 $help=& $exe.FullName --help 2>&1
 $help | Set-Content 'C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\video2x_help.txt'
 Write-Output ('VIDEO2X_EXE '+$exe.FullName)
 Write-Output ($help | Select-Object -First 100 | Out-String)
}
Write-Output ($report|ConvertTo-Json -Depth 6)
