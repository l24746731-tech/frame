$out='C:\davinci ai\_VideoProductionStudio\02_Audio\pages'
$u='https://mixkit.co/free-stock-music/'
$r=Invoke-WebRequest -Uri $u -UseBasicParsing -TimeoutSec 30 -Headers @{'User-Agent'='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/142.0 Safari/537.36'}
$r.Content | Out-File -Encoding utf8 (Join-Path $out 'main.html')
Write-Output "OK main $($r.Content.Length)"