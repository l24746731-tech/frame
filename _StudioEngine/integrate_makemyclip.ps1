$ErrorActionPreference='Stop'
$root='C:\davinci ai\_VideoProductionStudio'; $morning=Join-Path $root 'Morning'; $engine=Join-Path $root '_StudioEngine'
$media=Join-Path $morning '01_Source_References\Media'; New-Item -ItemType Directory -Force -Path $media | Out-Null
$source=Join-Path $engine 'workspace\AI_Director\source_media'; $linked=0; $existing=0; $errors=@()
Get-ChildItem -LiteralPath $source -File -Recurse | Where-Object {$_.Extension -match '^\.(mov|mp4|m4v|mkv|avi|jpg|jpeg|png|heic)$'} | ForEach-Object { $dest=Join-Path $media $_.Name; if(Test-Path $dest){$script:existing++} else {try{New-Item -ItemType HardLink -Path $dest -Target $_.FullName -ErrorAction Stop | Out-Null; $script:linked++}catch{$script:errors+=($_.FullName+' -> '+$dest+' '+$_.Exception.Message)}} }
$audio=Join-Path $root '02_Audio'; $musicDir=Join-Path $morning '07_Music_SFX_Voice\Music'; New-Item -ItemType Directory -Force -Path $musicDir | Out-Null; $music=0; if(Test-Path $audio){Get-ChildItem $audio -File | Where-Object {$_.Extension -match '^\.(mp3|wav|m4a|flac)$'} | ForEach-Object { $dest=Join-Path $musicDir $_.Name; if(!(Test-Path $dest)){try{New-Item -ItemType HardLink -Path $dest -Target $_.FullName -ErrorAction Stop|Out-Null;$script:music++}catch{$script:errors+=($_.FullName+' '+$_.Exception.Message)}}}}
$cli=Join-Path $env:APPDATA 'npm\node_modules\@makemyclip\editor\dist\cli.js'; if(!(Test-Path $cli)){throw 'MakeMyClip CLI JS is missing'}
$cfg='C:\Tools\Obscura\VideoProductionStudio\mcp\video-production-studio.local.json'; $backup=$cfg+'.bak_20261117'; if(!(Test-Path $backup)){Copy-Item -LiteralPath $cfg -Destination $backup -Force}
$obj=Get-Content -LiteralPath $cfg -Raw | ConvertFrom-Json
$entry=[pscustomobject]@{ command='C:\Program Files\nodejs\node.exe'; args=@($cli,'mcp'); env=[pscustomobject]@{ MAKEMYCLIP_WORKSPACE=$morning }; disabled=$false }
$obj.mcpServers | Add-Member -MemberType NoteProperty -Name 'makemyclip-editor' -Value $entry -Force
$obj | ConvertTo-Json -Depth 20 | Set-Content -LiteralPath $cfg -Encoding UTF8
$whisper=Get-Command whisper-cli -ErrorAction SilentlyContinue; $whisperStatus=if($whisper){$whisper.Source}else{'MISSING'}
$o=@{workspace=$morning;sourceMediaFolder=$media;sourceHardlinksCreated=$linked;sourceAlreadyPresent=$existing;musicHardlinksCreated=$music;hardlinkErrors=$errors;makeMyClipCli=$cli;makeMyClipMcpConfig=$cfg;configBackup=$backup;whisperCli=$whisperStatus;sourcePolicy='Hard links only, original source files are not copied over or modified.'}
$o|ConvertTo-Json -Depth 5|Set-Content (Join-Path $morning '12_Reports\makemyclip_integration.json') -Encoding UTF8
Write-Output ($o|ConvertTo-Json -Depth 5)