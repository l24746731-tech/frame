$ErrorActionPreference='Continue'
$exe='C:\Program Files\Adobe\Adobe Premiere Pro 2020\Adobe Premiere Pro.exe'
$project='C:\davinci ai\_VideoProductionStudio\Morning\03_Premiere_Project\Native_PRPROJ\Guwahati_Meghalaya_Travel_Collection_MCP_Working_20261116.prproj'
$out='C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\premiere_launch_audit.json'
$before=@(Get-Process | Where-Object {$_.ProcessName -match 'Premiere'} | Select-Object Id,ProcessName,StartTime)
$exists=Test-Path $exe; $projectExists=Test-Path $project; $started=$false
if($exists -and $projectExists){try{Start-Process -FilePath $exe -ArgumentList ('"'+$project+'"') -ErrorAction Stop; $started=$true}catch{$errorText=$_.Exception.Message}}
Start-Sleep -Seconds 8
$after=@(Get-Process | Where-Object {$_.ProcessName -match 'Premiere'} | Select-Object Id,ProcessName,StartTime)
$o=@{premiereExe=$exe;exeExists=$exists;project=$project;projectExists=$projectExists;before=$before;startRequested=$started;startError=$errorText;after=$after;checkedAt=(Get-Date -Format o)}
$o|ConvertTo-Json -Depth 6|Set-Content $out -Encoding UTF8
Write-Output (Get-Content $out -Raw)