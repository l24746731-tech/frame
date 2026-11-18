$ErrorActionPreference='Continue'
$uri='https://api.github.com/repos/k4yt3x/video2x/releases/latest'
try {
 $rel=Invoke-RestMethod -Uri $uri -Headers @{'User-Agent'='MorningStudio/1.0'}
 Write-Output ("VIDEO2X_TAG "+$rel.tag_name)
 foreach($a in $rel.assets){Write-Output ("ASSET "+$a.name+" bytes="+$a.size+" url="+$a.browser_download_url)}
} catch { Write-Output ("GITHUB_API_ERROR "+$_.Exception.Message) }
$obs='C:\Tools\Obscura\VideoProductionStudio'
foreach($path in @($obs, (Join-Path $obs 'vault'),(Join-Path $obs 'mcp'),(Join-Path $obs 'tools'))){
 if(Test-Path $path){Write-Output ("DIR "+$path);Get-ChildItem -LiteralPath $path -Force | Select-Object -First 50 | ForEach-Object {Write-Output (($_.Mode+' '+$_.Name))}}else{Write-Output ("MISSING "+$path)}
}
