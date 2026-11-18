$audio='C:\davinci ai\_VideoProductionStudio\02_Audio'
$cat=Get-Content (Join-Path $audio 'mixkit_music_catalog.json') -Raw | ConvertFrom-Json
foreach($p in $cat.PSObject.Properties){
 $n=$p.Name -replace '[^A-Za-z0-9_-]','_'
 $dest=Join-Path $audio ($n+'.mp3')
 try {
  if(!(Test-Path $dest) -or (Get-Item $dest).Length -lt 50000){
   Invoke-WebRequest -Uri $p.Value.url -UseBasicParsing -TimeoutSec 90 -Headers @{'User-Agent'='Mozilla/5.0'} -OutFile $dest
  }
  $len=(Get-Item $dest).Length
  Write-Output "OK $($p.Name) $len"
 } catch {Write-Output "ERR $($p.Name) $_"}
}
@'
Mixkit Stock Music Free License
Permits free commercial/non-commercial projects, YouTube videos, social-media video posts, web/VOD, podcasts and online ads.
Not permitted: CDs/DVDs, TV/radio broadcast, video games; do not distribute as standalone music-only asset, claim ownership, remix standalone, or register in rights management.
Track catalog URLs/IDs are recorded in mixkit_music_catalog.json. Confirm current license before any paid campaign/advertising use; YouTube Content ID may still occasionally raise a claim even where music is licensed.
'@ | Set-Content -Encoding UTF8 (Join-Path $audio 'TRACKS_AND_LICENSES.txt')