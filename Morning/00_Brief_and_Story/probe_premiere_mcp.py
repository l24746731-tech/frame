import subprocess,json,threading,queue,time,os
node=r'C:\Program Files\nodejs\node.exe'
server=r'C:\Users\AMITH REDDY YANALA\AppData\Roaming\npm\node_modules\premiere-pro-mcp\dist\index.js'
out=r'C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\premiere_host_probe.json'
p=subprocess.Popen([node,server],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8',bufsize=1)
def recv(timeout=180):
 q=queue.Queue()
 threading.Thread(target=lambda:q.put(p.stdout.readline()),daemon=True).start()
 try:s=q.get(timeout=timeout)
 except queue.Empty:raise TimeoutError('Premiere MCP timeout')
 if not s: raise RuntimeError('Premiere MCP stdout closed')
 return json.loads(s)
def send(obj): p.stdin.write(json.dumps(obj)+'\n'); p.stdin.flush()
send({'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'Morning-Studio-Host-Audit','version':'1.0'}}})
init=recv()
if 'error' in init: raise RuntimeError(init['error'])
send({'jsonrpc':'2.0','method':'notifications/initialized','params':{}})
send({'jsonrpc':'2.0','id':2,'method':'tools/list','params':{}})
toolsres=recv()
tool_names=[x.get('name') for x in toolsres.get('result',{}).get('tools',[])]
send({'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'get_project_info','arguments':{}}})
info=recv()
data={'server_path':server,'server_exists':os.path.exists(server),'initialized':init.get('result',{}).get('serverInfo'),'tools_count':len(tool_names),'tool_names':tool_names[:60],'get_project_info':info}
open(out,'w',encoding='utf-8').write(json.dumps(data,indent=2,default=str))
print(json.dumps(data,indent=2)[:14000],flush=True)
try:p.stdin.close()
except:pass
p.terminate()