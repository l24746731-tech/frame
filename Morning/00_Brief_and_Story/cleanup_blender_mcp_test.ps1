$ErrorActionPreference='Continue'
$targets=Get-CimInstance Win32_Process | Where-Object {
 ($_.CommandLine -like '*test_blender_mcp.py*') -or
 ($_.CommandLine -like '*mcp-for-blender-venv*' -and $_.Name -match 'mcp-for-blender|python.exe')
}
foreach($p in $targets){
 Write-Output ("STOP_TEST_PROCESS "+$p.ProcessId+" "+$p.Name)
 Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue
}
$owner=Get-NetTCPConnection -State Listen -LocalPort 9876 -ErrorAction SilentlyContinue|Select-Object -First 1
Write-Output ("BLENDER_MCP_ADDON_LISTENER "+$(if($owner){$owner.OwningProcess}else{'not listening'}))
