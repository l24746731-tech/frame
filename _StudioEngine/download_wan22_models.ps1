$ErrorActionPreference='Stop'
$root='C:\davinci ai\_VideoProductionStudio\_StudioEngine\ComfyUI\models'
$items=@(
 @{dir='diffusion_models'; name='wan2.2_ti2v_5B_fp16.safetensors'; url='https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/diffusion_models/wan2.2_ti2v_5B_fp16.safetensors'},
 @{dir='vae'; name='wan2.2_vae.safetensors'; url='https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/vae/wan2.2_vae.safetensors'},
 @{dir='text_encoders'; name='umt5_xxl_fp8_e4m3fn_scaled.safetensors'; url='https://huggingface.co/Comfy-Org/Wan_2.1_ComfyUI_repackaged/resolve/main/split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors'}
)
$log='C:\davinci ai\_VideoProductionStudio\_StudioEngine\wan22_download.log'
"START $(Get-Date -Format o)" | Out-File -FilePath $log -Append -Encoding utf8
foreach($it in $items){
 $dest=Join-Path (Join-Path $root $it.dir) $it.name
 New-Item -ItemType Directory -Force -Path (Split-Path $dest) | Out-Null
 "DOWNLOAD $($it.name) $dest" | Tee-Object -FilePath $log -Append
 & curl.exe -L --fail --retry 5 --retry-delay 5 -C - --progress-bar $it.url -o $dest 2>&1 | Out-File -FilePath $log -Append -Encoding utf8
 if($LASTEXITCODE -ne 0){ "FAILED $($it.name) exit=$LASTEXITCODE" | Tee-Object -FilePath $log -Append; exit $LASTEXITCODE }
 $f=Get-Item $dest
 "DONE $($it.name) bytes=$($f.Length)" | Tee-Object -FilePath $log -Append
 $hash=Get-FileHash -Algorithm SHA256 $dest
 "SHA256 $($it.name) $($hash.Hash)" | Tee-Object -FilePath $log -Append
}
"COMPLETE $(Get-Date -Format o)" | Tee-Object -FilePath $log -Append
