$ErrorActionPreference='Continue'
Get-CimInstance Win32_Process | Where-Object {$_.Name -eq 'ffmpeg.exe'} | ForEach-Object {
$gp=Get-Process -Id $_.ProcessId -ErrorAction SilentlyContinue
Write-Output ('PID='+$_.ProcessId+' CPU='+$gp.CPU+' MEM='+$gp.WorkingSet64+' CMD='+$_.CommandLine)
}
$src='C:\davinci ai\_VideoProductionStudio\Morning\09_Exports\FFmpeg_StudioEngine\Longform_16x9\01_The_Way_to_the_Clouds.mp4'
$p='C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe'
if(Test-Path $src){& $p -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate -of json $src}