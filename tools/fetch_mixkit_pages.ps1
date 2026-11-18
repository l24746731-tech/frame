$out='C:\davinci ai\_VideoProductionStudio\02_Audio\pages'; New-Item -ItemType Directory -Force -Path $out | Out-Null
$urls=@(
'https://mixkit.co/free-stock-music/ambient/',
'https://mixkit.co/free-stock-music/tag/cinematic/',
'https://mixkit.co/free-stock-music/tag/travel/',
'https://mixkit.co/free-stock-music/mood/dark/',
'https://mixkit.co/free-stock-music/film-and-orchestral/',
'https://mixkit.co/free-stock-music/mood/reflective/',
'https://mixkit.co/free-stock-music/mood/upbeat/'
)
foreach($u in $urls){
 $slug=($u.TrimEnd('/') -split '/')[-1]
 try {
  $r=Invoke-WebRequest -Uri $u -UseBasicParsing -TimeoutSec 30 -Headers @{'User-Agent'='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/142.0 Safari/537.36'}
  $r.Content | Out-File -Encoding utf8 (Join-Path $out "$slug.html")
  Write-Output "OK $slug $($r.Content.Length)"
 } catch {Write-Output "ERR $slug $_"}
}
