import subprocess,json,threading,queue
node=r'C:\Program Files\nodejs\node.exe';server=r'C:\Users\AMITH REDDY YANALA\AppData\Roaming\npm\node_modules\premiere-pro-mcp\dist\index.js'
p=subprocess.Popen([node,server],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8',bufsize=1)
def recv(timeout=90):
 q=queue.Queue(); threading.Thread(target=lambda:q.put(p.stdout.readline()),daemon=True).start()
 try:s=q.get(timeout=timeout)
 except queue.Empty:raise TimeoutError('timeout')
 if not s:raise RuntimeError('closed')
 return json.loads(s)
def send(o):p.stdin.write(json.dumps(o)+'\n');p.stdin.flush()
send({'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'Premiere-Morning-Project-Read','version':'1'}}});i=recv()
send({'jsonrpc':'2.0','method':'notifications/initialized','params':{}})
path=r'C:\davinci ai\_VideoProductionStudio\Morning\03_Premiere_Project\Native_PRPROJ\Guwahati_Meghalaya_Travel_Collection_MCP_Working_20261116.prproj'
send({'jsonrpc':'2.0','id':2,'method':'tools/call','params':{'name':'get_project_info','arguments':{'expected_project_path':path}}})
res=recv()
out={'initialize':i.get('result',{}).get('serverInfo'),'expected_path':path,'get_project_info':res}
dest=r'C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\premiere_active_project_info.json'
open(dest,'w',encoding='utf-8').write(json.dumps(out,indent=2,default=str))
print(json.dumps(out,indent=2)[:14000],flush=True)
try:p.stdin.close()
except:pass
p.terminate()