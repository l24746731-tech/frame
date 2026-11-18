foreach($id in @(58628,58440,6148,52076)){
$p=Get-CimInstance Win32_Process -Filter ('ProcessId='+$id) -ErrorAction SilentlyContinue
if($p){$pr=Get-Process -Id $id -ErrorAction SilentlyContinue;Write-Output ($id+' '+$p.Name+' '+$p.CommandLine+' CPU='+$pr.CPU+' MEM='+$pr.WorkingSet64)}else{Write-Output ($id+' NOT_RUNNING')}
}
$ports=@(8188,11434,8484,8777);foreach($pt in $ports){$l=Get-NetTCPConnection -LocalPort $pt -State Listen -ErrorAction SilentlyContinue|Select-Object -First 1;Write-Output ('PORT '+$pt+' '+$(if($l){$l.OwningProcess}else{'NOT_LISTENING'}))}