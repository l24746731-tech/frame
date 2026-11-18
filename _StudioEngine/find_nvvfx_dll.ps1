$roots=@('C:\Program Files\NVIDIA Corporation','C:\Program Files\NVIDIA GPU Computing Toolkit','C:\Windows\System32','C:\Program Files\Blackmagic Design')
$found=@();foreach($r in $roots){if(Test-Path $r){Get-ChildItem -LiteralPath $r -Filter 'NVVideoEffects.dll' -File -Recurse -ErrorAction SilentlyContinue | ForEach-Object {$found+=$_.FullName}}}
Write-Output ('NVVideoEffects_DLLS '+($found -join ';'))
$v='C:\davinci ai\_VideoProductionStudio\_StudioEngine\ComfyUI\.venv\Scripts\python.exe'; & $v -c "import importlib.metadata as m; print('nvvfx',m.version('nvvfx'))"
$env:NV_VIDEO_EFFECTS_PATH