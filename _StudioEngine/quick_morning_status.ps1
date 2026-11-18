$paths=@(
'C:\davinci ai\_VideoProductionStudio\Morning\06_Photo_Stills\photo_grade_manifest.json',
'C:\davinci ai\_VideoProductionStudio\Morning\11_Comparison_and_Review\photo_grade_contact.jpg',
'C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\comfy_vfx_node_schemas.json',
'C:\davinci ai\_VideoProductionStudio\Morning\05_VFX_and_Generative\RTXVideoFrameGeneration_Official_Workflow.json',
'C:\davinci ai\_VideoProductionStudio\_StudioEngine\ComfyUI\input\Morning_SlowMo_Source.mp4'
)
foreach($p in $paths){if(Test-Path $p){$f=Get-Item $p;Write-Output ($p+' | '+$f.Length+' | '+$f.LastWriteTime)}else{Write-Output ('MISSING '+$p)}}
$m=Join-Path 'C:\davinci ai\_VideoProductionStudio\Morning\09_Exports\FFmpeg_StudioEngine' ''; foreach($d in @('Longform_16x9','Shorts_9x16')){$p=Join-Path $m $d;$files=Get-ChildItem $p -File -Filter *.mp4 -ErrorAction SilentlyContinue;Write-Output ($d+' count='+$files.Count);$files|ForEach-Object {Write-Output ($_.Name+' '+$_.Length)}}