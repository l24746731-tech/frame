import subprocess,json,threading,queue,os
node=r'C:\Program Files\nodejs\node.exe'; server=r'C:\Users\AMITH REDDY YANALA\AppData\Roaming\npm\node_modules\premiere-pro-mcp\dist\index.js'
project=r'C:\davinci ai\_VideoProductionStudio\Morning\03_Premiere_Project\Native_PRPROJ\Guwahati_Meghalaya_Travel_Collection_MCP_Working_20261116.prproj'
outpath=r'C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\premiere_open_and_inventory.json'
p=subprocess.Popen([node,server],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8',bufsize=1)
def recv(timeout=180):
 q=queue.Queue(); threading.Thread(target=lambda:q.put(p.stdout.readline()),daemon=True).start()
 try:s=q.get(timeout=timeout)
 except queue.Empty:raise TimeoutError('Premiere MCP timeout')
 if not s:raise RuntimeError('Premiere MCP closed stdout')
 return json.loads(s)
def send(o):p.stdin.write(json.dumps(o)+'\n');p.stdin.flush()
send({'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'Morning-Premiere-Project-Loader','version':'1'}}});init=recv()
send({'jsonrpc':'2.0','method':'notifications/initialized','params':{}})
def call(i,name,args):
 send({'jsonrpc':'2.0','id':i,'method':'tools/call','params':{'name':name,'arguments':args}})
 return recv()
results={}
results['open_project']=call(2,'open_project',{'path':project,'expected_project_path':project,'idempotency_key':'morning-open-working-copy-20261117'})
results['get_project_info']=call(3,'get_project_info',{'expected_project_path':project})
results['list_sequences']=call(4,'list_sequences',{'expected_project_path':project})
open(outpath,'w',encoding='utf-8').write(json.dumps({'init':init,'project':project,'results':results},indent=2,default=str))
print(json.dumps(results,indent=2,default=str)[:22000],flush=True)
try:p.stdin.close()
except:pass
p.terminate()